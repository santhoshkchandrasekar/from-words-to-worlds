"""Score the 60-picture human check.

Usage:  python score_audit.py <folder with the CSVs> [sample.json] [prefix]

Part 1: python score_audit.py <folder>
Part 2: python score_audit.py <folder> audit2_sample.json audit2

Reads every audit_<name>.csv in the folder, compares people with the two
automatic judges, and writes audit_result.md next to the CSVs.

This check was added after the results were known. It is exploratory and
does not change any registered verdict.
"""
import csv, glob, json, math, os, random, sys
from collections import Counter, defaultdict

folder = sys.argv[1] if len(sys.argv) > 1 else "."
here = os.path.dirname(os.path.abspath(__file__))
sample_path = sys.argv[2] if len(sys.argv) > 2 else os.path.join(here, "audit_sample.json")
sample = {r["item"]: r for r in json.load(open(sample_path))}
prefix = sys.argv[3] if len(sys.argv) > 3 else "audit"

labels = defaultdict(dict)  # item -> labeller -> answer
for path in sorted(glob.glob(os.path.join(folder, prefix + "_*.csv"))):
    if path.endswith("_result.csv"):
        continue
    for row in csv.DictReader(open(path, newline="", encoding="utf-8-sig")):
        who = (row.get("labeller") or "").strip()
        item = (row.get("item") or "").strip()
        ans = (row.get("answer") or "").strip().lower()
        if who and item in sample and ans in ("yes", "no", "unsure"):
            labels[item][who] = ans
people = sorted({w for d in labels.values() for w in d})
if not people:
    sys.exit("No " + prefix + "_*.csv files with answers found in " + folder)


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (mid - half, mid + half)


def majority(item):
    """yes / no / tie, from the yes and no votes only."""
    c = Counter(labels[item].values())
    if c["yes"] > c["no"]:
        return "yes"
    if c["no"] > c["yes"]:
        return "no"
    return "tie"


def fleiss(items, cats=("yes", "no", "unsure")):
    """Fleiss' kappa over items that every labeller answered."""
    rows = [Counter(labels[i].values()) for i in items if len(labels[i]) == len(people)]
    n = len(people)
    if n < 2 or not rows:
        return float("nan"), 0
    N = len(rows)
    pj = [sum(r[c] for r in rows) / (N * n) for c in cats]
    Pi = [(sum(r[c] ** 2 for c in cats) - n) / (n * (n - 1)) for r in rows]
    Pbar, Pe = sum(Pi) / N, sum(p * p for p in pj)
    return ((Pbar - Pe) / (1 - Pe) if Pe < 1 else float("nan")), N


def pct(k, n):
    return "n/a" if n == 0 else f"{100 * k / n:.1f}%"


L = []
L.append("# Human check of the two judges (%d pictures)" % len(sample))
L.append("")
L.append("Exploratory, added after the results were known. No registered verdict changes.")
L.append("")
L.append(f"Labellers: {len(people)} ({', '.join(people)}). "
         f"Items with at least one answer: {len(labels)} of {len(sample)}.")
kap, nk = fleiss(list(sample))
L.append(f"Agreement between people (Fleiss' kappa, yes/no/can't tell, {nk} items answered by all): {kap:.2f}.")
L.append("")

L.append("## Majority vote against each judge")
L.append("")
L.append("| Group | Items | People say present | Tie | Agree with M2 detectors | Agree with VQAScore |")
L.append("|---|---|---|---|---|---|")
for name in sorted({r["stratum"] for r in sample.values()}) + ["all"]:
    ids = [i for i, r in sample.items() if (name == "all" or r["stratum"] == name) and i in labels]
    maj = {i: majority(i) for i in ids}
    dec = [i for i in ids if maj[i] != "tie"]
    yes = sum(maj[i] == "yes" for i in dec)
    m2 = sum((maj[i] == "yes") == bool(int(sample[i]["m2_present"])) for i in dec)
    vq = sum((maj[i] == "yes") == bool(int(sample[i]["vqa_present"])) for i in dec)
    L.append(f"| {name} | {len(ids)} | {yes} of {len(dec)} ({pct(yes, len(dec))}) | {len(ids) - len(dec)} | "
             f"{m2} of {len(dec)} ({pct(m2, len(dec))}) | {vq} of {len(dec)} ({pct(vq, len(dec))}) |")
