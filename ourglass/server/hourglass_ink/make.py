"""Hourglass with red ink, painted by the demo server (http://127.0.0.1:7860/paint): four wordings, six seeds,
once in the Milestone 3 setting (plain) and once with the demo's guards (fixed negative prompt, Attend-and-Excite,
repaint). Writes <wording>_s<seed>_<mode>.jpg and runs.csv here.

    python make.py        (w2w environment; the server must be running)
"""
import base64
import csv
import json
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROMPTS = {
    "a": "a glass hourglass with wooden caps, red ink dripping into water, ink clouds swirling, studio photograph, soft pale blue background, high detail",
    "b": "a studio photograph of an hourglass with a dark wooden top and base, red ink swirling in the upper bulb and falling into clear water below, pale blue background",
    "c": "an hourglass filled with water, a drop of red ink blooming into soft red clouds inside the glass, dark wood frame, front view, pale blue white backdrop, product photograph",
    "d": "a glass hourglass with wooden caps, the word DOG written in red ink, red ink clouds in water, studio photograph, pale blue background",
}
SEEDS = range(6)


def main():
    with open(HERE / "runs.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["file", "wording", "prompt", "mode", "asked_seed", "seed_used", "paintings", "flagged", "seconds"])
        for mode in ("plain", "guarded"):
            for key, prompt in PROMPTS.items():
                for seed in SEEDS:
                    body = {"prompt": prompt, "seed": seed, "plain": mode == "plain", "stream": True}
                    req = urllib.request.Request("http://127.0.0.1:7860/paint", json.dumps(body).encode(), {"Content-Type": "application/json"})
                    try:
                        with urllib.request.urlopen(req, timeout=240) as r:
                            rows = [json.loads(line) for line in r if line.strip()]
                    except urllib.error.HTTPError as e:
                        print(key, seed, mode, e.code, e.read().decode()[:200], flush=True)
                        continue
                    meta, last = rows[0], [x for x in rows if x["type"] == "frame"][-1]
                    name = f"{key}_s{seed}_{mode}.jpg"
                    (HERE / name).write_bytes(base64.b64decode(last["img"].split(",", 1)[1]))
                    w.writerow([name, key, prompt, mode, seed, meta["seedUsed"], len(meta["attempts"]), int(meta["flagged"]),
                                rows[-1]["timings"]["total"]])
                    f.flush()
                    print(name, "seed used", meta["seedUsed"], "paintings", len(meta["attempts"]), rows[-1]["timings"]["total"], flush=True)


if __name__ == "__main__":
    main()
