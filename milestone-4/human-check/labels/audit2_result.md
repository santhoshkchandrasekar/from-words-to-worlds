# Human check of the two judges (40 pictures)

Exploratory, added after the results were known. No registered verdict changes.

Labellers: 3 (Mukul, Praniti, Tanmayi). Items with at least one answer: 40 of 40.
Agreement between people (Fleiss' kappa, yes/no/can't tell, 40 items answered by all): 0.47.

## Majority vote against each judge

| Group | Items | People say present | Tie | Agree with M2 detectors | Agree with VQAScore |
|---|---|---|---|---|---|
| absent_vqa_no | 5 | 0 of 5 (0.0%) | 0 | 5 of 5 (100.0%) | 5 of 5 (100.0%) |
| absent_vqa_yes | 5 | 0 of 5 (0.0%) | 0 | 5 of 5 (100.0%) | 0 of 5 (0.0%) |
| rescue_frcnn | 15 | 7 of 10 (70.0%) | 5 | 7 of 10 (70.0%) | 8 of 10 (80.0%) |
| rescue_owl_only | 15 | 2 of 12 (16.7%) | 3 | 2 of 12 (16.7%) | 7 of 12 (58.3%) |
| all | 40 | 9 of 32 (28.1%) | 8 | 19 of 32 (59.4%) | 20 of 32 (62.5%) |

## Are the rescues real?

Futures from step 8 in which the Milestone 2 detectors say the lost object came back.
- Where only OWL-ViT fires: people see the object in 2 of 12 decided items (16.7%, Wilson 95% 5% to 45%); 3 tied.
- Where Faster R-CNN fires: people see the object in 7 of 10 decided items (70.0%, Wilson 95% 40% to 89%); 5 tied.

In the experiment 89 of the 350 step-8 finds are OWL-only (25.4%). A rough corrected find count is 261 x (share confirmed where Faster R-CNN fires) + 89 x (share confirmed where only OWL-ViT fires).

## Each labeller

| Labeller | Answered | Can't tell | Agree with M2 | Agree with VQAScore |
|---|---|---|---|---|
| Mukul | 40 | 14 | 57.7% | 65.4% |
| Praniti | 40 | 6 | 52.9% | 58.8% |
| Tanmayi | 40 | 7 | 69.7% | 69.7% |

Note: agreement over 'all' is not an accuracy estimate for either judge, because the sample over-represents the hard cases on purpose.
