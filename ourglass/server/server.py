"""Model server for OurGlass, the live demo (the pages are in ourglass/web/).

Paints a typed sentence with the team's own sampler and hands the page everything it shows:

  * Stable Diffusion 1.5 with its CLIP ViT-L/14 text encoder, frozen, DDIM, 30 steps, guidance 7.5,
    painted by `Painter` from milestone-2/exp1 (src/w2w/rewind.py), which records cross-attention
    at every step and decodes DDIM's predicted final picture (x0) after every step;
  * each word's attention per step, pooled from the 64 x 64 latent grid to 16 x 16 (as in
    scripts/m2_detector.py), and its share of the attention given to the sentence's content words;
  * the commit step of every word (w2w.attention.commit_step, r >= 0.8 against its final layout);
  * for every watched noun, found or missing on the finished picture under the group's judge rule
    (scripts/m2_timing.py: present when Faster R-CNN v2 >= 0.5 or OWL-ViT >= 0.1). OWL-ViT reads
    any noun; Faster R-CNN is asked only for nouns that name a COCO class.

Run from anywhere, with the packages pinned in ourglass/deploy/modal/requirements-modal.txt (the versions of
milestone-3/exp1/requirements.txt, plus peft for the LoRAs):

    python server.py            then open http://127.0.0.1:7860/

It listens on 127.0.0.1 only, so nothing outside this computer can reach it. Online, the same server runs
unchanged on a Modal GPU behind ourglass/deploy/modal/gate.py, and the pages come from Fly (ourglass/deploy/fly).

  GET  /          the OurGlass page (ourglass/web/index.html as deployed, with its public layer switched off:
                  on your own GPU there are no credits, no waking and no recorded stand-ins)
  GET  /lore      Build-lore, how the project was made (ourglass/web/lore.html)
  GET  /phone/    the phone edition; any other GET is a file under ourglass/web/ (recordings, films, fonts)
  POST /paint     {"prompt": "...", "seed": 0}                  ->  one JSON object (Studio.paint)
                  {"prompt": "...", "seed": 0, "stream": true}  ->  JSON lines (Studio.paint_stream);
                                                                    the page uses this one
  POST /futures   {"at": 8, "n": 6, "prompt", "seed"}           ->  JSON lines: six futures of the last painting (futures.py)
  POST /edit      the last painting carried on from a step with a new sentence (edit.py)
  POST /fate      the judge's rule on the guesses along the way (fate.py)
  POST /wordless  the same noise with an empty sentence (futures.py)
  POST /recollect a Project 1 object painted with its LoRA and shown to the Eye (recollect.py)
  POST /score     CLIPScore and LPIPS of pictures the page holds (score.py)
"""
import argparse
import base64
import io
import json
import os
import re
import select
import socket
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
EXP1 = REPO / "milestone-2" / "exp1"
WEB = REPO / "ourglass" / "web"                  # the pages and recordings exactly as deployed at ourglass.fly.dev
PUBLIC_ON, PUBLIC_OFF = b"window.__ogPublic = true;", b"window.__ogPublic = false;"
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".json": "application/json", ".ndjson": "application/x-ndjson", ".jpg": "image/jpeg", ".png": "image/png",
         ".webp": "image/webp", ".svg": "image/svg+xml", ".ico": "image/x-icon", ".mp4": "video/mp4", ".webm": "video/webm",
         ".woff2": "font/woff2", ".webmanifest": "application/manifest+json", ".txt": "text/plain; charset=utf-8"}
# The repo's milestone-2 package and scripts come first, ahead of any older w2w installed in the env.
sys.path[:0] = [str(EXP1 / "src"), str(EXP1 / "scripts"), str(HERE)]
os.environ.setdefault("HF_HUB_OFFLINE", "1")      # every weight is already in the local cache

import numpy as np  # noqa: E402
import torch  # noqa: E402
import torch.nn.functional as F  # noqa: E402
from PIL import Image  # noqa: E402

from w2w.attention import commit_step, is_content  # noqa: E402
from w2w.generate import SD_ID  # noqa: E402
from guard import NEGATIVE, GuardedPainter  # noqa: E402
from m2_timing import DET_TH, OWL_TH, judge_group, whitespace_word_slots  # noqa: E402
from pilot_moments import SYNONYMS  # noqa: E402

