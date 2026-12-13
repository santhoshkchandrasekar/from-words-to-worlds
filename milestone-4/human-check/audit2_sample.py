"""Part 2 of the human check: are the 'rescued' calls real?
Futures from step 8 (the registered rewind point) of objects the Milestone 2 detectors called
missing in the original. 15 where only OWL-ViT fires (Faster R-CNN under 0.5), 15 where
Faster R-CNN fires, 10 the detectors call still missing (5 VQAScore yes, 5 VQAScore no)."""
import csv, json, random
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]
R = REPO / 'milestone-3' / 'exp1' / 'Results'
M2 = REPO / 'milestone-2' / 'exp1' / 'Results' / 'm2_detector' / 'prospective' / 'scores.csv'
sel = {(r['seed_id'], r['caption_idx']): r for r in csv.DictReader(open(R / 'm3_futures/selection.csv'))}
miss = {(r['seed_id'], r['caption_idx'], r['category'], r['word_start']): r['missing'] for r in csv.DictReader(open(M2))}
vq = {(r['seed_id'], r['caption_idx'], r['at'], r['future'], r['category'], r['word_start']): r
      for r in csv.DictReader(open(R / 'm3_vqa/e2_vqa.csv'))}
flag = {(r['seed_id'], r['caption_idx'], r['at'], r['future']): r['flagged'] for r in csv.DictReader(open(R / 'm3_futures/futures.csv'))}
pool = {'rescue_owl_only': [], 'rescue_frcnn': [], 'absent_vqa_yes': [], 'absent_vqa_no': []}
for r in csv.DictReader(open(R / 'm3_futures/judges.csv')):
    if r['at'] != '8':
        continue
    p = (r['seed_id'], r['caption_idx'])
    k = p + (r['at'], r['future'], r['category'], r['word_start'])
    if sel[p]['group'] != 'failing' or miss.get(p + (r['category'], r['word_start'])) not in ('1', '1.0') or k not in vq:
        continue
    if flag.get(p + (r['at'], r['future'])) == '1':
        continue
    v = vq[k]
    it = dict(seed_id=r['seed_id'], caption_idx=r['caption_idx'], at=8, future=int(r['future']), category=r['category'],
              word_start=r['word_start'], caption=sel[p]['caption'], m2_present=int(r['present']),
              frcnn=float(r['frcnn'] or 0), owl=float(r['owl'] or 0), vqa_present=int(v['present_vqa']), vqa=float(v['vqa']))
    if it['m2_present']:
        s = 'rescue_frcnn' if it['frcnn'] >= 0.5 else 'rescue_owl_only'
    else:
        s = 'absent_vqa_yes' if it['vqa_present'] else 'absent_vqa_no'
    it['stratum'] = s
    pool[s].append(it)
print({k: len(v) for k, v in pool.items()})
rng = random.Random(20261208)
sample = []
for s, n in (('rescue_owl_only', 15), ('rescue_frcnn', 15), ('absent_vqa_yes', 5), ('absent_vqa_no', 5)):
    xs = sorted(pool[s], key=lambda o: (o['seed_id'], int(o['caption_idx']), o['future'], o['category']))
    seen, pick = set(), []
    for o in rng.sample(xs, len(xs)):
        pic = (o['seed_id'], o['caption_idx'])
        if pic in seen or any((q['seed_id'], q['caption_idx']) == pic for q in sample):
            continue
        seen.add(pic); pick.append(o)
        if len(pick) == n:
            break
    sample += pick
rng.shuffle(sample)
for i, o in enumerate(sample):
    o['item'] = 'B%02d' % (i + 1)
json.dump(sample, open(Path(__file__).resolve().parent / 'audit2_sample.json', 'w'), indent=1)
print(len(sample), sum(o['vqa_present'] for o in sample if o['stratum'] == 'rescue_owl_only'), sum(o['vqa_present'] for o in sample if o['stratum'] == 'rescue_frcnn'))