L.append("")

if any(r["stratum"] == "disagree" for r in sample.values()):
    ids = [i for i, r in sample.items() if r["stratum"] == "disagree" and i in labels]
    dec = [i for i in ids if majority(i) != "tie"]
    yes = sum(majority(i) == "yes" for i in dec)
    lo, hi = wilson(yes, len(dec))
    L.append("## The headline number")
    L.append("")
    L.append(f"On the objects the M2 detectors call missing and VQAScore calls present "
             f"(all 48 such objects, not a sample), people side with VQAScore on "
             f"{yes} of {len(dec)} decided items ({pct(yes, len(dec))}, Wilson 95% "
             f"{100 * lo:.0f}% to {100 * hi:.0f}%); {len(ids) - len(dec)} tied.")
    if dec:
        random.seed(20261208)
        boots = []
        for _ in range(5000):
            s = [random.choice(dec) for _ in dec]
            boots.append(sum(majority(i) == "yes" for i in s) / len(s))
        boots.sort()
        L.append(f"Bootstrap over items, 5,000 draws: {100 * boots[125]:.0f}% to {100 * boots[4874]:.0f}%.")
    L.append("")
    L.append("Reading it: near 100% means the detectors under-count and many of the 190 'missing' "
             "objects were never missing; near 0% means VQAScore is lenient; near 50% means the two "
             "judges split the hard cases and neither should be trusted alone.")
    L.append("")

resc = [n for n in ("rescue_owl_only", "rescue_frcnn") if any(r["stratum"] == n for r in sample.values())]
if resc:
    L.append("## Are the rescues real?")
    L.append("")
    L.append("Futures from step 8 in which the Milestone 2 detectors say the lost object came back.")
    for n in resc:
        ids = [i for i, r in sample.items() if r["stratum"] == n and i in labels]
        dec = [i for i in ids if majority(i) != "tie"]
        yes = sum(majority(i) == "yes" for i in dec)
        lo, hi = wilson(yes, len(dec))
        what = "only OWL-ViT fires" if n == "rescue_owl_only" else "Faster R-CNN fires"
        L.append(f"- Where {what}: people see the object in {yes} of {len(dec)} decided items "
                 f"({pct(yes, len(dec))}, Wilson 95% {100 * lo:.0f}% to {100 * hi:.0f}%); {len(ids) - len(dec)} tied.")
    L.append("")
    L.append("In the experiment 89 of the 350 step-8 finds are OWL-only (25.4%). A rough corrected find count is "
             "261 x (share confirmed where Faster R-CNN fires) + 89 x (share confirmed where only OWL-ViT fires).")
    L.append("")

L.append("## Each labeller")
L.append("")
L.append("| Labeller | Answered | Can't tell | Agree with M2 | Agree with VQAScore |")
L.append("|---|---|---|---|---|")
for w in people:
    mine = {i: d[w] for i, d in labels.items() if w in d}
    dec = [i for i, a in mine.items() if a != "unsure"]
    m2 = sum((mine[i] == "yes") == bool(int(sample[i]["m2_present"])) for i in dec)
    vq = sum((mine[i] == "yes") == bool(int(sample[i]["vqa_present"])) for i in dec)
    L.append(f"| {w} | {len(mine)} | {len(mine) - len(dec)} | {pct(m2, len(dec))} | {pct(vq, len(dec))} |")
L.append("")
L.append("Note: agreement over 'all' is not an accuracy estimate for either judge, because the "
         "sample over-represents the hard cases on purpose.")

out = os.path.join(folder, prefix + "_result.md")
open(out, "w", encoding="utf-8").write("\n".join(L) + "\n")
with open(os.path.join(folder, prefix + "_result.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["item", "stratum", "thing", "m2_present", "vqa_present", "vqa"] + people + ["majority"])
    for i, r in sample.items():
        w.writerow([i, r["stratum"], r["category"], r["m2_present"], r["vqa_present"], r["vqa"]]
                   + [labels.get(i, {}).get(p, "") for p in people]
                   + [majority(i) if i in labels else ""])
print("\n".join(L))
