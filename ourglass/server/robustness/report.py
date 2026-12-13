"""Pass rates and contact sheets from out/vqa.jsonl and the runs.

    python report.py      (w2w or vqa environment; needs Pillow and numpy only)

Writes out/summary.md and out/sheet_1.png, out/sheet_2.png: one row per prompt, the Milestone 3 setting
(plain) on the left and the guarded demo on the right, one column per seed, framed green when the picture
passes and red when it fails.
"""
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
MODES = ["plain", "guarded_noretry", "guarded"]   # table columns; the sheets show plain and guarded
SHEET = ["plain", "guarded"]
NAMES = {"plain": "plain (M3)", "guarded_noretry": "guards, one painting", "guarded": "guards + repaint", "guarded_v1": "first guard version"}


def boot_diff(a, b, n=2000, seed=0):
    """95% bootstrap interval over prompts for the paired difference in pass rate (b - a)."""
    rng = np.random.default_rng(seed)
    d = np.asarray(b, float) - np.asarray(a, float)
    m = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(n)]
    return d.mean(), np.percentile(m, 2.5), np.percentile(m, 97.5)


def main():
    prompts = json.load(open(HERE / "prompts.json", encoding="utf-8"))["prompts"]
    vqa = {(r["mode"], r["seed"], r["id"]): r for r in map(json.loads, open(OUT / "vqa.jsonl", encoding="utf-8"))}
    runs = {}
    for f in OUT.glob("*/s*/runs.jsonl"):
        for r in map(json.loads, open(f, encoding="utf-8")):
            runs[(r["mode"], r["seed"], r["id"])] = r
    seeds = sorted({k[1] for k in vqa})
    lines = ["# Live demo prompts: Milestone 3 setting against the guarded demo", ""]
    lines.append(f"{len(prompts)} prompts x {len(seeds)} seeds ({', '.join(map(str, seeds))}). A picture passes when it is "
                 "not blacked out and VQAScore (clip-flant5-xl) says yes (>= 0.5) to every question in prompts.json.")
    lines.append("")
    lines.append("| | " + " | ".join(NAMES[m] for m in MODES) + " |")
    lines.append("|---" * (len(MODES) + 1) + "|")
    per = {m: [] for m in MODES}
    for m in MODES:
        rows = [vqa[(m, s, p["id"])] for s in seeds for p in prompts if (m, s, p["id"]) in vqa]
        per[m] = rows
    def rate(rows, key=lambda r: r["pass"]):
        return f"{sum(map(key, rows))}/{len(rows)} ({100 * np.mean([key(r) for r in rows]):.0f}%)" if rows else "-"
    lines.append("| pass | " + " | ".join(rate(per[m]) for m in MODES) + " |")
    lines.append("| blacked out | " + " | ".join(rate(per[m], lambda r: r["flagged"]) for m in MODES) + " |")
    for m in MODES:
        rs = [runs[k] for k in runs if k[0] == m]
        if rs:
            sec = np.array([r["seconds"] for r in rs])
            att = np.array([len(r["tries"]) for r in rs])
            per[m + "_t"] = (np.median(sec), np.percentile(sec, 90), sec.max(), att.mean())
    lines.append("| painting seconds, median / 90th pct / max | " + " | ".join(
        f"{per[m + '_t'][0]:.1f} / {per[m + '_t'][1]:.1f} / {per[m + '_t'][2]:.1f}" if m + "_t" in per else "-" for m in MODES) + " |")
    lines.append("| paintings per pour, mean | " + " | ".join(
        f"{per[m + '_t'][3]:.2f}" if m + "_t" in per else "-" for m in MODES) + " |")
    lines.append("| whole-prompt VQAScore, mean | " + " | ".join(
        f"{np.mean([r['whole'] for r in per[m]]):.3f}" if per[m] else "-" for m in MODES) + " |")
    both = [(vqa[("plain", s, p["id"])]["pass"], vqa[("guarded", s, p["id"])]["pass"]) for s in seeds for p in prompts
            if ("plain", s, p["id"]) in vqa and ("guarded", s, p["id"]) in vqa]
    if both:
        # paired over prompts: each prompt's pass share across seeds
        a = [np.mean([vqa[("plain", s, p["id"])]["pass"] for s in seeds]) for p in prompts]
        b = [np.mean([vqa[("guarded", s, p["id"])]["pass"] for s in seeds]) for p in prompts]
        d, lo, hi = boot_diff(a, b)
        lines.append("")
        lines.append(f"Paired difference in pass rate, guarded minus plain: {100 * d:+.1f} points, 95% bootstrap interval over prompts [{100 * lo:+.1f}, {100 * hi:+.1f}].")
    lines.append("")
    lines.append("## By category")
    lines.append("")
    lines.append("| category | prompts | " + " | ".join(NAMES[m] for m in MODES) + " |")
    lines.append("|---" * (len(MODES) + 2) + "|")
    cats = defaultdict(list)
    for p in prompts:
        cats[p["cat"]].append(p["id"])
    for c, ids in cats.items():
        cell = lambda m: rate([vqa[(m, s, i)] for s in seeds for i in ids if (m, s, i) in vqa])
        lines.append(f"| {c} | {len(ids)} | " + " | ".join(cell(m) for m in MODES) + " |")
    lines.append("")
    lines.append("## By prompt (passes out of seeds)")
    lines.append("")
    lines.append("| id | prompt | " + " | ".join(NAMES[m] for m in MODES) + " |")
    lines.append("|---" * (len(MODES) + 2) + "|")
    for p in prompts:
        cell = lambda m: str(sum(vqa[(m, s, p["id"])]["pass"] for s in seeds if (m, s, p["id"]) in vqa))
        lines.append(f"| {p['id']} | {p['prompt']} | " + " | ".join(cell(m) for m in MODES) + " |")
    (OUT / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:16]))
    sheets(prompts, seeds, vqa)


