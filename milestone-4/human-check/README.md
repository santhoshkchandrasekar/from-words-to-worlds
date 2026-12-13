# People against the judges

Our two automatic judges disagree. The registered judge from Milestone 2 (Faster R-CNN at 0.5 or OWL-ViT at 0.1) and VQAScore (CLIP-FlanT5-XL, present at 0.5) split on whether rewinding passes its registered bar, so we asked people. This check was added after the results were known. It is exploratory and changes no registered verdict.

Three of us (Mukul, Praniti and Tanmayi) labelled every picture on a page that showed one picture and one object name at a time, in random order, without either judge's answer, and answered yes, no or can't tell. The majority of the yes and no votes decides an item; a tie is left undecided.

## Part 1: the originals the judges disagree on

60 objects on 57 failing paintings: all 48 objects that the registered judge calls missing and VQAScore calls present (a census, not a sample), plus 6 that both call absent and 6 that both call present, drawn with a fixed seed.

People saw the object in **6 of the 46 decided cases** (13%, Wilson 95% interval 6% to 26%; 2 ties), and agreed with both judges on all 12 controls. Agreement between labellers was moderate (Fleiss' kappa 0.37). People therefore side with the registered judge, and VQAScore's extra finds, which carry its pass on H3b, are mostly not there. Full tables: [`labels/audit_result.md`](labels/audit_result.md).

## Part 2: are the rescues real?

40 futures from step 8 (the registered rewind point) of objects the registered judge called missing in the original: 15 where it says the object came back through OWL-ViT alone, 15 where Faster R-CNN fires, and 10 where it still calls the object missing (5 that VQAScore calls present, 5 that it does not).

Where only OWL-ViT reported the object back, people saw it in **2 of 12** decided cases; where Faster R-CNN did, in **7 of 10**; and in none of the 5 futures that only VQAScore called fixed (kappa 0.47). Both judges over-count, the registered judge mostly through OWL-ViT, so the absolute fix rates in the report are likely too high. The fall in the committor survives removing OWL-ViT: with Faster R-CNN alone, *q* falls from 0.42 at step 0 to 0.15 at step 12 ([`../analysis/judge_sens.py`](../analysis/judge_sens.py)). Full tables: [`labels/audit2_result.md`](labels/audit2_result.md).

## Files

| Path | What it holds |
|---|---|
| [`audit_sample.py`](audit_sample.py), [`audit2_sample.py`](audit2_sample.py) | draw the two samples from the Milestone 3 result files (seed 20261208) |
| [`audit_sample.json`](audit_sample.json), [`audit2_sample.json`](audit2_sample.json) | the samples as drawn, with both judges' answers for every item |
| [`build_page.py`](build_page.py), [`build_page2.py`](build_page2.py), [`page_template.html`](page_template.html) | build the labelling pages from the futures' pictures |
| [`audit_labelling_page.html`](audit_labelling_page.html), [`audit_labelling_page_part2.html`](audit_labelling_page_part2.html) | the two pages exactly as the labellers used them; open one in a browser to see the task |
| [`labels/`](labels) | each labeller's answers (with position and seconds per item) and the scored results |
| [`score_audit.py`](score_audit.py) | majority votes, agreement with each judge, Wilson intervals and Fleiss' kappa |

## Run it

The sampling and the scoring need only Python's standard library and the result files already in this repository:

```
python milestone-4/human-check/audit_sample.py
python milestone-4/human-check/audit2_sample.py
python milestone-4/human-check/score_audit.py milestone-4/human-check/labels
python milestone-4/human-check/score_audit.py milestone-4/human-check/labels milestone-4/human-check/audit2_sample.json audit2
```

Both samples come out byte for byte as saved, and scoring the saved labels gives the saved results. Rebuilding the labelling pages needs the futures' pictures (`milestone-3/exp1/data/m3_futures`, not in git) and Pillow.
