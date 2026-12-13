"""Paint every prompt of prompts.json the way the demo server would, without the 31 preview frames.

    python run_bench.py --mode plain     the Milestone 3 setting (server.py --plain)
    python run_bench.py --mode guarded   the demo's guards on (server.py)

Writes out/<mode>/s<seed>/<id>.png (the picture the page would end on: blocked_picture() when every
attempt was blacked out) and out/<mode>/s<seed>/runs.jsonl (attempts, judge verdicts, seconds).
Run with the w2w environment, with the demo server stopped (both want the GPU).
"""
import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import server  # noqa: E402  (sets up the paths to the team's w2w package)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["plain", "guarded"], required=True)
    ap.add_argument("--seeds", type=int, nargs="+", default=[0])
    ap.add_argument("--only", nargs="*", help="prompt ids")
    ap.add_argument("--tag", help="output folder name (default: the mode)")
    ap.add_argument("--attempts", type=int, help="override server.MAX_ATTEMPTS (1 = no repaint at all)")
    args = ap.parse_args()
    prompts = json.load(open(HERE / "prompts.json", encoding="utf-8"))["prompts"]
    if args.only:
        prompts = [p for p in prompts if p["id"] in args.only]
    if args.attempts:
        server.MAX_ATTEMPTS = args.attempts
    tag = args.tag or args.mode
    studio = server.Studio("cuda", guard=args.mode == "guarded")
    studio.paint("a photo of a cat", 0)                     # warm-up, as the server does
    for seed in args.seeds:
        out = HERE / "out" / tag / f"s{seed}"
        out.mkdir(parents=True, exist_ok=True)
        with open(out / "runs.jsonl", "a", encoding="utf-8") as log:
            for p in prompts:
                text, words, word_slots, content, heads = studio.prepare(p["prompt"])
                studio._sync()
                t = time.perf_counter()
                tl, verdicts, tries = studio.paint_best(text, seed, words, word_slots, heads)
                studio._sync()
                secs = time.perf_counter() - t
                img = server.blocked_picture() if tl.flagged else tl.final
                img.save(out / f"{p['id']}.png")
                row = {"id": p["id"], "prompt": text, "mode": tag, "seed": seed, "used_seed": tl.seed,
                       "flagged": bool(tl.flagged), "seconds": round(secs, 2), "tries": tries,
                       "watched": [{"word": words[i], **v} for i, v in zip(heads, verdicts)]}
                log.write(json.dumps(row) + "\n")
                log.flush()
                print(f"{tag} s{seed} {p['id']} {secs:5.1f}s tries={len(tries)} flagged={tl.flagged} "
                      f"found={sum(v['found'] for v in verdicts)}/{len(heads)}  {text}", flush=True)


if __name__ == "__main__":
    main()
