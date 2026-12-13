"""Run /recollect on the demo server for each object, a few sentences and seeds, with the control.

    python sweep.py [--seeds 0 1 2 3 4 5] [--objects smartwatch candle ...]     (w2w environment)

Writes sweep.csv (one row per painting: what Project 1's classifier and detector said of the LoRA picture
and of the control), every stream as sweep/<object>_p<n>_s<seed>.ndjson, and the two finished pictures as
sweep/<same>_lora.jpg and _control.jpg. The streams are complete /recollect answers, so any of them can be
copied to recorded/ and replayed by the page when the model is not there.

These counts are from the demo server's noise, a few seeds and my own sentences: they describe the demo, and
are not Milestone 3's registered result (Results/m3_p1_lora/summary.json).
"""
import argparse
import base64
import csv
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
URL = "http://127.0.0.1:7860/recollect"
SENTENCES = {
    "smartwatch": ["a smartwatch on a desk", "a photo of a smartwatch on a wooden table", "a smartwatch in a living room"],
    "candle": ["a candle on a desk", "a photo of a candle on a wooden table", "a candle in a living room"],
    "keyboard": ["a keyboard on a desk", "a photo of a keyboard on a wooden table", "a keyboard in a living room"],
    "table fan": ["a table fan on a desk", "a photo of a table fan on a wooden table", "a table fan in a living room"],
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2, 3, 4, 5])
    ap.add_argument("--objects", nargs="+", default=list(SENTENCES))
    args = ap.parse_args()
    out = HERE / "sweep"
    out.mkdir(exist_ok=True)
    new = not (HERE / "sweep.csv").exists()
    with open(HERE / "sweep.csv", "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["object", "sentence", "seed", "tag", "flagged", "cls_id", "cls_score", "cls_is_object", "det_id",
                        "det_score", "det_is_object", "det_box", "control_flagged", "control_cls_id", "control_cls_is_object",
                        "control_det_id", "control_det_is_object", "seconds"])
        for obj in args.objects:
            for n, sentence in enumerate(SENTENCES[obj]):
                for seed in args.seeds:
                    tag = f"{obj.replace(' ', '')}_p{n}_s{seed}"
                    req = urllib.request.Request(URL, json.dumps({"object": obj, "prompt": sentence, "seed": seed, "control": True}).encode(),
                                                 {"Content-Type": "application/json"})
                    t = time.time()
                    try:
                        with urllib.request.urlopen(req, timeout=240) as r:
                            raw = r.read()
                    except urllib.error.HTTPError as e:
                        print(tag, e.code, e.read().decode()[:200], flush=True)
                        continue
                    (out / f"{tag}.ndjson").write_bytes(raw)
                    rows = [json.loads(line) for line in raw.splitlines() if line.strip()]
                    meta, ctrl = rows[0], next(r for r in rows if r["type"] == "control")
                    last = [r for r in rows if r["type"] == "frame"][-1]["img"]
                    (out / f"{tag}_lora.jpg").write_bytes(base64.b64decode(last.split(",", 1)[1]))
                    (out / f"{tag}_control.jpg").write_bytes(base64.b64decode(ctrl["img"].split(",", 1)[1]))
                    e, ce = meta["eye"] or {}, ctrl["eye"] or {}
                    c, d = e.get("classifier") or {}, e.get("detector") or {}
                    cc, cd = ce.get("classifier") or {}, ce.get("detector") or {}
                    w.writerow([obj, sentence, seed, tag, int(meta["flagged"]), c.get("id"), c.get("score"), int(bool(c.get("isObject"))),
                                d.get("id"), d.get("score"), int(bool(d.get("isObject"))), json.dumps(d.get("box")),
                                int(ctrl["flagged"]), cc.get("id"), int(bool(cc.get("isObject"))), cd.get("id"),
                                int(bool(cd.get("isObject"))), round(time.time() - t, 1)])
                    f.flush()
                    print(f"{tag}: classifier {c.get('id')} {c.get('score')} {'yes' if c.get('isObject') else 'no '} | detector {d.get('id')} "
                          f"{d.get('score')} {'yes' if d.get('isObject') else 'no '} | control: classifier {cc.get('id')} "
                          f"{'yes' if cc.get('isObject') else 'no '}, detector {cd.get('id')} | {time.time() - t:.1f} s", flush=True)


if __name__ == "__main__":
    main()
