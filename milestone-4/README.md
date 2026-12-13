# Milestone 4: the final submission

Part of [Time Travel Inside a Diffusion Model](../README.md).

| | |
|---|---|
| Final report | [`IE7615_P2_Final_Group7_report.pdf`](IE7615_P2_Final_Group7_report.pdf): 8 pages in the IEEE conference format, with the ethical considerations in Section VI |
| Slides | [`IE7615_P2_Final_Group7_slides.pdf`](IE7615_P2_Final_Group7_slides.pdf): the 19 slides of our final presentation |
| Live demo | [ourglass.fly.dev](https://ourglass.fly.dev), with its code in [`ourglass/`](../ourglass) |
| Demo video | [youtu.be/f9m4DTzvwEU](https://youtu.be/f9m4DTzvwEU): a 4:45 walkthrough of OurGlass |
| Gallery | [`gallery/`](gallery): 299 pictures in nine sets, the clearest example of each result, the final model's best pictures and the failures that taught us the most, also as a 26-page PDF |

The final report brings the four milestones together: the four text inputs under one protocol, when a named object is lost and whether rewinding saves it, our own objects through LoRA, and what the live demo adds. Every number in it comes from a result file in this repository.

## What was added for the final report

Three analyses go beyond the Milestone 3 report. All of them were run after the registered results were known, so they are exploratory and change no registered verdict.

- **People against the judges** ([`human-check/`](human-check)). Three of us labelled 60 original paintings and 40 futures blind to both judges. Where the registered detectors call an object missing and VQAScore calls it present, the majority saw it in only 6 of 46 decided cases, so VQAScore's pass on H3b rests mostly on objects that are not there. Where the detectors' "rescue" came from OWL-ViT alone, people confirmed it in 2 of 12 cases.
- **How often the two judges agree** ([`analysis/`](analysis)). [`judge_agree.py`](analysis/judge_agree.py) cross-tabulates the registered rule and VQAScore over all 12,576 object readings in the futures, and over the lost objects at each rewind point; [`judge_sens.py`](analysis/judge_sens.py) recomputes the committor with Faster R-CNN alone, which shows that its fall from step 0 to step 12 does not depend on OWL-ViT. Both read only result files already in the repository and print their tables.
- **H2 under both judges** ([`m3_h2_vqa.py`](../milestone-3/exp1/scripts/m3_h2_vqa.py), output [`e2_h2_both_judges.json`](../milestone-3/exp1/Results/m3_vqa/e2_h2_both_judges.json)). The registered test of whether the commit step is a point of no return, run again with VQAScore as the judge and everything else held fixed. It lives in Milestone 3 beside `m3_futures.py`, whose functions it calls; its run under the registered judge reproduces `summary.json` exactly. H2 fails under both judges (Holm p = 0.45 and 0.64).

```
python milestone-4/analysis/judge_agree.py
python milestone-4/analysis/judge_sens.py
```
