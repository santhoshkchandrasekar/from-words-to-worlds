import json, base64, io, os, sys
from PIL import Image

# the futures' pictures (milestone-3/exp1/data/m3_futures on the machine that painted them; not in git),
# or another folder with the same layout given as the first argument
ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                          '..', '..', 'milestone-3', 'exp1', 'data', 'm3_futures')
HERE = os.path.dirname(os.path.abspath(__file__))
items = json.load(open(os.path.join(HERE, "audit_sample.json")))
out = []
for it in items:
    p = f"{ROOT}/s{it['seed_id']}/{it['caption_idx']}/original.png"
    im = Image.open(p).convert("RGB")
    im.thumbnail((512, 512))
    b = io.BytesIO()
    im.save(b, "JPEG", quality=86)
    out.append({"id": it["item"], "thing": it["category"],
                "img": base64.b64encode(b.getvalue()).decode()})
tpl = open(os.path.join(HERE, "page_template.html"), encoding="utf-8").read()
html = tpl.replace("/*ITEMS*/[]", json.dumps(out))
dst = os.path.join(HERE, "audit_labelling_page.html")
open(dst, "w", encoding="utf-8").write(html)
print(len(out), os.path.getsize(dst))
