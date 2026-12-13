"""The gate in front of the model server on Modal.

Every request must carry the key that nginx on Fly adds, so the Modal URL is useless on its own.
GPU work is metered in credits (a painting or a comment = 1, six futures = 3); each visitor gets HOURLY_POURS
an hour and everyone together DAILY_POURS a day. Past either cap the answer is 429 with {"resting": true,
"scope": "you" or "all"}, and the page falls back to recorded runs. Every answer carries the visitor's balance in
the X-OurGlass-Credits header (left/limit/seconds until refill) so the page can show it. Prompts are capped and screened before the GPU sees them; the server's
own safety checker still blacks out anything that slips through.
"""
import hmac
import json
import os
import re
import time

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse

KEY = os.environ.get("OURGLASS_GATE_KEY", "")
HOURLY_POURS = int(os.environ.get("OURGLASS_HOURLY", "8"))
DAILY_POURS = int(os.environ.get("OURGLASS_DAILY", "300"))
MAX_PROMPT = 120

COST = {"/paint": 1, "/wordless": 1, "/recollect": 1, "/futures": 3, "/edit": 1, "/fate": 0, "/score": 0, "/health": 0}
BODY_MAX = {"/score": 2_000_000}            # /score carries pictures; everything else is a small JSON body
DEFAULT_BODY_MAX = 4096

# A short, deliberately blunt screen. The SD safety checker is the real net; this keeps obvious asks off the GPU.
BLOCK = re.compile(r"\b(nude|nudity|naked|nsfw|porn\w*|sex\w*|explicit|topless|genital\w*|gore|beheaded|"
                   r"corpse|suicide|self[- ]harm|swastika|nazi|kkk|child\s+(?:nude|naked))\b", re.I)


def make_gate(inner: str, limits):
    api = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    client = httpx.AsyncClient(base_url=inner, timeout=httpx.Timeout(300, connect=5))

    def no(code, msg, **extra):
        return JSONResponse({"error": msg, **extra}, status_code=code, headers={"Cache-Control": "no-store"})

    async def spend(visitor: str, cost: int):
        """Take `cost` credits if both caps allow it. Returns (ok, whose cap said no, the visitor's balance)."""
        now = time.time()
        hour, day = int(now // 3600), time.strftime("%Y-%m-%d", time.gmtime(now))
        kv, kd = f"v:{visitor}:{hour}", f"d:{day}"
        used_v = await limits.get.aio(kv, 0)
        used_d = await limits.get.aio(kd, 0)
        ok, scope = True, ""
        if cost:
            if used_d + cost > DAILY_POURS:
                ok, scope = False, "all"
            elif used_v + cost > HOURLY_POURS:
                ok, scope = False, "you"
            else:
                used_v, used_d = used_v + cost, used_d + cost
                await limits.put.aio(kv, used_v)
                await limits.put.aio(kd, used_d)
        # what the page shows the visitor: credits left this hour (never more than the day has left), the cap,
        # and the seconds until the hour turns
        left = max(0, min(HOURLY_POURS - used_v, DAILY_POURS - used_d))
        return ok, scope, {"left": left, "limit": HOURLY_POURS, "reset": int(3600 - now % 3600)}

    def credit_header(bal) -> dict:
        return {"X-OurGlass-Credits": f"{bal['left']}/{bal['limit']}/{bal['reset']}"}

    @api.get("/warm")
    async def warm(request: Request):
        # Reaching this line means the container is up and the models are loaded (modal.enter ran).
        if not KEY or not hmac.compare_digest(request.headers.get("x-ourglass-key", ""), KEY):
            return no(403, "forbidden")
        _, _, bal = await spend(request.headers.get("x-real-ip", "unknown"), 0)
        return JSONResponse({"warm": True, "credits": bal, "cost": {"pour": 1, "comment": 1, "futures": 3}},
                            headers={"Cache-Control": "no-store", **credit_header(bal)})

    @api.api_route("/{path:path}", methods=["GET", "POST"])
    async def forward(path: str, request: Request):
        path = "/" + path
        if not KEY or not hmac.compare_digest(request.headers.get("x-ourglass-key", ""), KEY):
            return no(403, "forbidden")
        if path not in COST:
            return no(404, "not here")
        body = await request.body()
        if len(body) > BODY_MAX.get(path, DEFAULT_BODY_MAX):
            return no(413, "too large")
        if body and path != "/score":
            try:
                prompt = str(json.loads(body).get("prompt", "") or "")
            except (ValueError, AttributeError):
                return no(400, "send a small JSON body")
            if len(prompt) > MAX_PROMPT:
                return no(400, f"keep it under {MAX_PROMPT} characters")
            if BLOCK.search(prompt):
                return no(400, "that one stays out of the glass; try another sentence", blocked=True)
        visitor = request.headers.get("x-real-ip", "unknown")
        ok, scope, bal = await spend(visitor, COST[path])
        if not ok:
            # scope "you": this visitor's hour is used up (the page shows when it refills); "all": the day's cap
            r = no(429, "the glass is resting; here is a recorded run", resting=True, scope=scope, credits=bal)
            r.headers.update(credit_header(bal))
            return r

        req = client.build_request(request.method, path + ("?" + request.url.query if request.url.query else ""),
                                   content=body, headers={"content-type": request.headers.get("content-type", "application/json")})
        resp = await client.send(req, stream=True)
        headers = {k: v for k, v in resp.headers.items() if k.lower() in ("content-type", "cache-control")}
        headers["X-Accel-Buffering"] = "no"          # stream each step to the page as it is painted
        headers.update(credit_header(bal))

        async def body_iter():
            try:
                async for chunk in resp.aiter_raw():
                    yield chunk
            finally:
                await resp.aclose()                   # a closed page frees the GPU lock in the server

        return StreamingResponse(body_iter(), status_code=resp.status_code, headers=headers)

    return api
