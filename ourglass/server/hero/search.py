"""Search for the demo's opening sentence on the running demo server (http://127.0.0.1:7860).

For every sentence and seed below:
  1. a plain pour (POST /paint, plain, no ink). It is a candidate when the strict judge calls exactly one
     COCO thing "missing" and every other named thing "found".
  2. for a candidate, six possible futures from step 8 (POST /futures): in how many does the judge find the
     missing thing, with the other things still found?
  3. for a candidate, two one-word edits at step 8 (POST /edit): the found animal swapped for another, and
     the setting swapped. The mean absolute pixel difference from the pour says how much the picture moved.

Everything goes through the server's own routes, so what is saved is what the page would show.
Writes candidates.csv, all_pours.csv and, per candidate, <tag>_pour.jpg, <tag>_f0..5.jpg, <tag>_edit_*.jpg and
<tag>_sheet.jpg in this folder.

    python search.py --log <the server's log file>     (w2w environment; needs Pillow and numpy only)

--log is how the script stays out of the way: when lines it did not cause appear in the server's log, someone
is pouring from the page, and it waits until the log has been quiet for two minutes.
"""
import argparse
import base64
import csv
import io
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
URL = "http://127.0.0.1:7860"
AT = 8
SCENE_WORDS = {"field", "meadow", "garden", "beach", "river", "forest", "hill", "kitchen", "snow", "park", "street",
               "table", "rain", "lake"}      # the settings below that server.py treats as scenes, not things

# sentence, the two subjects, the setting word and the word to swap it for
PROMPTS = [
    ("a cat and a dog sitting on a sofa", "cat", "dog", "sofa", "bench"),
    ("a dog and a cat lying on a bed", "dog", "cat", "bed", "sofa"),
    ("a horse and a cow standing in a field", "horse", "cow", "field", "desert"),
    ("a sheep and a dog in a meadow", "sheep", "dog", "meadow", "street"),
    ("a bird and a cat in a garden", "bird", "cat", "garden", "kitchen"),
    ("a dog and a horse on a beach", "dog", "horse", "beach", "street"),
    ("a zebra and a giraffe in a field", "zebra", "giraffe", "field", "forest"),
    ("an elephant and a giraffe by a river", "elephant", "giraffe", "river", "road"),
    ("a bear and a dog in a forest", "bear", "dog", "forest", "kitchen"),
    ("a cow and a sheep on a hill", "cow", "sheep", "hill", "beach"),
    ("a cat and a bird in a kitchen", "cat", "bird", "kitchen", "garden"),
    ("a dog and a sheep in the snow", "dog", "sheep", "snow", "desert"),
    ("a horse and a dog in a park", "horse", "dog", "park", "desert"),
    ("a cat and a teddy bear on a bed", "cat", "bear", "bed", "sofa"),
    ("a dog and a bicycle in a street", "dog", "bicycle", "street", "forest"),
    ("a cat and a laptop on a table", "cat", "laptop", "table", "floor"),
    ("a dog and an umbrella in the rain", "dog", "umbrella", "rain", "snow"),
    ("a bird and a clock in a garden", "bird", "clock", "garden", "library"),
    ("an elephant and a zebra in a field", "elephant", "zebra", "field", "city"),
    ("a cow and a horse by a lake", "cow", "horse", "lake", "road"),
]
SWAP = {"cat": ["bird", "dog"], "dog": ["sheep", "cat"], "horse": ["zebra", "cow"], "cow": ["elephant", "horse"],
        "sheep": ["dog", "cow"], "bird": ["cat", "dog"], "zebra": ["horse", "cow"], "giraffe": ["zebra", "horse"],
        "elephant": ["cow", "bear"], "bear": ["dog", "sheep"], "bicycle": ["motorcycle"], "laptop": ["book"],
        "umbrella": ["kite"], "clock": ["vase"]}


def post(path, body, timeout=180):
    req = urllib.request.Request(URL + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return 200, [json.loads(line) for line in r if line.strip()]
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:300]


def picture(url):
    return Image.open(io.BytesIO(base64.b64decode(url.split(",", 1)[1]))).convert("RGB")


def clean(w):
    return w.strip(".,;:!?").lower()


def states(watched, setting=None):
    """Judge state per named thing. /futures does not mark settings, so the setting word is dropped by name."""
    return {clean(w["word"]): w.get("state", "found" if w["found"] else "missing") for w in watched
            if not w.get("scene") and not (setting in SCENE_WORDS and clean(w["word"]) == setting)}


class Quiet:
    """Waits while the server's log grows by lines this script did not cause."""

    def __init__(self, log):
        self.log, self.size = (Path(log) if log else None), 0
        self.mark()

    def mark(self):
        if self.log:
            time.sleep(0.5)                 # the server prints its last line just after the response ends
            self.size = self.log.stat().st_size

    def wait(self):
        if not self.log:
            return
        while self.log.stat().st_size != self.size:
            print("  someone else is pouring; waiting for two quiet minutes", flush=True)
            self.size = self.log.stat().st_size
            time.sleep(120)


