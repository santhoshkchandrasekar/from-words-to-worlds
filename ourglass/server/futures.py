"""Possible futures for the hourglass demo: go back to a step of the last painting and let it fall again.

This is the Milestone 3 futures experiment (milestone-2/exp1/scripts/m3_futures.py) run live on one
painting: the painting's own state is kept up to the rewind step, then DDIM at eta 1 carries on to the
end with fresh noise drawn on the CPU, same sentence and same seed. Each future is judged with the
same found/missing rule as the first picture.

  POST /futures  {"at": 8, "n": 6, "prompt": "...", "seed": 0}  ->  JSON lines

    {"type": "start", "at", "n", "eta", "prompt", "seed", "plain", "nouns": [...]}
    {"type": "future", "k": 0..n-1, "img": 384 px JPEG data URL, "img512": the same picture at 512 px (the
     size the report measured LPIPS on; for /score), "flagged", "noiseSeed",
     "watched": [{index, word, found, owl, frcnn, ...}], "seconds"}        one per future, as it finishes
    {"type": "done", "sent": n, "seconds"}

  POST /wordless {"prompt": "...", "seed": 0}  ->  {"img", "flagged", "seed", "seconds"}

    The last painting's own starting noise, painted with an empty sentence: same seed, same sampler,
    same 30 steps. Whatever differs from the first picture came from the words.

"prompt" and "seed" must be those of the painting the page is showing (the seed the server reported
as seedUsed); a mismatch is answered with 409, so futures are never made from another painting.
server.py keeps the last painting in studio.last and sends /futures here; nothing else in it changes.
"""
import inspect
import json
import sys
import time

import torch

from w2w.rewind import Painter

from server_noise import noise_fields

ETA = 1.0                     # as in the experiment
AT_ALLOWED = (0, 4, 8, 12)    # the experiment's rewind points
N_MAX = 6
SIZE = 384
# The experiment drew its continuation noise on the CPU (eta_noise_cpu). The Painter in milestone-2/exp1 on some
# checkouts is older and has no such argument; there the noise comes from the GPU generator, which changes which
# six futures come out, not how they are made.
CPU_NOISE = {"eta_noise_cpu": True} if "eta_noise_cpu" in inspect.signature(Painter.paint).parameters else {}


def noise_seed(seed: int, at: int, k: int) -> int:
    return (seed * 7919 + at * 131 + k + 1) % 2 ** 31


def stream(studio, at: int, n: int, alive=lambda: True):
    srv = sys.modules.get("server") or sys.modules["__main__"]      # server.py, however it was started
    blocked_picture, jpeg_url = srv.blocked_picture, srv.jpeg_url
    last = studio.last
    tl, text, words, heads = last["tl"], last["text"], last["words"], last["heads"]
    nouns = [words[i] for i in heads]
    t0 = time.perf_counter()
    yield {"type": "start", "at": at, "n": n, "eta": ETA, "prompt": text, "seed": tl.seed,
           "plain": bool(last["plain"]), "nouns": nouns, "cpuNoise": bool(CPU_NOISE)}
    sent = 0
    for k in range(n):
        with studio.lock:
            if not alive():
                return
            t1 = time.perf_counter()
            studio.painter.guard = not last["plain"]       # the same unconditional prompt as the first picture
            ns = noise_seed(tl.seed, at, k)
            # Painter.paint, not GuardedPainter.paint: branching lives in the team's Painter
            fut = Painter.paint(studio.painter, last.get("paintText", text), tl.seed, branch_from=tl, at=at, eta=ETA, noise_seed=ns,
                                record=False, previews=False, safe=True, **CPU_NOISE)
            verdicts = studio.judge(fut.final, nouns) if not fut.flagged else []
            studio._sync()
            pic = blocked_picture() if fut.flagged else fut.final
            ev = {"type": "future", "k": k, "img": jpeg_url(pic, SIZE), "img512": jpeg_url(pic, quality=93),
                  "flagged": bool(fut.flagged), "noiseSeed": ns,
                  "watched": [{"index": i, "word": words[i], **v} for i, v in zip(heads, verdicts)],
                  "seconds": round(time.perf_counter() - t1, 2)}
            ev.update(noise_fields(studio.painter, ns, at, cpu=bool(CPU_NOISE)))   # the fork step's fresh noise as a tile
        yield ev
        sent += 1
    yield {"type": "done", "sent": sent, "seconds": round(time.perf_counter() - t0, 2)}


