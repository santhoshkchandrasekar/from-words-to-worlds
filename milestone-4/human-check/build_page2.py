import json, base64, io, os, sys
from PIL import Image
# the futures' pictures (milestone-3/exp1/data/m3_futures on the machine that painted them; not in git),
# or another folder with the same layout given as the first argument
ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                          '..', '..', 'milestone-3', 'exp1', 'data', 'm3_futures')
HERE = os.path.dirname(os.path.abspath(__file__))
items = json.load(open(os.path.join(HERE, "audit2_sample.json")))
out = []
for it in items:
    im = Image.open(f"{ROOT}/s{it['seed_id']}/{it['caption_idx']}/a08_f{it['future']}.png").convert("RGB")
    im.thumbnail((512, 512))
    b = io.BytesIO(); im.save(b, "JPEG", quality=86)
    out.append({"id": it["item"], "thing": it["category"], "img": base64.b64encode(b.getvalue()).decode()})
t = open(os.path.join(HERE, "page_template.html"), encoding="utf-8").read()
for old, new in (("/*ITEMS*/[]", json.dumps(out)),
                 ("<title>Ink-Clock picture check</title>", "<title>Ink-Clock picture check, part 2</title>"),
                 ("<h1>Ink-Clock picture check</h1>", "<h1>Ink-Clock picture check, part 2</h1>"),
                 ("You will see 60 generated pictures", "You will see 40 more generated pictures"),
                 ("It takes about eight minutes.", "It takes about five minutes."),
                 ("All 60 done. Thank you.", "All 40 done. Thank you."),
                 ("inkclock-audit-v1", "inkclock-audit2-v1"),
                 ('"audit_"+S.who', '"audit2_"+S.who')):
    assert old in t, old
    t = t.replace(old, new)
dst = os.path.join(HERE, "audit_labelling_page_part2.html")
open(dst, "w", encoding="utf-8").write(t)
print(len(out), os.path.getsize(dst))
