"""Human audit of the two judges: draw the 60 objects to label. Exploratory, written Dec 8, 2026,
before any human label exists. Sample: every missing object (Milestone 2 rule) of the 184 failing
originals that VQAScore calls present, plus seeded random controls where both judges agree."""
import csv, json, random
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]
R = REPO / 'milestone-3' / 'exp1' / 'Results'
M2 = REPO / 'milestone-2' / 'exp1' / 'Results' / 'm2_detector' / 'prospective' / 'scores.csv'

sel = {(r['seed_id'], r['caption_idx']): r for r in csv.DictReader(open(R / 'm3_futures/selection.csv'))}
miss = {}
for r in csv.DictReader(open(M2)):
    miss[(r['seed_id'], r['caption_idx'], r['category'], r['word_start'])] = r['missing']
objs = []
for r in csv.DictReader(open(R / 'm3_vqa/e2_vqa.csv')):
    if r['at'] != '':
        continue
    p = (r['seed_id'], r['caption_idx'])
    if sel[p]['group'] != 'failing':
        continue
    m = miss[(r['seed_id'], r['caption_idx'], r['category'], r['word_start'])]
    if m not in ('0', '1', '0.0', '1.0'):
        continue
    objs.append(dict(seed_id=r['seed_id'], caption_idx=r['caption_idx'], category=r['category'], word_start=r['word_start'],
                     caption=sel[p]['caption'], m2_present=1 - int(float(m)), vqa_present=int(r['present_vqa']), vqa=float(r['vqa'])))
n = len(objs)
dis = [o for o in objs if o['m2_present'] == 0 and o['vqa_present'] == 1]
both_no = [o for o in objs if o['m2_present'] == 0 and o['vqa_present'] == 0]
both_yes = [o for o in objs if o['m2_present'] == 1 and o['vqa_present'] == 1]
other = [o for o in objs if o['m2_present'] == 1 and o['vqa_present'] == 0]
print('objects', n, 'missing', sum(1 - o['m2_present'] for o in objs), 'M2 no/VQA yes', len(dis), 'both no', len(both_no), 'both yes', len(both_yes), 'M2 yes/VQA no', len(other))
rng = random.Random(20261208)
k = (60 - len(dis)) // 2
sample = [dict(o, stratum='disagree') for o in dis] + [dict(o, stratum='both_absent') for o in rng.sample(both_no, k)] \
    + [dict(o, stratum='both_present') for o in rng.sample(both_yes, 60 - len(dis) - k)]
rng.shuffle(sample)
for i, o in enumerate(sample):
    o['item'] = 'A%02d' % (i + 1)
json.dump(sample, open(Path(__file__).resolve().parent / 'audit_sample.json', 'w'), indent=1)
print(len(sample), 'items;', len({(o['seed_id'], o['caption_idx']) for o in sample}), 'pictures')
