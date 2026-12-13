# Steady the pour, measured

Does the demo's Steady switch make a picture that matches the sentence more often, and what does it cost? Steady adds three guards at inference time and changes no weights: a fixed negative prompt, Attend-and-Excite when a sentence names two or more things, and a repaint on a new seed when the picture is blacked out or our judge misses a named thing (at most three paintings, and a third only while it would still finish within 12.5 s). Everything else on the page, and every number in the report, uses the plain Milestone 3 setting.

**Prompts.** 40 sentences of the kind an audience types, in ten categories, each with the questions a picture must answer yes to ([`prompts.json`](prompts.json)). Every prompt is painted under seeds 0, 1 and 2 in three modes: plain, the guards with one painting, and the guards with repaints.

**Pass.** A picture passes when it is not blacked out and VQAScore (CLIP-FlanT5-XL) answers yes (at least 0.5) to every question. VQAScore is not the judge the guards consult when they decide to repaint, so a repaint cannot pass a picture just by satisfying its own judge.

| | plain | guards, one painting | guards and repaints |
|---|---|---|---|
| pass | 84/120 (70%) | 90/120 (75%) | 102/120 (85%) |
| blacked out | 3/120 | 2/120 | 0/120 |
| painting seconds, median | 3.7 | 5.7 | 6.4 |

The paired gain of the guards with repaints over plain is +15.0 points, with a 95% bootstrap interval over prompts of [+4.2, +26.7]. We built the guards while looking at these same prompts, so this is an in-sample estimate; a fresh prompt set would give a fair one. The full tables by category and by prompt are in [`out/summary.md`](out/summary.md), and [`out/sheet_1.jpg`](out/sheet_1.jpg) and [`out/sheet_2.jpg`](out/sheet_2.jpg) show every picture, plain on the left and guarded on the right, framed green when it passes.

## Run it

With the demo server stopped (both need the GPU), from this folder, in the environment of [`../../deploy/modal/requirements-modal.txt`](../../deploy/modal/requirements-modal.txt):

```
python run_bench.py --mode plain --seeds 0 1 2
python run_bench.py --mode guarded --seeds 0 1 2
python run_bench.py --mode guarded --seeds 0 1 2 --attempts 1 --tag guarded_noretry
python score_vqa.py --cache <folder holding models--zhiqiulin--clip-flant5-xl>
python report.py
```

`score_vqa.py` runs in the VQAScore environment of [`milestone-3/exp1`](../../../milestone-3/exp1) (`t2v_metrics` 3.0). `report.py` writes the sheets as PNG; the copies here are JPEG to keep the repository small.

## Files

| Path | What it holds |
|---|---|
| `run_bench.py`, `score_vqa.py`, `report.py` | paint, score, summarise |
| `out/<mode>/s<seed>/runs.jsonl` | every painting: seeds tried, blacked out or not, the judge's verdicts, seconds |
| `out/vqa.jsonl` | VQAScore for every picture and question |
| `bench.log`, `bench2.log`, `bench3.log` | the console output of the bench runs |
| `out_discarded/` | the first version of the guards, run before the version the demo ships, kept for the record and not used above |
