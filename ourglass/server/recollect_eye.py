"""The Eye's detector for recollect.py, run as a helper process in a Python that has ultralytics.

Project 1's detector is a YOLO model (ultralytics), and the demo server's environment does not have that
package, so recollect.py starts this file with another interpreter and talks to it over its pipes. Nothing
here is new modelling: the weights, input size, threshold and duplicate rule are the ones the Eye's app
(PROJECT - 1/EYE_DEPLOY/m2_eye_app_v35.py) reads from "M2 extra/selected_model.json" and uses for one
uploaded photo that is not a grid, and the picture is prepared as its run_model() prepares it.

    python recollect_eye.py <the Eye's project folder> [cpu|cuda]

It prints one line "@@ {...}" when the model is ready, then for every line {"path": "<picture>"} on stdin
one line "@@ {"boxes": [{"id": "OBJ046", "score": 0.91, "box": [x1, y1, x2, y2]}], "ms": 412}" with
boxes in the picture's own pixels, best first. Any other output (ultralytics may print) carries no "@@".
"""
import json
import sys
import time
from pathlib import Path

from PIL import Image

IMGSZ = 1120            # the Eye's base canvas (m2_eye_app_v35.py: TILE, IMGSZ, CONF_FLOOR = 224, 1120, 0.01)


def say(obj):
    sys.stdout.write("@@ " + json.dumps(obj) + "\n")
    sys.stdout.flush()


def find_weights(project: Path, sel: dict) -> Path:
    """selected_model.json holds the path on the machine that trained; the same file sits under this folder."""
    w = Path(sel["weights"])
    if w.exists():
        return w
    parts = [x for x in str(sel["weights"]).replace("\\", "/").split("/") if x]
    return project.joinpath(*parts[parts.index("M2 extra"):])


def iou(a, b):
    iw, ih = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    if iw <= 0 or ih <= 0:
        return 0.0
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - iw * ih
    return iw * ih / u if u > 0 else 0.0


def detect(model, img, imgsz, conf, nms, device):
    """run_model() and select() of the Eye's app for a scene: the picture scaled by imgsz / 1120, pasted at the
    top left of a grey imgsz canvas, boxes at or above the scene threshold, overlapping boxes removed."""
    w0, h0 = img.size
    s = imgsz / IMGSZ
    if s != 1:
        img = img.resize((max(1, round(w0 * s)), max(1, round(h0 * s))), Image.Resampling.BICUBIC)
    w, h = img.size
    padded = w <= imgsz and h <= imgsz
    if padded:
        canvas = Image.new("RGB", (imgsz, imgsz), (128, 128, 128))
        canvas.paste(img, (0, 0))
        img = canvas
    r = model.predict(img, imgsz=imgsz, conf=0.01, max_det=100, verbose=False, device=device)[0]
    raw = []
    for c, p, b in zip(r.boxes.cls.cpu().numpy(), r.boxes.conf.cpu().numpy(), r.boxes.xyxy.cpu().numpy()):
        x1, y1, x2, y2 = map(float, b)
        if padded:
            if (x1 + x2) / 2 > w or (y1 + y2) / 2 > h:
                continue
            x2, y2 = min(x2, w), min(y2, h)
        raw.append((int(c), float(p), (x1 / s, y1 / s, x2 / s, y2 / s)))
    keep = []
    for p in sorted((p for p in raw if p[1] >= conf), key=lambda q: -q[1]):
        if nms is None or all(iou(p[2], k[2]) < nms for k in keep):
            keep.append(p)
    return keep, raw


def main():
    project = Path(sys.argv[1])
    device = sys.argv[2] if len(sys.argv) > 2 else "cpu"
    sel = json.loads((project / "M2 extra" / "selected_model.json").read_text())
    weights = find_weights(project, sel)
    imgsz, conf = int(sel.get("imgsz", IMGSZ)), float(sel["threshold_scene"])
    nms = None if sel.get("scene_nms") is None else float(sel["scene_nms"])
    from ultralytics import YOLO
    model = YOLO(str(weights))
    detect(model, Image.new("RGB", (512, 512), (128, 128, 128)), imgsz, conf, nms, device)       # the first call is slow
    say({"ready": True, "model": sel.get("name"), "weights": str(weights), "imgsz": imgsz, "threshold": conf,
         "nms": nms, "device": device, "classes": len(model.names)})
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            t = time.perf_counter()
            with Image.open(json.loads(line)["path"]) as im:
                keep, raw = detect(model, im.convert("RGB"), imgsz, conf, nms, device)
            best = max(raw, key=lambda q: q[1], default=None)
            say({"boxes": [{"id": model.names[c], "score": round(p, 4), "box": [round(v, 1) for v in b]} for c, p, b in keep],
                 "below": None if best is None or keep else {"id": model.names[best[0]], "score": round(best[1], 4)},
                 "ms": round((time.perf_counter() - t) * 1000)})
        except Exception as e:                       # one bad picture must not end the helper
            say({"error": repr(e)})


if __name__ == "__main__":
    main()
