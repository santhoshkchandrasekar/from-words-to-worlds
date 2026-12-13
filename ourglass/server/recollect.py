"""Recollect: an object from the first course project, painted with its Milestone 3 LoRA and shown to Project 1.

Milestone 3, E5 (exp1/scripts/m3_p1_lora.py) taught Stable Diffusion four of Project 1's objects, one rank-8
LoRA each, and found that Project 1's own classifier recognises the pictures far more often with the LoRA
than without. This module runs one such painting live: the sentence is painted in the Milestone 3 setting
with the object's LoRA loaded, the LoRA is unloaded again, and the picture is given to Project 1's two models.

  POST /recollect  {"object": "smartwatch" | "candle" | "keyboard" | "table fan", "prompt": "...", "seed": 0,
                    "control": true}                                   ->  JSON lines, as /paint streams them

    {"type": "meta", ...}      the fields of /paint for the LoRA painting (plain, one painting, no ink), plus
        recollect   {object, id, name, typed, loraPrompt, controlPrompt, lora {rank, steps, file}, seconds {...}}
        eye         what Project 1 says of the LoRA picture:
                    classifier {id, name, score, isObject, objectScore, top [[id, name, score] x 3]}
                    detector   {id, name, score, box [x1, y1, x2, y2] as fractions of the picture (y down),
                                isObject, others [...]}  box and id are null when the detector finds nothing
                                at its threshold; null altogether when the detector could not be run
                    (both null when the safety filter blocked the picture)
        detectorInfo  {model, imgsz, threshold, nms, device}, or {"error": ...}
    {"type": "control", "img", "flagged", "prompt", "eye": {...}}      only with "control": true: the same
                               seed and sentence without "sks" and without the LoRA, with Project 1's verdict
    {"type": "frame", "step": k, "img": ...}                           k = 0..30, the LoRA painting
    {"type": "done", "timings": {...}}

The sentence must name the object ("a smartwatch on a desk"). The LoRAs were trained on "a photo of sks <name>",
so "sks" is put before the name for the LoRA painting when it is not there already; the control is the sentence
without it. The keyboard's trained name is "computer keyboard".

What is and is not Milestone 3 here. The LoRA files, the classifier (Project 1's ConvNeXt-Tiny, rebuilt and fed
exactly as m3_p1_lora.Classifier does, which Milestone 3 checked against Project 1's stored probabilities) and the
sampler settings (DDIM, 30 steps, guidance 7.5, safety checker on) are those of E5. The starting noise is the demo
server's (drawn on the GPU), not E5's, so a seed here is not the same picture as that seed in E5. The detector
(Project 1's YOLO, as its Eye app runs it on one uploaded photo) was never part of E5: its box on a generated
picture is shown as an observation, and there is no registered number behind it.

The LoRA is loaded and unloaded inside the GPU lock, so no other painting ever sees it; Milestone 3 found the
plain model repaints pixel for pixel after unloading (milestone-3/exp1/Results/m3_p1_lora/unload_check.json).
The painting kept for /futures, /fate and /edit is not replaced.
server.py sends /recollect here; nothing else in it changes.
"""
import json
import os
import queue
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
OBJECTS = {"smartwatch": ("OBJ046", "smartwatch", 45), "candle": ("OBJ037", "candle", 36),
           "keyboard": ("OBJ012", "computer keyboard", 11), "table fan": ("OBJ041", "table fan", 40)}
LORA_FILE = "pytorch_lora_weights.safetensors"
LORA_DIR = Path(os.environ.get("RECOLLECT_LORA_DIR", HERE / "recollect" / "lora"))     # copies of E5's four files
# Project 1 as the Eye is deployed: the classifier's best.pt, the detector's weights and selected_model.json
# (not in this repository; point EYE_PROJECT_DIR at the folder)
EYE_PROJECT = Path(os.environ.get("EYE_PROJECT_DIR", HERE / "recollect" / "eye"))
CLS_WEIGHTS = EYE_PROJECT / "milestone1_outputs_v2" / "experiments" / "E_convnext_tiny_finetune" / "best.pt"
# a Python that has ultralytics (the server's environment does not); the detector runs there, on the CPU, so it
# takes nothing from the 8 GB card the painter needs
EYE_PYTHON = os.environ.get("EYE_PYTHON", sys.executable)
EYE_DEVICE = os.environ.get("EYE_DEVICE", "cpu")
N_CLASSES, IMG = 73, 224
RETRY_AFTER = 60.0          # a request waits for the detector inside the GPU lock, so a broken one is not retried at once
MEAN, STD = (0.485, 0.456, 0.406), (0.229, 0.224, 0.225)