STEPS, GUIDANCE = 30, 7.5
POOL = 4                       # 64 x 64 attention grid to 16 x 16, as scripts/m2_detector.py does
MAX_CHARS, MAX_TOKENS = 300, 75
COMMIT_MIN = 7                 # steps commit_step needs (its reference window, the ignored last step, and one more)
OWL_ID = "google/owlvit-base-patch32"
# The guards (guard.py and the retry below); off with --plain, which is the Milestone 3 setting exactly
MAX_ATTEMPTS = 3               # paintings per pour at most: the first, then new seeds while one is blacked out
RETRY_BUDGET = 12.5           # or misses a named thing; a third only while it would still end inside this many seconds
EXCITE_MAX = 4                 # Attend-and-Excite on at most this many named things, when there are two or more
# Places and surfaces: watched and judged like any noun, but they are the setting, not a thing to keep alive,
# so they neither switch Attend-and-Excite on nor ask for a repaint when the judge misses them (OWL-ViT
# often misses a "kitchen" or a "beach" that is plainly there, and each repaint costs about 4 s).
SCENES = {"beach", "field", "fields", "meadow", "kitchen", "classroom", "room", "bedroom", "office", "desert",
          "forest", "woods", "jungle", "park", "garden", "river", "lake", "ocean", "sea", "sky", "street", "road",
          "city", "town", "village", "square", "mountain", "mountains", "hill", "hills", "moon", "space", "night",
          "snow", "grass", "water", "background", "landscape", "skyline", "sunset", "sunrise", "rain", "studio",
          "table", "floor", "wall", "ground", "plate", "pool", "stage", "restaurant", "library", "market", "farm",
          # the medium or amount a picture is "of", not a thing in it ("a photo of a cat", "a pair of shoes")
          "photo", "photograph", "picture", "image", "painting", "drawing", "sketch", "illustration", "art",
          "portrait", "render", "rendering", "poster", "style", "pair", "group", "couple", "bunch", "lot", "kind"}

# ------------------------------------------------------------------ which words to watch

DETERMINERS = {"a", "an", "the", "his", "her", "their", "my", "our", "its", "this", "that", "these", "those",
               "some", "one", "two", "three", "four", "five", "six", "several", "many", "few", "each", "every"}
PREPOSITIONS = {"beside", "behind", "under", "beneath", "below", "above", "across", "along", "against", "among",
                "between", "inside", "outside", "onto", "toward", "towards", "underneath", "atop", "past", "without",
                "like", "as", "or", "but", "than", "out", "off", "back", "front", "top", "side"}
PEOPLE = {"man", "men", "woman", "women", "person", "people", "boy", "boys", "girl", "girls", "child",
          "children", "kid", "kids", "guy", "guys", "lady", "ladies", "player", "players", "surfer", "surfers",
          "skier", "skiers", "skateboarder", "skateboarders", "baby", "toddler", "chef", "rider", "riders"}
VERBS = {"is", "are", "was", "were", "sits", "stands", "lies", "holds", "rides", "walks", "runs", "looks",
         "eats", "plays", "flies", "jumps", "sit", "stand", "lie", "hold", "ride", "walk", "run", "look", "eat",
         "play", "fly", "jump", "parked", "made", "filled", "covered", "topped", "seen", "shown", "next"}


# States that follow their noun ("a fox asleep in the snow"): they end the noun phrase, so the head is the noun
STATES = {"asleep", "awake", "alone", "alive", "afloat", "ablaze", "aglow", "together", "nearby", "outdoors",
          "indoors", "outside", "inside", "upside", "down", "up", "away", "apart", "ahead", "overhead"}


def is_scene(word: str, index: int) -> bool:
    """The setting, not a thing: a listed place or surface, or a place name (a capitalised word that is not the
    first word of the sentence)."""
    return clean(word) in SCENES or (index > 0 and word[:1].isupper())


def clean(word: str) -> str:
    return re.sub(r"[^a-z]", "", word.lower())


def watched_nouns(words: list[str]) -> list[int]:
    """Indices of the head nouns of the sentence, in order.

    No part-of-speech tagger is installed in the environment, so the rule is a small chunker: a noun
    phrase starts at the beginning of the sentence or after a determiner or preposition, runs over
    content words, and stops at a function word, a verb ending in -ing, a verb ending in -ed after
    its noun, punctuation, or a listed verb. Its last word is the head noun."""
    heads, run = [], []
    for i, raw in enumerate(words):
        w = clean(raw)
        stop = (not w or not is_content(w) or w in DETERMINERS or w in PREPOSITIONS or w in VERBS or w in STATES
                or (w.endswith("ing") and len(w) > 4) or (run and w.endswith("ed") and len(w) > 3))
        if stop:
            if run:
                heads.append(run[-1])
            run = []
            continue
        run.append(i)
        if raw.rstrip()[-1:] in ",.;:!?":
            heads.append(run[-1])
            run = []
    if run:
        heads.append(run[-1])
    return heads


def coco_class(word: str, classes: set) -> str | None:
    """The COCO class a noun names, the way scripts/pilot_moments.py matches caption words, plus people."""
    w = clean(word)
    if w in PEOPLE:
        return "person"
    for cand in (w, w[:-2] if w.endswith("es") else None, w[:-1] if w.endswith("s") else None):
        if not cand:
            continue
        cls = SYNONYMS.get(cand, cand)
        if cls in classes:
            return cls
    return None


