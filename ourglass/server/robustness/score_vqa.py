"""VQAScore (clip-flant5-xl) for the bench pictures, in the vqa environment, as milestone-3/exp1/scripts/m3_vqa.py
reaches the model. For every picture: P(Yes) for each of the prompt's questions, and for the whole prompt
('Does this figure show "<prompt>"?', the package's default VQAScore question).

    python score_vqa.py --cache <folder holding models--zhiqiulin--clip-flant5-xl>

Writes out/vqa.jsonl. A picture passes when it is not blacked out and every question scores at least 0.5.
"""
import argparse
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "exp1" / "scripts"))

from m3_vqa import ANSWER_TEMPLATE, MODEL, QUESTION_TEMPLATE, clip_t5_module  # noqa: E402

WHOLE = 'Does this figure show "{}"? Please answer yes or no.'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True)
    args = ap.parse_args()
    prompts = {p["id"]: p for p in json.load(open(HERE / "prompts.json", encoding="utf-8"))["prompts"]}
    model = clip_t5_module().CLIPT5Model(model_name=MODEL, device="cuda", cache_dir=args.cache)
    done = set()
    dest = HERE / "out" / "vqa.jsonl"
    if dest.exists():
        done = {(r["mode"], r["seed"], r["id"]) for r in map(json.loads, open(dest, encoding="utf-8"))}
    with open(dest, "a", encoding="utf-8") as f:
        for runs in sorted((HERE / "out").glob("*/s*/runs.jsonl")):
            for r in map(json.loads, open(runs, encoding="utf-8")):
                key = (r["mode"], r["seed"], r["id"])
                if key in done:
                    continue
                p = prompts[r["id"]]
                pic = str(runs.parent / f"{r['id']}.png")
                qs = model.forward(images=[pic] * len(p["q"]), texts=p["q"], question_template=QUESTION_TEMPLATE,
                                   answer_template=ANSWER_TEMPLATE)
                whole = model.forward(images=[pic], texts=[p["prompt"]], question_template=WHOLE,
                                      answer_template=ANSWER_TEMPLATE)
                qs = [round(float(x), 4) for x in qs.float().cpu()]
                row = {"mode": r["mode"], "seed": r["seed"], "id": r["id"], "flagged": r["flagged"], "q": qs,
                       "whole": round(float(whole.float().cpu()[0]), 4),
                       "pass": (not r["flagged"]) and all(x >= 0.5 for x in qs)}
                f.write(json.dumps(row) + "\n")
                f.flush()
                print(r["mode"], r["seed"], r["id"], row["pass"], qs, flush=True)


if __name__ == "__main__":
    main()