def sheets(prompts, seeds, vqa, size=150, label=230):
    try:
        font = ImageFont.truetype("arial.ttf", 13)
        head = ImageFont.truetype("arialbd.ttf", 15)
    except OSError:
        font = head = ImageFont.load_default()
    cols = [(m, s) for m in SHEET for s in seeds]
    gap = 14
    for part, chunk in enumerate([prompts[:20], prompts[20:]], 1):
        w = label + len(cols) * (size + 6) + gap
        h = 30 + len(chunk) * (size + 6)
        sheet = Image.new("RGB", (w, h), (250, 248, 243))
        d = ImageDraw.Draw(sheet)
        for j, (m, s) in enumerate(cols):
            x = label + j * (size + 6) + (gap if m == "guarded" else 0)
            d.text((x + 4, 8), f"{'M3 plain' if m == 'plain' else 'guarded'} seed {s}", fill=(30, 30, 30), font=head)
        for i, p in enumerate(chunk):
            y = 30 + i * (size + 6)
            words, line, rows = p["prompt"].split(), "", []
            for wd in words:
                if d.textlength(line + " " + wd, font=font) > label - 16:
                    rows.append(line)
                    line = wd
                else:
                    line = (line + " " + wd).strip()
            rows.append(line)
            d.text((6, y + 4), p["id"] + "  " + p["cat"], fill=(120, 110, 100), font=font)
            for k, r in enumerate(rows):
                d.text((6, y + 22 + 16 * k), r, fill=(20, 20, 20), font=font)
            for j, (m, s) in enumerate(cols):
                x = label + j * (size + 6) + (gap if m == "guarded" else 0)
                f = OUT / m / f"s{s}" / f"{p['id']}.png"
                v = vqa.get((m, s, p["id"]))
                if not f.exists() or v is None:
                    continue
                c = (40, 160, 70) if v["pass"] else (200, 50, 40)
                d.rectangle([x - 3, y - 3, x + size + 2, y + size + 2], fill=c)
                sheet.paste(Image.open(f).convert("RGB").resize((size, size)), (x, y))
        sheet.save(OUT / f"sheet_{part}.png")


if __name__ == "__main__":
    main()