# The demo's stricter reading of the same two detectors (Dec 8). The registered rule (judge_group, OWL-ViT at OWL_TH)
# says "found" too easily on a live picture: at that bar a second cat reads as a dog. On this page a thing is FOUND only
# when the detector that speaks for it is sure (Faster R-CNN >= STRICT_DET for COCO nouns, OWL-ViT >= STRICT_OWL for the
# rest) and its box is not the box of another named thing that scored higher. A thing the registered rule would pass but
# this one does not is UNSURE. Everything else is MISSING. "registered" keeps the registered verdict, for the record.
STRICT_DET, STRICT_OWL, SAME_BOX = 0.70, 0.30, 0.6


def _iou(a, b) -> float:
    x1, y1, x2, y2 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def strict_states(out: list[dict]) -> list[dict]:
    def speaks(v):                                   # the score, box and bar of the detector that speaks for this noun
        if v.get("coco") and v.get("frcnn") is not None:
            return float(v["frcnn"]), v.get("frcnnBox"), STRICT_DET
        return float(v["owl"]), v.get("owlBox"), STRICT_OWL
    try:
        for v in out:
            v["registered"] = bool(v["found"])
            sc, _, bar = speaks(v)
            v["state"] = "found" if sc >= bar else ("unsure" if v["registered"] else "missing")
        sure = [v for v in out if v["state"] == "found"]
        for v in sure:
            sc, box, _ = speaks(v)
            for o in sure:
                osc, obox, _ = speaks(o)
                if o is not v and box and obox and osc > sc and _iou(box, obox) > SAME_BOX:
                    v["state"], v["why"] = "unsure", f"its box is the {o['query']}'s box"
                    break
        for v in out:
            v["found"] = v["state"] == "found"
    except Exception as e:                           # never lose a verdict to this: fall back to the registered rule
        print(f"  strict verdicts left out: {e!r}", flush=True)
        for v in out:
            v["found"] = bool(v.get("registered", v["found"]))
            v["state"] = "found" if v["found"] else "missing"
    return out


class Judge:
    """The group's found/missing rule on one finished picture, for any list of nouns."""

    def __init__(self, device: str):
        from torchvision.models.detection import FasterRCNN_ResNet50_FPN_V2_Weights, fasterrcnn_resnet50_fpn_v2
        from transformers import OwlViTForObjectDetection, OwlViTProcessor
        w = FasterRCNN_ResNet50_FPN_V2_Weights.DEFAULT
        self.frcnn = fasterrcnn_resnet50_fpn_v2(weights=w).to(device).eval()
        self.tf = w.transforms()
        self.cats = w.meta["categories"]
        self.classes = {c for c in self.cats if c not in ("N/A", "__background__")}
        self.owl_proc = OwlViTProcessor.from_pretrained(OWL_ID)
        self.owl = OwlViTForObjectDetection.from_pretrained(OWL_ID).to(device).eval()
        self.device = device

    @torch.no_grad()
    def __call__(self, image, nouns: list[str]) -> list[dict]:
        if not nouns:
            return []
        queries = [f"a photo of a {clean(n)}" for n in nouns]           # exp4's query wording
        inp = self.owl_proc(text=[queries], images=[image], return_tensors="pt").to(self.device)
        owl_out = self.owl(**inp)
        owl = torch.sigmoid(owl_out.logits).max(1).values[0].float().cpu().numpy()
        det = self.frcnn([self.tf(image).to(self.device)])[0]
        best = {}
        for lab, sc in zip(det["labels"].tolist(), det["scores"].tolist()):
            c = self.cats[lab]
            best[c] = max(best.get(c, 0.0), float(sc))
        owl_boxes, det_boxes = self._boxes(owl_out, det, image, len(nouns))
        out = []
        for k, (n, o) in enumerate(zip(nouns, owl)):
            cls = coco_class(n, self.classes)
            f = best.get(cls, 0.0) if cls else None
            found = judge_group(f, float(o)) == "present" if cls else float(o) >= OWL_TH
            out.append({"query": clean(n), "coco": cls, "owl": round(float(o), 4),
                        "frcnn": None if f is None else round(f, 4), "found": bool(found),
                        "owlBox": owl_boxes[k], "frcnnBox": det_boxes.get(cls) if cls else None})
        return strict_states(out)

    def _boxes(self, owl_out, det, image, n: int):
        """Where each detector's best score came from, for the page's Eye view: per noun, OWL-ViT's
        highest-scoring box, and per COCO class, Faster R-CNN's highest-scoring box. Each is
        [x1, y1, x2, y2] as fractions of the picture, y down from the top. The verdicts never use
        these, and any failure here leaves them out (None) and does not touch the verdicts."""
        owl_boxes, det_boxes = [None] * n, {}
        try:
            idx = owl_out.logits[0].argmax(0)                               # per query, the best patch
            cxcywh = owl_out.pred_boxes[0][idx].float().cpu().numpy()       # fractions of the picture
            for k in range(min(n, len(cxcywh))):
                cx, cy, w, h = (float(v) for v in cxcywh[k])
                box = [cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2]
                owl_boxes[k] = [round(min(1.0, max(0.0, v)), 4) for v in box]
        except Exception as e:
            print(f"  judge boxes (OWL-ViT) left out: {e!r}", flush=True)
        try:
            W, H = image.size
            top = {}
            for lab, sc, b in zip(det["labels"].tolist(), det["scores"].tolist(), det["boxes"].tolist()):
                c = self.cats[lab]
                if sc > top.get(c, -1.0):
                    top[c] = sc
                    box = [b[0] / W, b[1] / H, b[2] / W, b[3] / H]
                    det_boxes[c] = [round(min(1.0, max(0.0, v)), 4) for v in box]
        except Exception as e:
            print(f"  judge boxes (Faster R-CNN) left out: {e!r}", flush=True)
        return owl_boxes, det_boxes