def handle(handler, studio):
    """POST /futures, called from server.py's handler."""
    try:
        size = int(handler.headers.get("Content-Length", "0"))
        if size <= 0 or size > 4096:
            raise ValueError("send a small JSON body: {\"at\": 8, \"n\": 6, \"prompt\": \"...\", \"seed\": 0}")
        body = json.loads(handler.rfile.read(size))
        at, n = int(body.get("at", 8)), int(body.get("n", N_MAX))
        if at not in AT_ALLOWED or not 1 <= n <= N_MAX:
            raise ValueError(f"at is one of {AT_ALLOWED} and n is 1 to {N_MAX}")
    except (ValueError, TypeError, json.JSONDecodeError) as e:
        handler._json(400, {"error": str(e)})
        return
    last = getattr(studio, "last", None)
    prompt = " ".join(str(body.get("prompt", "")).split())
    if last is None or last["tl"].flagged or prompt != last["text"] or int(body.get("seed", -1)) != int(last["tl"].seed):
        handler._json(409, {"error": "pour this sentence first: futures start from the last painting"})
        return
    gen = stream(studio, at, n, alive=handler._alive)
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
            if ev["type"] == "done":
                print(f"  {ev['sent']} futures from step {at} in {ev['seconds']} s", flush=True)
    except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
        print("  the page left before the last future", flush=True)
    except Exception as e:
        oom = isinstance(e, torch.cuda.OutOfMemoryError)
        if oom:
            torch.cuda.empty_cache()
        print(f"futures failed: {e!r}", flush=True)
        msg = "the GPU is out of memory; close other GPU programs and try again" if oom else str(e)
        try:
            if started:
                handler.wfile.write((json.dumps({"type": "error", "error": msg}) + "\n").encode())
            else:
                handler._json(503 if oom else 500, {"error": msg})
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass
    finally:
        gen.close()


def handle_wordless(handler, studio):
    """POST /wordless, called from server.py's handler."""
    srv = sys.modules.get("server") or sys.modules["__main__"]
    try:
        size = int(handler.headers.get("Content-Length", "0"))
        if size <= 0 or size > 4096:
            raise ValueError("send a small JSON body: {\"prompt\": \"...\", \"seed\": 0}")
        body = json.loads(handler.rfile.read(size))
        seed = int(body.get("seed", -1))
    except (ValueError, TypeError, json.JSONDecodeError) as e:
        handler._json(400, {"error": str(e)})
        return
    last = getattr(studio, "last", None)
    prompt = " ".join(str(body.get("prompt", "")).split())
    if last is None or prompt != last["text"] or seed != int(last["tl"].seed):
        handler._json(409, {"error": "pour this sentence first: the wordless pour uses the last painting's noise"})
        return
    try:
        with studio.lock:
            t0 = time.perf_counter()
            studio.painter.guard = not last["plain"]
            tl = Painter.paint(studio.painter, "", seed, record=False, previews=False, safe=True)
            studio._sync()
            pic = srv.blocked_picture() if tl.flagged else tl.final
            out = {"img": srv.jpeg_url(pic), "flagged": bool(tl.flagged), "seed": seed,
                   "seconds": round(time.perf_counter() - t0, 2)}
        print(f"  wordless pour, seed {seed}, {out['seconds']} s", flush=True)
        handler._json(200, out)
    except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
        pass
    except Exception as e:
        oom = isinstance(e, torch.cuda.OutOfMemoryError)
        if oom:
            torch.cuda.empty_cache()
        print(f"wordless failed: {e!r}", flush=True)
        try:
            handler._json(503 if oom else 500, {"error": "the GPU is out of memory" if oom else str(e)})
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass
