"""Two of the report's numbers for a finished picture: CLIPScore against the sentence, LPIPS against another picture.

The page asks after a picture is done, never during a pour. Nothing is painted
and nothing of the last painting is read: the page sends the pictures it already holds.

  POST /score  {"text": "..." or null, "image": "data:image/jpeg;base64,...", "ref": data URL or null}  ->
    {"clip", "clipModel", "lpips", "lpipsNet", "kept", "keptBar", "seconds"}

clip   100 x max(cos(image, text), 0) with CLIP ViT-L/14, the CLIPScore of the report (exp4/scripts/m2_scoring.py).
       null when "text" is null.
lpips  AlexNet LPIPS between "image" and "ref" at 512 x 512, set up as in exp1/scripts/m3_futures.py, whose rule
       is kept = lpips < 0.40. null when "ref" is null. A picture of another size is resized to 512 x 512 first and
       "lpipsNet" says so, because the 0.40 bar was set on 512 x 512 pictures.

The pictures the page holds are JPEGs of the paintings; the report measured the PNGs. Both models load on the first
call, not at start-up. CLIP runs on the CPU: at 1.7 GB it would leave the 8 GB card about half a gigabyte short of
full next to the painter, the judges and Recollect, and the page must never lose a pour to a score. It is the same
model in the same precision, so the number is the report's; a score takes about a second instead of a tenth.
AlexNet is a few megabytes and runs on the painter's device inside the painting lock, so it waits for a pour.
server.py sends /score here; nothing else in it changes.
"""
import base64
import io
import json
import threading
import time

import numpy as np
import torch
from PIL import Image

CLIP_ID = "openai/clip-vit-large-patch14"
CLIP_NAME = "CLIP ViT-L/14"
CLIP_DEVICE = "cpu"
LPIPS_NAME = "AlexNet LPIPS, 512 x 512"
KEEP_TH = 0.40
SIDE = 512
MAX_BODY = 4 * 1024 * 1024

_models = {}
_clip_lock = threading.Lock()      # one CLIP call at a time; the server answers each request on its own thread


def _clip(device):
    if "clip" not in _models:
        from transformers import CLIPModel, CLIPProcessor
        _models["clip"] = (CLIPModel.from_pretrained(CLIP_ID).to(device).eval(), CLIPProcessor.from_pretrained(CLIP_ID))
    return _models["clip"]


def _lpips(device):
    if "lpips" not in _models:
        import lpips
        _models["lpips"] = lpips.LPIPS(net="alex", verbose=False).eval().to(device)
    return _models["lpips"]


def _tensor(out, *names):
    if torch.is_tensor(out):
        return out
    for n in names:
        if getattr(out, n, None) is not None:
            return getattr(out, n)
    raise TypeError("the CLIP model returned no embedding")


def _picture(url, what: str) -> Image.Image:
    if not isinstance(url, str) or not url.startswith("data:image/") or ";base64," not in url:
        raise ValueError(f"\"{what}\" must be a data URL of a picture")
    try:
        return Image.open(io.BytesIO(base64.b64decode(url.split(";base64,", 1)[1]))).convert("RGB")
    except Exception as e:
        raise ValueError(f"\"{what}\" is not a picture that can be read") from e


def clip_score(image: Image.Image, text: str, device: str) -> float:
    model, proc = _clip(device)
    px = proc(images=[image], return_tensors="pt")["pixel_values"].to(device)
    img = torch.nn.functional.normalize(_tensor(model.get_image_features(pixel_values=px), "image_embeds", "pooler_output").float(), dim=-1)
    t = proc(text=[text], return_tensors="pt", padding=True, truncation=True, max_length=77)
    txt = _tensor(model.get_text_features(input_ids=t["input_ids"].to(device), attention_mask=t["attention_mask"].to(device)),
                  "text_embeds", "pooler_output")
    txt = torch.nn.functional.normalize(txt.float(), dim=-1)
    return 100.0 * max(float((img * txt).sum()), 0.0)


def lpips_distance(a: Image.Image, b: Image.Image, device: str):
    """(distance, whether either picture had to be resized to 512 x 512)."""
    resized = a.size != (SIDE, SIDE) or b.size != (SIDE, SIDE)
    if resized:
        a, b = (im if im.size == (SIDE, SIDE) else im.resize((SIDE, SIDE), Image.BICUBIC) for im in (a, b))
    t = lambda im: torch.from_numpy(np.asarray(im, dtype=np.float32) / 127.5 - 1.0).permute(2, 0, 1)[None].to(device)  # noqa: E731
    return float(_lpips(device)(t(a), t(b)).item()), resized


def handle(handler, studio):
    """POST /score, called from server.py's handler."""
    try:
        size = int(handler.headers.get("Content-Length", "0"))
        if size <= 0 or size > MAX_BODY:
            raise ValueError("send a JSON body under 4 MB: {\"text\", \"image\", \"ref\"}")
        body = json.loads(handler.rfile.read(size))
        if not isinstance(body, dict):
            raise ValueError("send a JSON object")
        text = body.get("text")
        text = " ".join(str(text).split()) if text is not None else None
        image = _picture(body.get("image"), "image")
        ref = _picture(body["ref"], "ref") if body.get("ref") is not None else None
    except (ValueError, TypeError, json.JSONDecodeError) as e:
        handler._json(400, {"error": str(e)})
        return
    try:
        t0 = time.perf_counter()
        with torch.no_grad():
            with _clip_lock:
                clip = clip_score(image, text, CLIP_DEVICE) if text else None
            dist, resized = None, False
            if ref is not None:
                with studio.lock:
                    dist, resized = lpips_distance(image, ref, studio.device)
                    studio._sync()
        seconds = time.perf_counter() - t0
    except Exception as e:                                   # the page then shows no score; nothing else changes
        print(f"  score failed: {type(e).__name__}: {e}", flush=True)
        handler._json(500, {"error": f"{type(e).__name__}: {e}"})
        return
    handler._json(200, {"clip": None if clip is None else round(clip, 2), "clipModel": CLIP_NAME,
                        "lpips": None if dist is None else round(dist, 4),
                        "lpipsNet": LPIPS_NAME + (" (resized to 512 x 512 first)" if resized else ""),
                        "kept": None if dist is None else bool(dist < KEEP_TH), "keptBar": KEEP_TH,
                        "seconds": round(seconds, 3)})