# ------------------------------------------------------------------ painting

# Inks: a choice of medium for the demo. Each is a fixed phrase added after the sentence when it is painted, so it is
# prompt styling and nothing else: the words the page melts, the attention maps, the watched nouns and the judge all
# stay those of the sentence as typed. "plain" (no phrase) is the Milestone 3 setting; the numbers in the report are for it.
INKS = {
    "sumi": ", sumi-e ink wash painting, black ink on rice paper, bold brushstrokes",
    "sepia": ", sepia ink drawing, pen and wash on aged paper",
    "indigo": ", indigo woodblock print, ukiyo-e, flat colours, fine lines",
    "watercolour": ", loose wet watercolour painting, soft washes on paper",
}


def blocked_picture():
    """Shown instead of a black frame when every attempt was blacked out by the safety checker."""
    from PIL import ImageDraw
    img = Image.new("RGB", (512, 512), (236, 230, 216))
    d = ImageDraw.Draw(img)
    for i, line in enumerate(["The safety filter hid this picture.", "Try another sentence."]):
        w = d.textlength(line)
        d.text(((512 - w) / 2, 236 + 22 * i), line, fill=(90, 80, 70))
    return img


def jpeg_url(img, size: int = 512, quality: int = 80) -> str:
    buf = io.BytesIO()
    img.convert("RGB").resize((size, size)).save(buf, format="JPEG", quality=quality)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


class Studio:
    def __init__(self, device: str = "cuda", guard: bool = True):
        from diffusers import StableDiffusionPipeline
        dtype = torch.float16 if device == "cuda" else torch.float32
        pipe = StableDiffusionPipeline.from_pretrained(SD_ID, dtype=dtype).to(device)
        pipe.set_progress_bar_config(disable=True)
        self.guard = guard           # the default for a request that does not say "plain"
        self.painter = GuardedPainter(pipe, device, steps=STEPS, guidance=GUIDANCE, guard=True)
        self.tok = pipe.tokenizer
        self.judge = Judge(device)
        self.device = device
        self.lock = threading.Lock()
        self.last = None             # the last painting, kept for futures.py
        self.suffix = ""             # the ink's phrase for the painting in hand (INKS), set under the lock

    def _sync(self):
        if self.device == "cuda":
            torch.cuda.synchronize()

    @torch.no_grad()
    def decode(self, latent):
        """One latent to a PIL picture: Painter.decode without the safety checker (see paint_stream)."""
        return self.painter.decode(latent.to(self.device, self.painter.pipe.unet.dtype))

    def paint_stream(self, prompt: str, seed: int, alive=lambda: True, plain: bool | None = None, ink: str | None = None):
        """Yields the painting as events, so the page can start before every frame is decoded:

          {"type": "meta", ...}             right after the 30 steps and the judge (about 4 s)
          {"type": "frame", "step": k, "img": ...} for k = 0 (the starting noise) and 1..30
                                            (DDIM's predicted final picture after step k, 512 px JPEG)
          {"type": "done", "timings": ...}  seconds

        meta holds
          steps, seed, prompt
          words      [{text, noun, content, commit}] for the prompt's whitespace-separated words
          attn       per word, 30 maps of 256 floats (16 x 16, row 0 at the bottom of the picture),
                     each stretched to 0..1 (how much attention a word gets is in total); null for function words
          total      per word, 30 shares of the attention given to content words (0..1)
          commitStep the last commit step among the watched nouns that commit (1..30), or null
          watched    [{index, word, query, coco, owl, frcnn, found, owlBox, frcnnBox}]; a box is
                     [x1, y1, x2, y2] as fractions of the picture (y down), or null (Judge._boxes)
          missing    index of the first watched noun the judge marks missing, or -1
          flagged    every attempt was blacked out by the safety checker; the frames then show blocked_picture()
          plain      painted in the Milestone 3 setting (no negative prompt, no Attend-and-Excite, no repaint
                     for a missed noun); the repaint on a blacked-out picture runs in both modes
          seed, seedUsed  the seed of the picture shown; askedSeed the one the page sent
          attempts   [{seed, flagged, found, of, excite (Attend-and-Excite ran), exciteIters}], in order
          guards     null when plain, else {negativePrompt, maxAttempts, attendAndExcite}

        Frames are decoded one at a time: about 0.14 s each on our RTX 5070 laptop GPU, and a batch of 8 at
        512 px overflows the 8 GB card and runs ten times slower."""
        t0 = time.perf_counter()
        text, words, word_slots, content, heads = self.prepare(prompt)

        with self.lock:
            if not alive():             # the page gave up while this request waited for the GPU
                return
            self._sync()
            t1 = time.perf_counter()
            # The safety checker runs on the finished picture only: on the blurry early guesses it
            # fires on noise. With the guards on, a flagged picture is painted again on a new seed; when
            # every attempt is flagged (or with --plain), every frame is sent as blocked_picture().
            plain = (not self.guard) if plain is None else bool(plain)
            # the ink's phrase, when the sentence and the phrase together still fit the text encoder
            suffix = INKS.get(str(ink or ""), "")
            if suffix and len(self.tok(text + suffix, add_special_tokens=False)["input_ids"]) > MAX_TOKENS:
                suffix = ""
            self.suffix = suffix
            try:
                tl, verdicts, tries = self.paint_best(text, seed, words, word_slots, heads, plain=plain)
            finally:
                self.suffix = ""
            self.last = {"tl": tl, "text": text, "words": words, "heads": heads, "plain": plain,
                         "paintText": text + suffix}   # for /futures
            self._sync()
            t3 = time.perf_counter()
            meta = self._meta(text, tl.seed, words, word_slots, content, heads, verdicts, tl, seed, tries, plain)
            meta["ink"] = str(ink) if suffix else None      # the ink used, or None for the plain sentence
            yield meta
            t4 = time.perf_counter()
            for k, lat in [(0, tl.latents[0])] + [(i + 1, tl.x0[i]) for i in sorted(tl.x0)]:
                pic = blocked_picture() if tl.flagged else self.decode(lat)
                yield {"type": "frame", "step": k, "img": jpeg_url(pic, quality=93 if k == STEPS else 80)}   # the finished picture nearly lossless
            t5 = time.perf_counter()
        yield {"type": "done", "timings": {"paint": round(t3 - t1, 2), "attempts": len(tries),
                                           "frames": round(t5 - t4, 2), "total": round(t5 - t0, 2)}}

    def prepare(self, prompt: str):
        """The sentence split into words, each word's token slots, which words are content words, and
        the watched nouns. Raises ValueError for a sentence the page cannot show."""
        text = " ".join(prompt.split())
        words = text.split(" ")
        try:
            spans = whitespace_word_slots(self.tok, text)
        except AssertionError as e:
            raise ValueError(f"could not map tokens back to words: {e}")
        if spans and spans[-1] and spans[-1][-1] > MAX_TOKENS:
            raise ValueError(f"the sentence is longer than {MAX_TOKENS} tokens")
        ids = self.tok(text, add_special_tokens=True)["input_ids"]
        word_slots = []
        for sp in spans:      # measure a word on its tokens with a letter or digit, so "ocean." is "ocean"
            keep = [s for s in sp if any(ch.isalnum() for ch in self.tok.convert_ids_to_tokens(ids[s]))]
            word_slots.append(keep or sp)
        content = [bool(word_slots[i]) and is_content(clean(w)) for i, w in enumerate(words)]
        heads = watched_nouns(words)
        return text, words, word_slots, content, heads

    def excite_groups(self, words, word_slots, heads, plain=False):
        """Token slots of the named things Attend-and-Excite should keep alive: every watched noun,
        when the prompt names two or more (one thing is rarely dropped, and exciting costs time)."""
        things = self.things(words, word_slots, heads)
        if plain or len(things) < 2:
            return None
        return [word_slots[i] for i in things[:EXCITE_MAX]]

    @staticmethod
    def things(words, word_slots, heads):
        """The watched nouns that name a thing rather than the setting (SCENES)."""
        return [i for i in heads if word_slots[i] and not is_scene(words[i], i)]

    def paint_best(self, text, seed, words, word_slots, heads, plain=None, black_retry=True):
        """Paint, judge, and paint again on a new seed while the picture is blacked out (both modes, unless
        black_retry is False) or, with the guards on, misses a watched noun; within MAX_ATTEMPTS and
        RETRY_BUDGET seconds. Keeps the best: not blacked out first, then the most watched nouns found,
        then the highest mean OWL-ViT score. Returns (timeline, verdicts, tries).

        plain: no negative prompt and no Attend-and-Excite, so every attempt is painted exactly as in
        Milestone 3; None takes the server's default."""
        plain = (not self.guard) if plain is None else plain
        self.painter.guard = not plain
        need = set(self.things(words, word_slots, heads))
        groups = self.excite_groups(words, word_slots, heads, plain)
        nouns = [words[i] for i in heads]
        best, tries, start = None, [], time.perf_counter()
        last = 0.0
        for a in range(MAX_ATTEMPTS if (black_retry or not plain) else 1):
            s = (seed + 7919 * a) % 2 ** 31
            tl = self.painter.paint(text + self.suffix, s, record=True, previews=False, safe=True, keep_x0=range(STEPS),
                                    excite=groups)
            verdicts = self.judge(tl.final, nouns) if not tl.flagged else []
            found = sum(v["found"] for v in verdicts)
            needed = [v["found"] for i, v in zip(heads, verdicts) if i in need]
            complete = all(needed)
            owl = float(np.mean([v["owl"] for v in verdicts])) if verdicts else 0.0
            rank = (not tl.flagged, sum(needed), found, owl)      # named things first, then the setting
            iters = self.painter.last_excite.get("iters", 0) if groups else 0
            tries.append({"seed": s, "flagged": bool(tl.flagged), "found": found, "of": len(nouns),
                          "excite": iters > 0, "exciteIters": iters})
            if best is None or rank > best[0]:
                best = (rank, tl, verdicts)
            if not tl.flagged and (plain or complete):
                break
            self._sync()
            now = time.perf_counter() - start
            took, last = now - last, now
            # One repaint is always allowed: a guarded first painting takes 6 to 7 s, so the budget alone made the
            # second attempt a coin flip. The budget decides the third.
            if a >= 1 and now + took > RETRY_BUDGET:      # the next attempt would end past the budget
                break
        return best[1], best[2], tries

    def _meta(self, text, seed, words, word_slots, content, heads, verdicts, tl, asked=None, tries=(),
              plain=False) -> dict:
        maps = tl.maps                                     # (30, 77, 64, 64) float16
        n = maps.shape[0]
        mass = np.zeros((len(words), n), np.float32)
        pooled = {}
        for i, sl in enumerate(word_slots):
            if not content[i]:
                continue
            m = torch.from_numpy(maps[:, sl].astype(np.float32)).mean(1)           # (30, 64, 64)
            mass[i] = m.mean((1, 2)).numpy()
            p = F.avg_pool2d(m[:, None], POOL)[:, 0].numpy()                        # (30, 16, 16), row 0 at the top
            pooled[i] = p[:, ::-1, :]                                                # row 0 at the bottom
        share = mass / np.maximum(mass.sum(0, keepdims=True), 1e-12)
        attn = [None] * len(words)
        for i, p in pooled.items():       # each map stretched to 0..1: where the word looks; how much is in total
            flat = p.reshape(n, -1)
            lo, hi = flat.min(1, keepdims=True), flat.max(1, keepdims=True)
            attn[i] = np.round((flat - lo) / np.maximum(hi - lo, 1e-12), 3).tolist()

        commits = [None] * len(words)
        for i, sl in enumerate(word_slots):
            if content[i]:
                # an edit from a late step (edit.py) repaints too few steps for the commit rule to be read
                c = commit_step(maps, sl[-1]) if n >= COMMIT_MIN else None
                commits[i] = None if c is None else int(c) + 1     # step index 0 is the state after step 1
        cs = [commits[i] for i in heads if commits[i] is not None]
        # "scene": the word is the setting (SCENES, or a place name), not a thing: the page lists it apart and the
        # missing word is always a thing
        watched = [{"index": i, "word": words[i], "scene": is_scene(words[i], i), **v} for i, v in zip(heads, verdicts)]
        things = [w for w in watched if not w["scene"]]
        missing = next((w["index"] for w in things if w.get("state", "missing" if not w["found"] else "found") == "missing"), -1)
        # a thing the judge is only unsure of is never called missing: the page shows it as "unsure" and moves on
        return {
            "type": "meta", "prompt": text, "seed": seed, "steps": n,
            "words": [{"text": w, "noun": i in heads, "content": content[i], "commit": commits[i]}
                      for i, w in enumerate(words)],
            "attn": attn, "total": [[round(float(x), 4) for x in row] for row in share],
            "commitStep": max(cs) if cs else None,
            "commitRule": "last commit step (r >= 0.8 with the final layout) among the watched nouns",
            "watched": watched, "missing": missing, "missingWord": words[missing] if missing >= 0 else None,
            "flagged": bool(tl.flagged),
            "askedSeed": seed if asked is None else asked, "seedUsed": seed, "attempts": list(tries),
            "plain": bool(plain),
            "guards": (None if plain else {"negativePrompt": NEGATIVE, "maxAttempts": MAX_ATTEMPTS,
                                           "attendAndExcite": self.excite_groups(words, word_slots, heads) is not None}),
            "judgeRule": (f"found when Faster R-CNN v2 >= {STRICT_DET} (COCO nouns) or OWL-ViT >= {STRICT_OWL}, and the box is not "
                          f"another named thing's; unsure when only the registered rule passes "
                          f"(Faster R-CNN >= {DET_TH} or OWL-ViT >= {OWL_TH})"),
        }

    def paint(self, prompt: str, seed: int, plain: bool | None = None) -> dict:
        """The whole stream as one JSON object: meta, plus frames (30 data URLs for steps 1..30),
        frame0 (the starting noise) and timings."""
        out, frames = {}, {}
        for ev in self.paint_stream(prompt, seed, plain=plain):
            if ev["type"] == "meta":
                out.update(ev)
            elif ev["type"] == "frame":
                frames[ev["step"]] = ev["img"]
            else:
                out["timings"] = ev["timings"]
        out.pop("type", None)
        out["frame0"] = frames.pop(0)
        out["frames"] = [frames[k] for k in sorted(frames)]
        return out


# ------------------------------------------------------------------ http

OOM = "the GPU is out of memory; close other GPU programs and pour again"
SHELL = ('<!doctype html><html><head><meta charset="utf-8">'
         '<meta name="viewport" content="width=device-width,initial-scale=1"></head><body>{}</body></html>')


def make_handler(studio: Studio):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            pass

        def _send(self, code: int, body: bytes, ctype: str):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, code: int, obj: dict):
            self._send(code, json.dumps(obj).encode(), "application/json")

        def do_GET(self):
            from urllib.parse import unquote
            path = unquote(self.path.split("?")[0])
            if path in ("/", "/index.html", "/glass", "/glass.html"):
                self._page(WEB / "index.html")
            elif path in ("/lore", "/lore.html"):
                self._page(WEB / "lore.html")
            elif path in ("/phone", "/phone/", "/phone/index.html"):
                self._page(WEB / "phone" / "index.html")
            elif path == "/favicon.ico":
                self._file("/phone/brand/favicon.ico")
            elif path == "/health":
                self._json(200, {"ok": True, "model": SD_ID, "steps": STEPS, "guidance": GUIDANCE})
            else:
                self._file(path)

        def _page(self, page: Path):
            """A page as deployed, read on every request, with the public layer (web/phone/gpu.js, which the
            desktop page carries inline: credits, waking a sleeping GPU, recorded stand-ins while it wakes)
            switched off."""
            if not page.is_file():
                self.send_error(404)
                return
            self._send(200, page.read_bytes().replace(PUBLIC_ON, PUBLIC_OFF), "text/html; charset=utf-8")

        def _file(self, path: str):
            """Any other file under ourglass/web/ (recorded/, og-rec/, recollect/recorded/, intro/, phone/), and
            nothing outside it."""
            root = WEB.resolve()
            f = (root / path.lstrip("/")).resolve()
            if root not in f.parents or not f.is_file() or f.suffix not in TYPES:
                self.send_error(404)
                return
            self._send(200, f.read_bytes(), TYPES[f.suffix])

        def do_POST(self):
            if self.path.split("?")[0] == "/futures":      # possible futures of the last painting (futures.py)
                import futures
                futures.handle(self, studio)
                return
            if self.path.split("?")[0] == "/wordless":     # the same noise with an empty sentence (futures.py)
                import futures
                futures.handle_wordless(self, studio)
                return
            if self.path.split("?")[0] == "/fate":         # the judge's rule on the guesses along the way (fate.py)
                import fate
                fate.handle(self, studio)
                return
            if self.path.split("?")[0] == "/recollect":    # a Project 1 object painted with its LoRA, shown to the Eye (recollect.py)
                import recollect
                recollect.handle(self, studio)
                return
            if self.path.split("?")[0] == "/score":        # CLIPScore and LPIPS of pictures the page holds (score.py)
                import score
                score.handle(self, studio)
                return
            if self.path.split("?")[0] == "/edit":         # the last painting carried on with a new sentence (edit.py)
                import edit
                edit.handle(self, studio)
                return
            if self.path.split("?")[0] != "/paint":
                self.send_error(404)
                return
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if size <= 0 or size > 4096:
                    raise ValueError("send a small JSON body: {\"prompt\": \"...\", \"seed\": 0}")
                body = json.loads(self.rfile.read(size))
                prompt = str(body.get("prompt", "")).strip()[:MAX_CHARS]
                seed = int(body.get("seed", 0)) % 2 ** 31
                stream = bool(body.get("stream", False))
                plain = body.get("plain", None)
                plain = None if plain is None else bool(plain)
                ink = str(body.get("ink", "") or "")[:20]
                if not prompt:
                    raise ValueError("type a sentence first")
            except (ValueError, TypeError, json.JSONDecodeError) as e:
                self._json(400, {"error": str(e)})
                return
            if stream:
                self._stream(prompt, seed, plain, ink)
                return
            try:
                out = studio.paint(prompt, seed, plain)
                print(f"painted in {out['timings']['total']:.2f} s, missing: {out['missingWord']}: {prompt!r}", flush=True)
                self._json(200, out)
            except ValueError as e:
                self._json(400, {"error": str(e)})
            except torch.cuda.OutOfMemoryError:
                torch.cuda.empty_cache()
                print("out of GPU memory; the page falls back to the stand-in", flush=True)
                self._json(503, {"error": OOM})
            except (BrokenPipeError, ConnectionResetError):
                pass
            except Exception as e:  # report to the page, which falls back to the stand-in
                print(f"paint failed: {e!r}", flush=True)
                self._json(500, {"error": str(e)})

        def _alive(self) -> bool:
            """False once the page has closed the connection (a pour again, or a page reload)."""
            try:
                ready, _, _ = select.select([self.connection], [], [], 0)
                return not ready or self.connection.recv(1, socket.MSG_PEEK) != b""
            except OSError:
                return False

        def _stream(self, prompt: str, seed: int, plain=None, ink=None):
            """Newline-delimited JSON, one event per line. An error before the first event is an HTTP
            error; after it, an {"type": "error"} line."""
            gen = studio.paint_stream(prompt, seed, alive=self._alive, plain=plain, ink=ink)
            started = False
            try:
                for ev in gen:
                    if not started:
                        self.send_response(200)
                        self.send_header("Content-Type", "application/x-ndjson")
                        self.send_header("Cache-Control", "no-store")
                        self.end_headers()
                        started = True
                    self.wfile.write((json.dumps(ev) + "\n").encode())
                    self.wfile.flush()
                    if ev["type"] == "meta":
                        print(f"painted, missing: {ev['missingWord']}: {prompt!r}", flush=True)
                    elif ev["type"] == "done":
                        print(f"  all frames sent, {ev['timings']}", flush=True)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                print("  the page left before the last frame", flush=True)
            except Exception as e:  # report to the page, which falls back to the stand-in
                oom = isinstance(e, torch.cuda.OutOfMemoryError)
                if oom:
                    torch.cuda.empty_cache()
                print(f"paint failed: {e!r}", flush=True)
                code, msg = (400, str(e)) if isinstance(e, ValueError) else (503, OOM) if oom else (500, str(e))
                try:
                    if started:
                        self.wfile.write((json.dumps({"type": "error", "error": msg}) + "\n").encode())
                    else:
                        self._json(code, {"error": msg})
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                    pass
            finally:
                gen.close()            # releases the GPU lock if the page went away mid-stream
    return Handler


def main():
    ap = argparse.ArgumentParser(description="Local model server for the hourglass demo")
    ap.add_argument("--port", type=int, default=7860)
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--no-warmup", action="store_true")
    ap.add_argument("--plain", action="store_true", help="default to plain for requests that do not say")
    args = ap.parse_args()
    if args.device == "cuda" and not torch.cuda.is_available():
        sys.exit("No CUDA GPU is visible to PyTorch. Check that the w2w environment is active.")
    t = time.perf_counter()
    print("loading Stable Diffusion 1.5, OWL-ViT and Faster R-CNN v2 ...", flush=True)
    studio = Studio(args.device, guard=not args.plain)
    print("requests without \"plain\" default to " + ("plain (Milestone 3 setting)" if args.plain else "the guards"), flush=True)
    if not args.no_warmup:
        studio.paint("a photo of a cat", 0)               # the first painting pays for CUDA start-up
        studio.last = None                                # and is nobody's painting: /futures, /fate and /edit wait for a pour
    print(f"ready in {time.perf_counter() - t:.0f} s", flush=True)
    import recollect                                      # Project 1's models for /recollect, loaded while the page opens
    threading.Thread(target=recollect.warm, args=(args.device, studio.lock), daemon=True).start()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(studio))
    print(f"The Ink is live at http://127.0.0.1:{args.port}/  (Ctrl+C to stop)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
