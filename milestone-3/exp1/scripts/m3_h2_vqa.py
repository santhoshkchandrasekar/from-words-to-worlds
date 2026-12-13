"""H2 (possible futures, E2) read under VQAScore, with the registered test unchanged.

    python scripts/m3_h2_vqa.py      # reads Results/, writes Results/m3_vqa/e2_h2_both_judges.json

The pre-registration (milestone-3/m3_preregistration.md, section 3) records VQAScore on every future as a
measure, but the H2 reading was only computed under the M2 rule. This script runs the same function
that produced Results/m3_futures/summary.json, scripts/m3_futures.analyze_tables, twice:

  1. with presence from the M2 rule (judges.csv), as a check that it reproduces summary.json exactly;
  2. with presence from VQAScore at 0.5 (m3_vqa/e2_vqa.csv), everything else held fixed.

Held fixed under both judges: the paintings, which objects count as missing (the M2 label on the
original, as in scripts/m3_futures_vqa.py), each object's M2 commit step (r 0.8), the 1 to 12 range,
the placebo (2,000 shuffles of commit steps within class, seed 0), the bootstrap (2,000 caption
resamples, seed 0), and the Holm family H1, H2, H3. No image is generated and no GPU is used.
"""
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import m3_futures as mf  # noqa: E402

OUT = mf.RESULTS / "m3_vqa" / "e2_h2_both_judges.json"


def run(jud: pd.DataFrame, obj_base: pd.DataFrame, fut_base: pd.DataFrame) -> dict:
    """analyze_tables with q, fix and all_found rebuilt from one judge's presence table."""
    j = jud.merge(obj_base[mf.OBJ_KEY + ["missing", "group"]], on=mf.OBJ_KEY, how="inner", validate="many_to_one")
    obj = obj_base.drop(columns=mf.Q_COLS).merge(mf.committor(j), on=mf.OBJ_KEY, how="left", validate="one_to_one")
    assert obj[mf.Q_COLS].notna().all().all()
    fut = fut_base.drop(columns=["all_found", "fix"]).merge(mf.future_flags(j), on=mf.FUTURE_KEY, how="left",
                                                            validate="one_to_one")
    summary, _, _ = mf.analyze_tables(obj, fut)
    return summary


def main():
    sel = pd.read_csv(mf.SELECTION)
    obj_base, fut_base, counts = mf.analysis_tables(sel)

    m2 = run(pd.read_csv(mf.JUDGES), obj_base, fut_base)
    reg = json.loads((mf.OUT / "summary.json").read_text())
    for h in ("H1", "H2", "H3"):
        assert m2[h]["p_holm"] == reg[h]["p_holm"] and m2[h]["reading"] == reg[h]["reading"], h
    for k in ("estimate", "ci95", "p_placebo", "placebo_mean", "placebo_95_range", "n_objects", "n_captions"):
        assert m2["H2"][k] == reg["H2"][k], ("H2", k, m2["H2"][k], reg["H2"][k])

    v = pd.read_csv(mf.RESULTS / "m3_vqa" / "e2_vqa.csv")
    v = v[v["at"].notna()].assign(at=lambda d: d["at"].astype(int), future=lambda d: d["future"].astype(int))
    jv = v[mf.OBJ_KEY + ["at", "future", "present_vqa"]].rename(columns={"present_vqa": "present"})
    assert len(jv) == len(pd.read_csv(mf.JUDGES)), "VQAScore does not cover every judged future and object"
    vq = run(jv, obj_base, fut_base)

    out = {"m2_rule": {h: m2[h] for h in ("H1", "H2", "H3")},
           "vqascore": {h: vq[h] for h in ("H1", "H2", "H3")},
           "judge_vqascore": "VQAScore (CLIP-FlanT5-XL), 'Is there a {class} in the image?', present at 0.5",
           "held_fixed": "paintings, missing labels (M2 rule on the original), M2 commit step r 0.8, range 1 to 12, "
                         "placebo 2000 within-class shuffles seed 0, bootstrap 2000 caption resamples seed 0, "
                         "Holm family H1 H2 H3",
           "check": "M2-rule run reproduces Results/m3_futures/summary.json for H1, H2, H3",
           "counts": counts}
    OUT.write_text(json.dumps(out, indent=1))
    for k in ("m2_rule", "vqascore"):
        h = out[k]["H2"]
        print(f"{k}: H2 mean D {h['estimate']} {h['ci95']}, placebo {h['placebo_mean']} {h['placebo_95_range']}, "
              f"p {h['p_placebo']}, Holm {round(h['p_holm'], 4)}, {h['reading']}, n {h['n_objects']} objects "
              f"/ {h['n_captions']} captions")
        print(f"   Holm: H1 {out[k]['H1']['p_holm']} {out[k]['H1']['reading']}; "
              f"H3 {out[k]['H3']['p_holm']} {out[k]['H3']['reading']}")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