def object_names() -> dict:
    """Object ID -> the name in the course's object list (shown beside an ID that is not one of the four)."""
    names = {}
    try:
        import csv
        with open(EYE_PROJECT / "object_list.csv", encoding="utf-8", errors="replace", newline="") as f:
            for row in csv.reader(f):
                for i, cell in enumerate(row):
                    c = cell.strip()
                    if len(c) == 6 and c.startswith("OBJ") and c[3:].isdigit() and i > 0:
                        names[c] = row[i - 1].strip()
    except OSError:
        pass
    return names


class Classifier:
    """Project 1's classifier as m3_p1_lora.Classifier builds and feeds it: torchvision ConvNeXt-Tiny with a
    73-way last layer and best.pt loaded, the picture squashed to 224 x 224 (bicubic), ImageNet normalisation,
    channels-last, fp16 autocast. Class k is OBJ(k+1)."""

    def __init__(self, device: str):
        import torch.nn as nn
        from torchvision import models, transforms as T
        m = models.convnext_tiny(weights=None)
        m.classifier[2] = nn.Linear(m.classifier[2].in_features, N_CLASSES)
        m.load_state_dict(torch.load(CLS_WEIGHTS, map_location="cpu"))
        self.device = torch.device(device)
        self.model = m.to(self.device, memory_format=torch.channels_last).eval()
        self.tf = T.Compose([T.ToTensor(), T.Normalize(MEAN, STD)])

    @torch.no_grad()
    def probs(self, img):
        from PIL import Image
        x = self.tf(img.convert("RGB").resize((IMG, IMG), Image.Resampling.BICUBIC))[None]
        x = x.to(self.device).to(memory_format=torch.channels_last)
        with torch.autocast(device_type=self.device.type, dtype=torch.float16, enabled=self.device.type == "cuda"):
            return self.model(x).float().softmax(1)[0].cpu().numpy()


class Detector:
    """recollect_eye.py in the other Python, started once and kept; one picture in, its boxes out."""

    def __init__(self):
        self.lines = queue.Queue()
        self.proc = subprocess.Popen([EYE_PYTHON, "-u", str(HERE / "recollect_eye.py"), str(EYE_PROJECT), EYE_DEVICE],
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                     text=True, encoding="utf-8")
        threading.Thread(target=self._pump, daemon=True).start()
        try:
            self.info = self._read(90)             # loading ultralytics and the weights takes about 10 s
        except Exception:
            self.close()
            raise
        self.info.pop("ready", None)
        self.info.pop("weights", None)             # a path on this laptop: not for the page

    def _pump(self):
        for line in self.proc.stdout:
            if line.startswith("@@ "):
                self.lines.put(line[3:])
        self.lines.put(None)

    def _read(self, timeout: float) -> dict:
        try:
            line = self.lines.get(timeout=timeout)
        except queue.Empty:
            raise RuntimeError("the detector did not answer in time")
        if line is None:
            raise RuntimeError("the detector's helper process ended")
        out = json.loads(line)
        if "error" in out:
            raise RuntimeError(out["error"])
        return out

    def boxes(self, img) -> dict:
        fd, path = tempfile.mkstemp(suffix=".png")
        os.close(fd)
        try:
            img.save(path)
            self.proc.stdin.write(json.dumps({"path": path}) + "\n")
            self.proc.stdin.flush()
            return self._read(30)
        finally:
            try:
                os.unlink(path)
            except OSError:
                pass

    def close(self):
        try:
            self.proc.kill()
        except OSError:
            pass


class Eye:
    """Both of Project 1's models, loaded at the first request and kept. A detector that cannot start or answer
    is reported and tried again at the next request; the classifier is required."""

    def __init__(self):
        self.cls, self.det, self.det_error, self.names = None, None, None, None
        self.det_failed = 0.0                      # when the detector last failed: it is not tried again for RETRY_AFTER s
        self.guard = threading.Lock()

    def look(self, img, obj_id: str, label: int, device: str) -> tuple[dict, dict]:
        with self.guard:
            try:
                if self.cls is None:
                    self.cls, self.names = Classifier(device), object_names()
                p = self.cls.probs(img)
            except Exception as e:                 # the picture is already painted: send it without a verdict
                print(f"  Project 1's classifier is not available: {e!r}", flush=True)
                return {"classifier": None, "detector": None, "error": str(e)}, {"error": str(e)}
            top = [int(i) for i in p.argsort()[::-1][:3]]
            oid = lambda k: f"OBJ{k + 1:03d}"
            name = lambda i: self.names.get(i, "")
            out = {"classifier": {"id": oid(top[0]), "name": name(oid(top[0])), "score": round(float(p[top[0]]), 4),
                                  "isObject": top[0] == label, "objectScore": round(float(p[label]), 4),
                                  "top": [[oid(k), name(oid(k)), round(float(p[k]), 4)] for k in top]},
                   "detector": None}
            try:
                if self.det is None:
                    if time.monotonic() - self.det_failed < RETRY_AFTER:
                        raise RuntimeError(self.det_error or "the detector is not running")
                    self.det = Detector()
                r = self.det.boxes(img)
                w, h = img.size
                frac = lambda b: [round(b[0] / w, 4), round(b[1] / h, 4), round(b[2] / w, 4), round(b[3] / h, 4)]
                found = [{"id": b["id"], "name": name(b["id"]), "score": b["score"], "box": frac(b["box"])} for b in r["boxes"]]
                best = next((b for b in found if b["id"] == obj_id), found[0] if found else None)   # the object's box when it has one
                out["detector"] = {"id": best and best["id"], "name": best and best["name"], "score": best and best["score"],
                                   "box": best and best["box"], "isObject": bool(best) and best["id"] == obj_id,
                                   "others": [b for b in found if b is not best][:4], "ms": r.get("ms"),
                                   "strongestBelowThreshold": r.get("below")}
                self.det_error = None
            except Exception as e:                 # no box is better than no picture: report it and carry on
                if self.det is not None or time.monotonic() - self.det_failed >= RETRY_AFTER:
                    print(f"  the Eye's detector is not available: {e!r}", flush=True)
                    self.det_failed = time.monotonic()
                self.det_error = str(e)
                if self.det is not None:
                    self.det.close()
                self.det = None
            return out, (dict(self.det.info) if self.det else {"error": self.det_error})


EYE = Eye()


def warm(device: str, lock=None):
    """Load both of Project 1's models before the first request (server.py calls this on a thread at start-up):
    the detector's helper takes about 10 s to start, which would otherwise fall on the first recollect."""
    from PIL import Image
    try:
        with lock or threading.Lock():             # the GPU lock, as a request holds it
            _, info = EYE.look(Image.new("RGB", (512, 512), (128, 128, 128)), "OBJ046", 45, device)
        print(f"the Eye is ready: classifier on {device}, detector {info}", flush=True)
    except Exception as e:
        print(f"the Eye could not be loaded: {e!r}", flush=True)


def sentences(prompt: str, name: str) -> tuple[str, str]:
    """(the LoRA's sentence, the control's sentence): "sks" before the object's name, and without it. Raises
    ValueError when the sentence does not name the object."""
    words = " ".join(prompt.split()).split(" ")
    plain = [w for w in words if w.lower() != "sks"]
    low = [w.strip(".,;:!?").lower() for w in plain]
    target = name.split()
    spot = next((i for i in range(len(low) - len(target) + 1) if low[i:i + len(target)] == target), None)
    if spot is None and len(target) > 1:           # "keyboard" for "computer keyboard": the trained name is put in
        spot = next((i for i, w in enumerate(low) if w == target[-1]), None)
        if spot is not None:
            tail = plain[spot][len(target[-1]):]
            plain[spot:spot + 1] = target[:-1] + [target[-1] + tail]
    if spot is None:
        raise ValueError(f"the sentence has to name the object: {name}")
    return " ".join(plain[:spot] + ["sks"] + plain[spot:]), " ".join(plain)


