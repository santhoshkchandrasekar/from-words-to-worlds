# OurGlass

OurGlass is the live demo of [Time Travel Inside a Diffusion Model](../README.md). You type a sentence, Stable Diffusion 1.5 paints it in 30 steps while you watch, and our judge marks any object the sentence names that went missing. Then you can go back: scroll through the steps, comment from any step to carry the painting on with a new sentence, or type `#fastforward` to draw six futures from one step and see which of them bring the object back. It is open to anyone at **[ourglass.fly.dev](https://ourglass.fly.dev)**, and the [demo video](https://youtu.be/f9m4DTzvwEU) (4:45) shows it end to end.

<p align="center"><img src="../assets/ourglass-forming.jpg" height="320" alt="OurGlass on a computer, painting a bird and a clock in a garden at step 21 of 30: the narrator on the left says Now the details: texture, light, edges, and the timeline below shows 7% noise left."> <img src="../assets/ourglass-phone.jpg" height="320" alt="The phone edition after the same pour: The bird is missing. Rewind and try a rescue."></p>

This folder holds the model server, the pages exactly as deployed, and everything we used to put them online.

## What the page asks the server for

Every pour uses the setting we measured in Milestone 3 (DDIM, 30 steps, guidance 7.5, the safety checker on), and every number the page shows comes from the same code as the report.

| On the page | Route | Code |
|---|---|---|
| Pour a sentence, watch every step, see which named objects the judge finds | `POST /paint` | [`server.py`](server/server.py) |
| Comment from any step: the same painting carried on with a new sentence | `POST /edit` | [`edit.py`](server/edit.py) |
| `#fastforward`: six futures from one step, with the noise each one adds | `POST /futures` | [`futures.py`](server/futures.py), [`server_noise.py`](server/server_noise.py) |
| The judge's verdict on the guesses along the way | `POST /fate` | [`fate.py`](server/fate.py) |
| The same starting noise with no sentence at all | `POST /wordless` | [`futures.py`](server/futures.py) |
| Ours: one of our four objects painted with its LoRA, then read by the Eye | `POST /recollect` | [`recollect.py`](server/recollect.py), [`recollect_eye.py`](server/recollect_eye.py) |
| CLIPScore and LPIPS in Evaluation and Paths | `POST /score` | [`score.py`](server/score.py) |
| Steady the pour: the guards, off unless you switch them on | a flag on `/paint` | [`guard.py`](server/guard.py) |

The judge is the rule from Milestone 2 (Faster R-CNN at 0.5 or OWL-ViT at 0.1) and the sampler is the team's `Painter` from [`milestone-2/exp1`](../milestone-2/exp1), imported unchanged. The Eye is the classifier and detector from our first course project; on a generated picture its box is an observation, with no registered number behind it.

Steady adds a fixed negative prompt, Attend-and-Excite when a sentence names two or more things, and up to two repaints on a new seed when the picture is blacked out or a named object is missed. On 40 prompts of the kind an audience types, under three seeds, it raised the pass rate from 70% to 85% (+15.0 points, 95% interval [4.2, 26.7]) and the median painting time from 3.7 s to 6.4 s. The guards were built on those same prompts, so the gain is in-sample. The bench, its records and the summary are in [`server/robustness`](server/robustness).

## How it runs online

```
browser
   │
ourglass.fly.dev          nginx on Fly.io: the pages, the recorded runs, per-visitor rate limits;
   │                      adds the gate's secret to every model call
   │  /paint /edit /futures /fate /wordless /recollect /score /warm
   │
Modal, one L4 GPU         gate.py: checks the secret, meters credits, screens prompts
   │
server.py                 the same model server as on a laptop, on 127.0.0.1:7860 inside the container
```

The page opens on a recorded run of the real server, so it works while the GPU is asleep. The first sign of a visitor wakes the GPU, which took 36 to 38 s in our checks; after that a painting took about 6 s and six futures about 11 s. The GPU goes back to sleep two minutes after the last call, and never more than one runs at a time. Each visitor gets 8 credits an hour (a pour or a comment costs 1, six futures 3) and everyone together 300 a day; past either cap the page plays recorded runs and says when the credits come back. Prompts are capped at 120 characters and screened before they reach the GPU, and the model's own safety checker blacks out anything that gets through.

In the browser, one script handles the GPU: [`web/phone/gpu.js`](web/phone/gpu.js) with its styles in [`gpu.css`](web/phone/gpu.css), which the public pages run before their own (the desktop page carries the same code inline). It plays the recorded runs while the GPU sleeps, wakes it, shows its state and the visitor's credits, and on a recorded run says why an action that needs the GPU cannot carry that run on. `server.py` switches it off when it serves the pages on your own GPU.

Phones and in-app browsers get their own edition ([`web/phone`](web/phone)), built for touch, which plays the same recorded runs and pours live in the same way. Build-lore ([`web/lore.html`](web/lore.html)) is a short film and storyboard of how the project was made.

## Run it on your own GPU

You need an NVIDIA GPU with 8 GB or more (we used an RTX 5070 laptop GPU) and Python 3.11. [`requirements-modal.txt`](deploy/modal/requirements-modal.txt) pins exactly what the server imports, at the versions of our laptop environment (PyTorch 2.11 with CUDA 12.8, diffusers 0.42.1, transformers 5.22.1, peft for the LoRAs). From the repository root:

```
pip install -r ourglass/deploy/modal/requirements-modal.txt
HF_HUB_OFFLINE=0 python ourglass/server/server.py
```

then open <http://127.0.0.1:7860/>. The first start downloads Stable Diffusion 1.5, CLIP ViT-L/14 and OWL-ViT from Hugging Face (about 7.5 GB) and the Faster R-CNN and AlexNet weights from PyTorch; later starts can drop `HF_HUB_OFFLINE=0` and run offline. On Windows, set the variable first with `set HF_HUB_OFFLINE=0`. The server listens on 127.0.0.1 only, and it serves the pages from [`web/`](web) with the public layer switched off, so there are no credits, no waking and no recorded stand-ins on your own GPU.

Ours needs two things this repository does not hold: the four LoRA files from Milestone 3 (E5) and the Eye from our first project. Point `RECOLLECT_LORA_DIR` at a folder with `OBJ046`, `OBJ037`, `OBJ012` and `OBJ041`, each holding `pytorch_lora_weights.safetensors`, and `EYE_PROJECT_DIR` at the Eye's folder; the Eye's detector runs in a Python that has `ultralytics`, named by `EYE_PYTHON`. Without them every other part of the page works, and Ours plays its recorded runs.

## Put it online

What we ran, in this order. Both services sleep when nobody visits, and a monthly usage cap on Modal bounds the GPU bill.

### 1. The GPU on Modal

Make a volume for the weights and a secret for the gate, upload our own files, fetch the public models once at the revisions pinned in [`ourglass_modal.py`](deploy/modal/ourglass_modal.py), then deploy. From the repository root:

```
modal volume create ourglass-weights
modal volume put ourglass-weights <folder with the four LoRA folders> /lora
modal volume put ourglass-weights <the Eye's folder> /eye
modal secret create ourglass-gate OURGLASS_GATE_KEY=<a long random string>
modal run ourglass/deploy/modal/ourglass_modal.py::fill_weights
modal deploy ourglass/deploy/modal/ourglass_modal.py
```

### 2. The pages on Fly.io

The image serves a `site/` folder beside the [`Dockerfile`](deploy/fly/Dockerfile), so copy the pages there first:

```
cp -r ourglass/web ourglass/deploy/fly/site
cd ourglass/deploy/fly
fly apps create ourglass
fly secrets set MODAL_HOST=<the host of the Modal web endpoint> OURGLASS_GATE_KEY=<the same string>
fly deploy --ha=false
```

Neither secret is in this repository: nginx fills both in from the machine's environment when it starts ([`default.conf.template`](deploy/fly/default.conf.template), [`og_proxy.inc.template`](deploy/fly/og_proxy.inc.template)).

## What is in this folder

| Path | What it holds |
|---|---|
| [`server/`](server) | the model server: [`server.py`](server/server.py) and one module per route, as in the table above |
| [`server/robustness/`](server/robustness) | the bench for Steady: 40 prompts, the runner, the VQAScore pass, every run record and the [summary](server/robustness/out/summary.md) |
| [`server/recollect/`](server/recollect) | a sweep of Ours over objects, sentences and seeds; its streams became the recorded Ours runs |
| [`server/hero/`](server/hero) | the search for the opening sentence: 120 pours, 37 that lost exactly one object, and their futures and edits |
| [`server/landing_bg/`](server/landing_bg), [`server/hourglass_ink/`](server/hourglass_ink) | the landing backgrounds and hourglass pictures on the page, painted by the same server |
| [`web/`](web) | the pages as deployed: [`index.html`](web/index.html) on a computer, [`phone/`](web/phone) on a phone, [`lore.html`](web/lore.html), the opening film in [`intro/`](web/intro), and the recorded runs in [`recorded/`](web/recorded), [`og-rec/`](web/og-rec) and [`recollect/recorded/`](web/recollect/recorded) |
| [`deploy/fly/`](deploy/fly) | the page server: nginx config, Dockerfile, Fly config |
| [`deploy/modal/`](deploy/modal) | the GPU app, the gate and its pinned requirements |

The desktop page and Build-lore are each a single file, with their scripts, styles, fonts and most pictures inside, so they can be read without a build step; the phone edition keeps its scripts, styles and fonts as separate files in [`web/phone/`](web/phone).

## Third-party material

The pages embed subsets of the Newsreader, Unbounded, Instrument Sans, JetBrains Mono, Fraunces, Bangers and Caveat fonts, all under the SIL Open Font License 1.1 (the licence text is in [`web/phone/fonts/Newsreader-OFL.txt`](web/phone/fonts/Newsreader-OFL.txt)). Stable Diffusion 1.5 is used under the CreativeML OpenRAIL-M licence, and every other model under its own licence, as listed in the [main README](../README.md#data-models-and-licences).
