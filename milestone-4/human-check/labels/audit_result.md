# Human check of the two judges (60 pictures)

Exploratory, added after the results were known. No registered verdict changes.

Labellers: 3 (Mukul, Praniti, Tanmayi). Items with at least one answer: 60 of 60.
Agreement between people (Fleiss' kappa, yes/no/can't tell, 60 items answered by all): 0.37.

## Majority vote against each judge

| Group | Items | People say present | Tie | Agree with M2 detectors | Agree with VQAScore |
|---|---|---|---|---|---|
| both_absent | 6 | 0 of 6 (0.0%) | 0 | 6 of 6 (100.0%) | 6 of 6 (100.0%) |
| both_present | 6 | 6 of 6 (100.0%) | 0 | 6 of 6 (100.0%) | 6 of 6 (100.0%) |
| disagree | 48 | 6 of 46 (13.0%) | 2 | 40 of 46 (87.0%) | 6 of 46 (13.0%) |
| all | 60 | 12 of 58 (20.7%) | 2 | 52 of 58 (89.7%) | 18 of 58 (31.0%) |

## The headline number

On the objects the M2 detectors call missing and VQAScore calls present (all 48 such objects, not a sample), people side with VQAScore on 6 of 46 decided items (13.0%, Wilson 95% 6% to 26%); 2 tied.
Bootstrap over items, 5,000 draws: 4% to 24%.

Reading it: near 100% means the detectors under-count and many of the 190 'missing' objects were never missing; near 0% means VQAScore is lenient; near 50% means the two judges split the hard cases and neither should be trusted alone.

## Each labeller

| Labeller | Answered | Can't tell | Agree with M2 | Agree with VQAScore |
|---|---|---|---|---|
| Mukul | 60 | 23 | 97.3% | 24.3% |
| Praniti | 60 | 6 | 96.3% | 25.9% |
| Tanmayi | 60 | 7 | 84.9% | 37.7% |

Note: agreement over 'all' is not an accuracy estimate for either judge, because the sample over-represents the hard cases on purpose.
