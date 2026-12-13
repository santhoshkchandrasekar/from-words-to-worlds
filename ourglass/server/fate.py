"""When each named thing is in the picture: the judge's rule run on the model's guesses along the way.

After every step the sampler has a guess of the finished picture (DDIM's predicted x0, the frames the
page shows). This runs the same found/missing rule as the finished picture's verdict on a few of those
guesses, so the page can draw, for every named thing, the steps at which the judge already finds it
and the steps at which it does not. Nothing is painted again: the guesses are those of the last painting.

  POST /fate  {"prompt": "...", "seed": 0}  ->
    {"steps": [3, 6, ..., 30], "rows": [{"index", "word", "found": [bool per step], "owl": [score per step]}],
     "seconds"}

"prompt" and "seed" must be those of the painting the page is showing; a mismatch is answered with 409.
A picture the safety filter blocked has no rows. server.py sends /fate here; nothing else in it changes.
"""
import json
import time

import torch

STEPS_AT = tuple(range(3, 31, 3))


def trace(studio, last):
    tl, words, heads = last["tl"], last["words"], last["heads"]
    nouns = [words[i] for i in heads]
    if tl.flagged or not nouns:
        return [], []
    have = sorted(tl.x0)
    steps = [s for s in STEPS_AT if (s - 1) in have]
    rows = [{"index": int(i), "word": words[i], "found": [], "owl": []} for i in heads]
    for s in steps:
        pic = tl.final if s == steps[-1] and s == len(have) else studio.decode(tl.x0[s - 1])
        for row, v in zip(rows, studio.judge(pic, nouns)):
            row["found"].append(bool(v["found"]))
            row["owl"].append(v["owl"])
    return steps, rows


def handle(handler, studio):
    """POST /fate, called from server.py's handler."""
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
        handler._json(409, {"error": "pour this sentence first: the trace reads the last painting"})
        return
    try:
        with studio.lock:
            t0 = time.perf_counter()
            with torch.no_grad():
                steps, rows = trace(studio, last)
            studio._sync()
            out = {"steps": steps, "rows": rows, "seconds": round(time.perf_counter() - t0, 2)}
        print(f"  fate trace, {len(rows)} things at {len(steps)} steps, {out['seconds']} s", flush=True)
        handler._json(200, out)
    except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
        pass
    except Exception as e:
        oom = isinstance(e, torch.cuda.OutOfMemoryError)
        if oom:
            torch.cuda.empty_cache()
        print(f"fate trace failed: {e!r}", flush=True)
        try:
            handler._json(503 if oom else 500, {"error": "the GPU is out of memory" if oom else str(e)})
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass
