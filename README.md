# Time Travel Inside a Diffusion Model

**When a named object is lost, and rewinding to save it**

Tanmayi Shurpali, Santhoshkumar Chandrasekar, Praniti Sunil Kale, Mukul Sridar Haladhi<br>
IE 7615 Deep Learning for AI, Group 7 · Northeastern University, Boston · Fall 2026

[Final report](milestone-4/IE7615_P2_Final_Group7_report.pdf) · [Slides](milestone-4/IE7615_P2_Final_Group7_slides.pdf) · [Live demo](https://ourglass.fly.dev) · [Demo video](https://youtu.be/f9m4DTzvwEU) · [Gallery](milestone-4/gallery) · [Pre-registration](milestone-3/m3_preregistration.md)

<p align="center"><img src="assets/rewind-mirror.jpg" width="100%" alt="Three pictures of a car's side mirror. In the first the mirror shows an empty road; in the second and third a dog looks out of the mirror."></p>

<sub>COCO test caption "rear view mirror reflection showing a dog in the back seat", seed id 3. Left: Stable Diffusion 1.5 finishes the painting without the dog. Middle and right: the same painting kept up to step 8 of 30 and finished with fresh noise. Two of its six futures bring the dog back, and both stay close to the original (LPIPS 0.30 and 0.32).</sub>

Ask Stable Diffusion for "a cat and a dog sleeping on a sofa" and it may paint two cats. The picture is clean and plausible, so nothing tells you the dog was dropped. This repository holds our study of that failure: when, during sampling, a named object is lost, and whether going back to an earlier step can bring it back without throwing away the rest of the picture.

We built a sampler that can stop Stable Diffusion 1.5 at any step and draw new continuations from there, and ran it on COCO captions over four milestones. Along the way we compared four ways of feeding text to the model, taught it four objects from our first course project, and built OurGlass, a live demo in which you watch a sentence being painted and then turn back time on it.

## What we found

| Finding | Evidence |
|---|---|
| Objects slip away early and gradually | A missing object returns in 49% [44, 55] of repaints from the starting noise and in 23% [18, 27] of futures that keep the first 12 of 30 steps. The step at which its attention settles is no better a point of no return than a shuffled step (p = 0.45 after Holm under our detectors, 0.64 under VQAScore). |
| Rewinding keeps the picture, repainting does not | After 8 steps, 13.3% [10.2, 17.0] of futures fix the painting and keep the picture, against 0.1% [0.0, 0.3] when repainting from the starting noise. Six futures drawn after 12 steps give 44.6% of failing paintings at least one that is fixed and kept. |
| Whether that is enough depends on the judge | We registered a bar: rewinding must bring the object back at least 60% as often as repainting. It does so 62% as often [54, 70] by the registered detectors, so the test fails, and 68% [61, 75] by VQAScore, which would pass. Where the detectors call an object missing and VQAScore calls it present, three of us labelling blind saw it in only 6 of 46 decided cases, so people side with the detectors. |
| CLIP stays the text encoder | Stable Diffusion's own CLIP encoder scores FID 22.8, KID × 1000 of 4.16 [3.78, 4.66], IS 33.3 and CLIPScore 26.7 on 3,956 images, ahead of CLIP, BERT and T5 fed through a trained connector on every measure. |
| The model can learn our own objects | One rank-8 LoRA per object makes our first project's classifier recognise the object in 95.2% of pictures, against 33.9% for the plain name (+61.4 points over 189 pairs). |
| Guards help a live audience, at a cost | For the demo only, a negative prompt, Attend-and-Excite and up to two repaints raise the pass rate on 40 audience-style prompts from 70% to 85% (+15.0 points [4.2, 26.7], measured on the prompts the guards were built on) and the median picture takes 6.4 s instead of 3.7 s. Every other number on this page is the plain model. |

Brackets are 95% bootstrap intervals over captions. The hypotheses, tests and decision rules were written on November 30, 2026, before any test image was scored, and the [registered file](milestone-3/m3_preregistration.md) has not changed since (its sha256 begins `27df5e70`). Every departure from it is listed in the [dated note](milestone-3/m3_preregistration_note.md) and in the final report.

<p align="center"><img src="assets/futures-curves.png" width="100%" alt="Two line charts against the rewind point. Left: the share of futures with the object present stays near 1 for found objects and falls from 0.49 to 0.23 for missing ones. Right: the share of futures that keep the picture rises from 0 to 0.92 while the share that bring the object back falls, and the share that do both rises to 0.20."></p>

<sub>Left: for each object, the share of its six futures in which it is present, by how many of the 30 steps were kept from the original. Right: for the 184 failing paintings, how often a future keeps the picture, brings the object back, or does both. Bands are 95% intervals over captions; points after step 8 are exploratory.</sub>

## OurGlass, the live demo

<p align="center"><img src="assets/ourglass.jpg" width="100%" alt="OurGlass after six futures drawn from step 8 of a bird and a clock in a garden: the judge finds the bird in 4 of 6, and the Evaluation drawer shows the study's finding that 13.3% of futures from step 8 fix the picture and keep it."></p>

OurGlass is how we presented this work, and it is open to anyone at **[ourglass.fly.dev](https://ourglass.fly.dev)**. Type a sentence and Stable Diffusion 1.5 paints it in 30 steps while you watch, and the judge marks any named object that went missing. Then go back. Scroll through the steps, change the sentence from any step and carry on from there, or type `#fastforward` to draw six futures from one step and see which of them bring the object back. Paths lays out every branch of a sentence as one map, and Evaluation shows what the judge saw and how the whole study came out. A sentence that names one of our four objects can call the Eye, the classifier and detector from our first project, to read the picture. The [demo video](https://youtu.be/f9m4DTzvwEU) (4:45) walks through all of it.

The page opens on a recorded run, so it works before any GPU is awake. The first live pour wakes one, which takes under a minute, and it sleeps again two minutes after the last pour. The guards from the table above sit behind a switch called Steady, which is off unless you turn it on, so a pour shows the model we measured. Phones get their own edition, and Build-lore, a short film and storyboard of how the project was made, opens from the landing page.

[`ourglass/`](ourglass) holds the model server, the pages exactly as deployed and the deployment files, and explains how to run the demo on your own GPU.

## How it works

Every picture comes from Stable Diffusion 1.5 in half precision: DDIM with 30 steps and leading spacing, classifier-free guidance 7.5, 512 × 512 pixels, with the safety checker on. The starting noise for caption *i* under seed id *s* is drawn on the CPU from seed 100000·*s* + *i*, so a painting can be repeated exactly, and one shared generation script refuses to run under any other protocol file. On the laptop that made the Milestone 2 pictures it repaints them exactly, with a largest pixel difference of 0.

To rewind a painting we keep it up to step *k* and finish it with DDIM at η = 1, which adds fresh noise at every remaining step. Each such continuation is a **future**. An object's committor *q(k)*, a term borrowed from statistical physics, is the share of its six futures from step *k* in which it is present. A future **fixes** a painting when every object it lost is present again, and **keeps** the picture when its LPIPS distance to the original is under 0.40.

Whether an object is present is decided by the rule we checked against people in Milestone 2: Faster R-CNN at a score of 0.5 or OWL-ViT at 0.1. VQAScore with CLIP-FlanT5-XL is a second judge used only for evaluation, so no method is graded by a judge it was built on.

The four text inputs are CLIP itself and CLIP, BERT and T5 each passed through a connector: a small transformer whose 77 learned query slots read the encoder's token states and write the 77 × 768 states the UNet expects. Each connector was trained for 8,000 steps on captions to reproduce CLIP's states.

## Reproducing the results

Everything here runs on one consumer GPU. We used an RTX 5070 laptop GPU (8 GB) with Python 3.11, PyTorch 2.11 and diffusers 0.42.1, plus free Colab and Kaggle T4s for part of the generation. COCO 2017 is downloaded by the scripts and is not stored in this repository. Each experiment folder has a README with its exact commands and versions.

| Result | Code | Output |
|---|---|---|
| Generation protocol and caption sets | Milestone 2 [`protocol`](milestone-2/protocol) and [`splits`](milestone-2/splits) | protocol `m2-v1`, fixed caption splits |
| Test images for the four text inputs | [`m3_generate.py`](milestone-3/exp1/scripts/m3_generate.py), run from [`m3_generate_v2.ipynb`](milestone-3/exp1/notebooks/m3_generate_v2.ipynb) | run and image [`logs`](milestone-3/logs) |
| The three connectors, BERT and T5 images, noise schedules | [`milestone-3/exp2`](milestone-3/exp2) | [`exp2/results`](milestone-3/exp2/results) |
| Development grid, guidance curves, final-model rule | [`milestone-3/exp3`](milestone-3/exp3) | [`exp3/results`](milestone-3/exp3/results) |
| FID, KID, IS, CMMD, CLIPScore and recall (Table I) | [`milestone-3/exp4`](milestone-3/exp4) | [`exp4/results`](milestone-3/exp4/results) |
| Futures and the four registered hypotheses | [`m3_futures.py`](milestone-3/exp1/scripts/m3_futures.py) | [`Results/m3_futures/summary.json`](milestone-3/exp1/Results/m3_futures/summary.json) |
| The same readings under VQAScore | [`m3_vqa.py`](milestone-3/exp1/scripts/m3_vqa.py), [`m3_futures_vqa.py`](milestone-3/exp1/scripts/m3_futures_vqa.py), [`m3_h2_vqa.py`](milestone-3/exp1/scripts/m3_h2_vqa.py) | [`Results/m3_vqa`](milestone-3/exp1/Results/m3_vqa), including [`e2_h2_both_judges.json`](milestone-3/exp1/Results/m3_vqa/e2_h2_both_judges.json) |
| How often the two judges agree | [`milestone-4/analysis`](milestone-4/analysis) | printed tables, quoted in the final report |
| Our own objects through LoRA | [`m3_p1_lora.py`](milestone-3/exp1/scripts/m3_p1_lora.py) | [`Results/m3_p1_lora/summary.json`](milestone-3/exp1/Results/m3_p1_lora/summary.json) |
| Stress prompts under the protocol | [`m3_stress.py`](milestone-3/exp1/scripts/m3_stress.py) | [`Results/m3_stress`](milestone-3/exp1/Results/m3_stress) |
| People against the judges | [`milestone-4/human-check`](milestone-4/human-check) | [`audit_result.md`](milestone-4/human-check/labels/audit_result.md), [`audit2_result.md`](milestone-4/human-check/labels/audit2_result.md) |
| The demo's guards | [`ourglass/server/robustness`](ourglass/server/robustness) | [`out/summary.md`](ourglass/server/robustness/out/summary.md) |

Generated images, connector checkpoints, LoRA weights and scoring features are too large for git; each experiment's README says where they are (most on our shared Drive, the rest available from us on request). [`milestone-3/logs/manifest_sha256.csv`](milestone-3/logs/manifest_sha256.csv) lists the sha256 of every scoring file the reported numbers came from.

## Repository layout

- [`milestone-1/`](milestone-1) The proposal, the data and text-to-embedding pipeline, the attention recorder, and pilots of rewinding, LoRA, connectors and evaluation.
- [`milestone-2/`](milestone-2) Measurement: the shared generation protocol, word timing on 2,000 test captions, the early warning tested once on new paintings, sweeps and the scoring code. See its [README](milestone-2/README.md) and [report](milestone-2/report).
- [`milestone-3/`](milestone-3) Evaluation and intervention: four text inputs through one protocol, the futures experiment, stress prompts, LoRA objects, the pre-registration and its dated note. See its [README](milestone-3/README.md) and [report](milestone-3/report).
- [`milestone-4/`](milestone-4) The final report and slides, the gallery of generated pictures, the human check of the judges and the analyses added for the final report. See its [README](milestone-4/README.md).
- [`ourglass/`](ourglass) The live demo: model server, web pages and deployment. See its [README](ourglass/README.md).
- [`assets/`](assets) Pictures used on this page.

## Limitations and ethics

Everything here is one model with one sampler on COCO captions. A fix means our judges now find the object, not that a person would, and our check against people is small (60 paintings and 40 futures, three labellers). Six futures per rewind point make each object's committor coarse, and we tried only four rewind points. The connectors are first-stage only, trained to imitate CLIP, and the demo's guards were measured on the prompts they were built on. One registered comparison, an early-stopping watchdog against checking the finished picture, was not completed, and we report no result for it.

COCO's photos reflect who and what photographers chose to shoot, and Stable Diffusion 1.5 learned from web images with skews of their own; we did not audit the people in our pictures. The safety checker stayed on for every picture, and blacked-out pictures were counted, not quietly replaced. Rewinding makes it easier to keep a picture while changing what is in it, which could help produce misleading edits. OurGlass labels recorded runs as recorded and never shows a stand-in picture when a painting fails. The final report has the full reflection.

## Team

| Member | Led |
|---|---|
| Tanmayi Shurpali | image-quality evaluation: the real-photo reference, the shared scoring code (FID, KID, IS, CMMD, CLIPScore, recall), the guidance and step-count sweeps, the calibration of the object judges on real photos, the encoder-comparison scoring and the sample-size checks |
| Santhoshkumar Chandrasekar | the data and text pipeline, the attention recorder and commit measure, the shared generation script, the pre-registration, the rewinding experiment, the stress prompts under the protocol, VQAScore, OurGlass and the final report |
| Praniti Sunil Kale | the evaluation sets, object labels and stress prompts, the training-free encoder comparison, the development grid, the guidance curves and panel, and the failure gallery |
| Mukul Sridar Haladhi | LoRA fine-tuning, the three text-encoder connectors, the T5 test images and the noise-schedule comparison |

Each of us trained the LoRA for one of our own objects, and all four of us reviewed every result and wrote the reports together.

## Citation

```bibtex
@misc{shurpali2026timetravel,
  title        = {Time Travel Inside a Diffusion Model: When a Named Object
                  Is Lost, and Rewinding to Save It},
  author       = {Shurpali, Tanmayi and Chandrasekar, Santhoshkumar and
                  Kale, Praniti Sunil and Haladhi, Mukul Sridar},
  year         = {2026},
  howpublished = {\url{https://github.com/tanmayi123/from-words-to-worlds}},
  note         = {IE 7615 Deep Learning for AI, Northeastern University}
}
```

## Data, models and licences

The code we wrote is under the [MIT licence](LICENSE). Everything we use from others keeps its own terms. COCO images and captions are not stored here: COCO's annotations are CC BY 4.0, and its images keep their Flickr licences and are used for research only. Stable Diffusion 1.5 is used under the CreativeML OpenRAIL-M licence, OWL-ViT, Faster R-CNN, CLIP, BERT, T5 and CLIP-FlanT5 under their own licences, the LoRA training script in [`milestone-3/exp1/third_party`](milestone-3/exp1/third_party) keeps its Apache 2.0 header, and the fonts inside the OurGlass pages are under the SIL Open Font License 1.1. The photos of our own objects come from our first course project and stay private.