def stream(studio, key: str, prompt: str, seed: int, control: bool, alive=lambda: True):
    srv = sys.modules.get("server") or sys.modules["__main__"]      # server.py, however it was started
    obj_id, name, label = OBJECTS[key]
    weights = LORA_DIR / obj_id / LORA_FILE
    if not weights.is_file():
        raise ValueError(f"the LoRA for {name} is not on this machine: {weights}")
    lora_text, control_text = sentences(prompt, name)
    t0 = time.perf_counter()
    text, words, word_slots, content, heads = studio.prepare(lora_text)       # ValueError when it does not fit
    painter, pipe = studio.painter, studio.painter.pipe
    with studio.lock:
        if not alive():
            return
        painter.guard = False                          # the Milestone 3 setting for both paintings
        secs, ctrl = {}, None
        if control:
            t = time.perf_counter()
            c = painter.paint(control_text, seed, record=True, safe=True)     # recorded, so it is /paint's plain picture exactly
            studio._sync()
            secs["control"] = round(time.perf_counter() - t, 2)
            t = time.perf_counter()
            ceye = (None, None) if c.flagged else EYE.look(c.final, obj_id, label, studio.device)
            secs["controlLook"] = round(time.perf_counter() - t, 2)
            ctrl = {"type": "control", "img": srv.jpeg_url(srv.blocked_picture() if c.flagged else c.final, quality=93),
                    "flagged": bool(c.flagged), "prompt": control_text, "eye": ceye[0]}
        try:
            t = time.perf_counter()
            pipe.load_lora_weights(str(weights.parent), weight_name=LORA_FILE, adapter_name=obj_id)
            painter._mode = None                       # the painter puts its attention recorders back before it paints
            secs["load"] = round(time.perf_counter() - t, 2)
            t = time.perf_counter()
            tl = painter.paint(text, seed, record=True, safe=True, keep_x0=range(srv.STEPS))
            studio._sync()
            secs["paint"] = round(time.perf_counter() - t, 2)
        finally:                                       # whatever happened, the next painting gets the plain model
            t = time.perf_counter()
            try:
                pipe.unload_lora_weights()
            except Exception as e:
                print(f"THE LORA DID NOT UNLOAD ({e!r}): restart the server before the next painting", flush=True)
                raise
            finally:
                painter._mode = None
            secs["unload"] = round(time.perf_counter() - t, 2)
        t = time.perf_counter()
        nouns = [words[i] for i in heads]
        verdicts = studio.judge(tl.final, nouns) if not tl.flagged else []
        eye, det_info = (None, None) if tl.flagged else EYE.look(tl.final, obj_id, label, studio.device)
        if det_info is None:
            det_info = dict(EYE.det.info) if EYE.det else {"error": EYE.det_error or "not started"}
        secs["look"] = round(time.perf_counter() - t, 2)
        tries = [{"seed": seed, "flagged": bool(tl.flagged), "found": sum(v["found"] for v in verdicts), "of": len(nouns),
                  "excite": False, "exciteIters": 0}]
        meta = studio._meta(text, seed, words, word_slots, content, heads, verdicts, tl, seed, tries, True)
        meta.update({"ink": None, "eye": eye, "detectorInfo": det_info,
                     "recollect": {"object": key, "id": obj_id, "name": name, "typed": " ".join(prompt.split()),
                                   "loraPrompt": text, "controlPrompt": control_text,
                                   "lora": {"rank": 8, "steps": 800, "file": f"{obj_id}/{LORA_FILE}"}, "seconds": secs}})
        yield meta
        if ctrl:
            yield ctrl
        t = time.perf_counter()
        for k, lat in [(0, tl.latents[0])] + [(i + 1, tl.x0[i]) for i in sorted(tl.x0)]:
            pic = srv.blocked_picture() if tl.flagged else studio.decode(lat)
            yield {"type": "frame", "step": k, "img": srv.jpeg_url(pic, quality=93 if k == srv.STEPS else 80)}
        secs["frames"] = round(time.perf_counter() - t, 2)
    yield {"type": "done", "timings": {**secs, "total": round(time.perf_counter() - t0, 2)}}


def handle(handler, studio):
    """POST /recollect, called from server.py's handler."""
    srv = sys.modules.get("server") or sys.modules["__main__"]
    try:
        size = int(handler.headers.get("Content-Length", "0"))
        if size <= 0 or size > 4096:
            raise ValueError("send a small JSON body: {\"object\": \"smartwatch\", \"prompt\": \"...\", \"seed\": 0}")
        body = json.loads(handler.rfile.read(size))
        key = " ".join(str(body.get("object", "")).lower().split())
        key = "keyboard" if key == "computer keyboard" else key
        prompt = str(body.get("prompt", "")).strip()[:srv.MAX_CHARS]
        seed = int(body.get("seed", 0)) % 2 ** 31
        control = bool(body.get("control", False))
        if key not in OBJECTS:
            raise ValueError("object is one of: " + ", ".join(OBJECTS))
        if not prompt:
            raise ValueError("type a sentence first")
    except (ValueError, TypeError, OverflowError, AttributeError, json.JSONDecodeError) as e:
        handler._json(400, {"error": str(e)})
        return
    gen = stream(studio, key, prompt, seed, control, alive=handler._alive)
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
                e = ev["eye"] or {}
                c, d = e.get("classifier") or {}, e.get("detector") or {}
                print(f"  recollect {key}: classifier {c.get('id')} {c.get('score')}, detector {d.get('id')} {d.get('score')}: "
                      f"{ev['prompt']!r}", flush=True)
            elif ev["type"] == "done":
                print(f"  recollect frames sent, {ev['timings']}", flush=True)
    except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
        print("  the page left before the last frame of the recollect", flush=True)
    except Exception as e:
        oom = isinstance(e, torch.cuda.OutOfMemoryError)
        if oom:
            torch.cuda.empty_cache()
        print(f"recollect failed: {e!r}", flush=True)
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
