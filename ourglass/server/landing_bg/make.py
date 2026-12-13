"""Background pictures for the landing page, painted by the demo server in the Milestone 3 setting
(POST /paint with "plain": true, 512 x 512, DDIM 30 steps, guidance 7.5, no negative prompt).
Six prompts, four seeds. Writes <prompt>_s<seed>.jpg and runs.csv here.

    python make.py        (the server must be running)
"""
import base64
import csv
import json
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROMPTS = {
    "ink": "ink slowly blooming in clear water, soft light, minimal, pale background, fine art photograph",
    "wash": "watercolor wash of deep blue and rust ink on wet paper, abstract, soft edges",
    "glass": "an antique glass hourglass on a pale linen table, morning light, shallow depth of field",
    "fog": "fog over still water at dawn, muted tones, minimal",
    "macro": "macro of ink clouds in water, dark background, cinematic",
    "sand": "sand falling through an hourglass, soft focus, warm light",
}
SEEDS = range(4)


def main():
    with open(HERE / "runs.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["file", "prompt", "seed", "flagged", "seconds"])
        for key, prompt in PROMPTS.items():
            for seed in SEEDS:
                body = {"prompt": prompt, "seed": seed, "plain": True, "stream": True}
                req = urllib.request.Request("http://127.0.0.1:7860/paint", json.dumps(body).encode(), {"Content-Type": "application/json"})
                try:
                    with urllib.request.urlopen(req, timeout=240) as r:
                        rows = [json.loads(line) for line in r if line.strip()]
                except urllib.error.HTTPError as e:
                    print(key, seed, e.code, e.read().decode()[:200], flush=True)
                    continue
                meta, last = rows[0], [x for x in rows if x["type"] == "frame"][-1]
                name = f"{key}_s{seed}.jpg"
                (HERE / name).write_bytes(base64.b64decode(last["img"].split(",", 1)[1]))
                w.writerow([name, prompt, meta["seedUsed"], int(meta["flagged"]), rows[-1]["timings"]["total"]])
                f.flush()
                print(name, int(meta["flagged"]), rows[-1]["timings"]["total"], flush=True)


if __name__ == "__main__":
    main()
