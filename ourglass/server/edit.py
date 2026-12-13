"""Change the sentence part of the way through: the last painting, carried on from step k with new words.

The last painting's own state after step k is kept, and steps k+1..30 are painted with the new sentence:
same sampler (DDIM, eta 0), same guidance, same seed, in the Milestone 3 setting (no negative prompt, no
Attend-and-Excite, no repaint). This is the team's Painter.paint(branch_from=..., at=k), the branching
that Milestone 2 used for its rewind experiments. Early steps fix the layout, so a late k keeps the
composition and a small k lets the new sentence move things.

  POST /edit  {"at": k, "prompt": "<new sentence>", "seed": s}  ->  JSON lines, as /paint streams them

    {"type": "meta", ...}                      the same fields as /paint, judged on the new sentence, plus
        at              k, the step the painting was taken from (0..29)
        steps           30; stepsComputed is 30 - k
        firstStep       k + 1, the step that attn[word][0] and total[word][0] belong to: the attention
                        lists cover the repainted steps k+1..30 only (the earlier steps were painted with
                        the old sentence, whose words are not these words)
        words[i].commit and commitStep are in whole-painting steps (k+1..30), found on the repainted steps
        from            {"prompt", "seed", "plain"} of the painting it was taken from
        plain           true
        ink             the ink of the painting it was taken from, kept so the medium does not change
    {"type": "frame", "step": j, "img": ...}   j = k (the old painting's guess after step k; the noise when
                                               k is 0), then k+1..30 with the new sentence
    {"type": "done", "timings": {"paint", "frames", "total"}}

"seed" must be the seedUsed of the painting the page is showing; when there is no such painting, or it
was blocked by the safety filter, the answer is 409. The painting kept for /futures, /fate and the next
/edit stays the poured one, so every edit starts from the pour, not from an earlier edit.
server.py sends /edit here; nothing else in it changes.
"""
import json
import sys
import time

import torch

from w2w.rewind import Painter


class Stale(Exception):
    """The painting changed while this request waited for the GPU."""


def stream(studio, at: int, prompt: str, seed: int, alive=lambda: True):
    srv = sys.modules.get("server") or sys.modules["__main__"]      # server.py, however it was started
    steps = srv.STEPS
    t0 = time.perf_counter()
    text, words, word_slots, content, heads = studio.prepare(prompt)          # ValueError when it does not fit
    with studio.lock:
        if not alive():
            return
        last = studio.last                         # read under the lock: a pour may have just replaced it
        base = last["tl"]
        if base.flagged or int(base.seed) != seed:
            raise Stale
        suffix = last.get("paintText", last["text"])[len(last["text"]):]      # the ink phrase of the pour
        if suffix and len(studio.tok(text + suffix, add_special_tokens=False)["input_ids"]) > srv.MAX_TOKENS:
            suffix = ""
        ink = next((name for name, phrase in srv.INKS.items() if phrase == suffix), None) if suffix else None
        studio._sync()
        t1 = time.perf_counter()
        studio.painter.guard = False               # the Milestone 3 setting: empty unconditional prompt
        # Painter.paint, not GuardedPainter.paint: branching lives in the team's Painter
        tl = Painter.paint(studio.painter, text + suffix, base.seed, branch_from=base, at=at, record=True,
                           previews=False, safe=True, keep_x0=range(steps))
        nouns = [words[i] for i in heads]
        verdicts = studio.judge(tl.final, nouns) if not tl.flagged else []
        studio._sync()
        t2 = time.perf_counter()
        tries = [{"seed": int(base.seed), "flagged": bool(tl.flagged), "found": sum(v["found"] for v in verdicts),
                  "of": len(nouns), "excite": False, "exciteIters": 0}]
        meta = studio._meta(text, base.seed, words, word_slots, content, heads, verdicts, tl, base.seed, tries, True)
        at = int(tl.start)                         # 0 when the painting was taken from the noise
        for w in meta["words"]:                    # commit steps were counted on the repainted steps only
            if w["commit"] is not None:
                w["commit"] += at
        if meta["commitStep"] is not None:
            meta["commitStep"] += at
        meta.update({"stepsComputed": meta["steps"], "steps": steps, "at": at, "firstStep": at + 1, "ink": ink,
                     "from": {"prompt": last["text"], "seed": int(base.seed), "plain": bool(last["plain"])}})
        yield meta
        t3 = time.perf_counter()
        first = base.latents[0] if at == 0 else base.x0[at - 1]
        yield {"type": "frame", "step": at, "img": srv.jpeg_url(studio.decode(first))}
        for i in sorted(tl.x0):
            pic = srv.blocked_picture() if tl.flagged else studio.decode(tl.x0[i])
            yield {"type": "frame", "step": i + 1, "img": srv.jpeg_url(pic, quality=93 if i + 1 == steps else 80)}
        t4 = time.perf_counter()
    yield {"type": "done", "timings": {"paint": round(t2 - t1, 2), "frames": round(t4 - t3, 2),
                                       "total": round(t4 - t0, 2)}}


def handle(handler, studio):
    """POST /edit, called from server.py's handler."""
    srv = sys.modules.get("server") or sys.modules["__main__"]
    try:
        size = int(handler.headers.get("Content-Length", "0"))
        if size <= 0 or size > 4096:
            raise ValueError("send a small JSON body: {\"at\": 12, \"prompt\": \"...\", \"seed\": 0}")
        body = json.loads(handler.rfile.read(size))
        at = int(body.get("at", -1))
        prompt = str(body.get("prompt", "")).strip()[:srv.MAX_CHARS]
        seed = int(body.get("seed", -1))
        if not 0 <= at < srv.STEPS:
            raise ValueError(f"at is a step from 0 to {srv.STEPS - 1}")
        if not prompt:
            raise ValueError("type the new sentence first")
    except (ValueError, TypeError, OverflowError, AttributeError, json.JSONDecodeError) as e:
        handler._json(400, {"error": str(e)})
        return
    stale = {"error": "pour a sentence first: an edit carries on from the last painting"}
    last = getattr(studio, "last", None)
    if last is None or last["tl"].flagged or seed != int(last["tl"].seed):
        handler._json(409, stale)
        return
    gen = stream(studio, at, prompt, seed, alive=handler._alive)
    started = False
    try:
        for ev in gen:
            if not started:
                handler.send_response(200)
                handler.send_header("Content-Type", "application/x-ndjson")
                handler.send_header("Cache-Control", "no-store")
                handler.end_headers()
                started = True
            handler.wfile.write((json.dumps(ev) + "\n").encode())
            handler.wfile.flush()
            if ev["type"] == "meta":
                print(f"  edit from step {ev['at']}, missing: {ev['missingWord']}: {ev['prompt']!r}", flush=True)
            elif ev["type"] == "done":
                print(f"  edit frames sent, {ev['timings']}", flush=True)
    except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
        print("  the page left before the last frame of the edit", flush=True)
    except Stale:                # raised before the first event, so nothing has been sent
        handler._json(409, stale)
    except Exception as e:
        oom = isinstance(e, torch.cuda.OutOfMemoryError)
        if oom:
            torch.cuda.empty_cache()
        print(f"edit failed: {e!r}", flush=True)
        code, msg = (400, str(e)) if isinstance(e, ValueError) else (503, srv.OOM) if oom else (500, str(e))
        try:
            if started:
                handler.wfile.write((json.dumps({"type": "error", "error": msg}) + "\n").encode())
            else:
                handler._json(code, {"error": msg})
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass
    finally:
        gen.close()            # releases the GPU lock if the page went away mid-stream