def sheet(tag, title, tiles):
    """tiles: [(caption, PIL image)] in one row, 256 px each."""
    w = 256
    out = Image.new("RGB", (w * len(tiles), w + 54), (250, 248, 243))
    d = ImageDraw.Draw(out)
    d.text((6, 4), title, fill=(20, 20, 20))
    for i, (cap, img) in enumerate(tiles):
        out.paste(img.resize((w, w)), (w * i, 54))
        for k, line in enumerate(cap.split("\n")):
            d.text((w * i + 6, 20 + 14 * k), line, fill=(90, 80, 70))
    out.save(HERE / f"{tag}_sheet.jpg", quality=90)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--log")
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2, 3, 4, 5])
    ap.add_argument("--only", type=int, nargs="*", help="indices into PROMPTS")
    ap.add_argument("--out", help="subfolder of this folder to write into (for a second run of a few candidates)")
    args = ap.parse_args()
    global HERE
    if args.out:
        HERE = HERE / args.out
        HERE.mkdir(exist_ok=True)
    quiet = Quiet(args.log)
    new = not (HERE / "candidates.csv").exists()
    allf = open(HERE / "all_pours.csv", "a", newline="", encoding="utf-8")
    candf = open(HERE / "candidates.csv", "a", newline="", encoding="utf-8")
    allw, candw = csv.writer(allf), csv.writer(candf)
    if new:
        allw.writerow(["sentence", "seed", "states", "candidate"])
        candw.writerow(["tag", "sentence", "seed", "missing", "pour_states", "pour_scores", "futures_back", "futures_states",
                        "edit_subject", "edit_subject_states", "edit_subject_diff", "edit_setting",
                        "edit_setting_states", "edit_setting_diff"])
    for pi, (text, a, b, setting, setting2) in enumerate(PROMPTS):
        if args.only and pi not in args.only:
            continue
        for seed in args.seeds:
            quiet.wait()
            code, rows = post("/paint", {"prompt": text, "seed": seed, "plain": True, "stream": True})
            quiet.mark()
            if code != 200:
                print(text, seed, code, rows, flush=True)
                continue
            meta = rows[0]
            st = states(meta["watched"])
            coco = {clean(w["word"]): w.get("coco") for w in meta["watched"]}
            gone = [w for w, s in st.items() if s == "missing"]
            ok = (not meta["flagged"] and len(gone) == 1 and coco.get(gone[0]) and gone[0] in (a, b)
                  and all(s == "found" for w, s in st.items() if w != gone[0]) and meta["seedUsed"] == seed)
            allw.writerow([text, seed, json.dumps(st), int(bool(ok))])
            allf.flush()
            print(f"{'CANDIDATE' if ok else '         '} {text!r} seed {seed}: {st}", flush=True)
            if not ok:
                continue
            miss = gone[0]
            kept = a if miss == b else b
            tag = f"p{pi:02d}_s{seed}"
            pour = picture([r for r in rows if r["type"] == "frame"][-1]["img"])
            pour.save(HERE / f"{tag}_pour.jpg", quality=93)
            scores = {clean(w["word"]): {"owl": w.get("owl"), "frcnn": w.get("frcnn")} for w in meta["watched"]}
            tiles = [("pour (plain)\n" + " ".join(f"{w}:{s}" for w, s in st.items()), pour)]

            code, rows = post("/futures", {"at": AT, "n": 6, "prompt": text, "seed": seed})
            quiet.mark()
            back, fstates = 0, []
            if code == 200:
                for ev in rows:
                    if ev["type"] != "future":
                        continue
                    fs = states(ev["watched"], setting) if not ev["flagged"] else {}
                    good = bool(fs) and all(s == "found" for s in fs.values())
                    back += good
                    fstates.append(fs)
                    img = picture(ev["img"])
                    img.save(HERE / f"{tag}_f{ev['k']}.jpg", quality=90)
                    tiles.append((f"future {ev['k']}{'  BACK' if good else ''}\n" + " ".join(f"{w}:{s}" for w, s in fs.items()), img))
            else:
                print("  futures", code, rows, flush=True)

            edits = []
            swap = next(x for x in SWAP[kept] if x != miss)
            for kind, old, word in (("subject", kept, swap), ("setting", setting, setting2)):
                sentence = " ".join(word if clean(t) == old else t for t in text.split())
                code, rows = post("/edit", {"at": AT, "prompt": sentence, "seed": seed})
                quiet.mark()
                if code != 200:
                    print("  edit", code, rows, flush=True)
                    edits += [sentence, "", ""]
                    continue
                es = states(rows[0]["watched"])
                img = picture([r for r in rows if r["type"] == "frame"][-1]["img"])
                img.save(HERE / f"{tag}_edit_{kind}.jpg", quality=93)
                diff = float(np.abs(np.asarray(img, np.float32) - np.asarray(pour, np.float32)).mean())
                edits += [sentence, json.dumps(es), round(diff, 1)]
                tiles.append((f"edit at {AT}: {old} -> {word}\n" + " ".join(f"{w}:{s}" for w, s in es.items()) + f"  diff {diff:.0f}", img))
            candw.writerow([tag, text, seed, miss, json.dumps(st), json.dumps(scores), back, json.dumps(fstates)] + edits)
            candf.flush()
            sheet(tag, f"{tag}  {text}  seed {seed}  missing: {miss}  futures back: {back}/6", tiles)
            print(f"  -> {tag}: {miss} missing, back in {back}/6 futures, edits {edits[2::3]}", flush=True)


if __name__ == "__main__":
    main()
