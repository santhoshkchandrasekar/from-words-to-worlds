import csv
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]
R = REPO / 'milestone-3' / 'exp1' / 'Results'
M2 = REPO / 'milestone-2' / 'exp1' / 'Results' / 'm2_detector' / 'prospective' / 'scores.csv'
from collections import defaultdict
sel = {(r['seed_id'], r['caption_idx']): r for r in csv.DictReader(open(R / 'm3_futures/selection.csv'))}
miss = {(r['seed_id'], r['caption_idx'], r['category'], r['word_start']): r['missing'] for r in csv.DictReader(open(M2))}
vq = {(r['seed_id'], r['caption_idx'], r['at'], r['future'], r['category'], r['word_start']): int(r['present_vqa'])
      for r in csv.DictReader(open(R / 'm3_vqa/e2_vqa.csv'))}
acc = defaultdict(lambda: [0, 0, 0, 0, 0])
for r in csv.DictReader(open(R / 'm3_futures/judges.csv')):
    p = (r['seed_id'], r['caption_idx'])
    if sel[p]['group'] != 'failing' or miss.get(p + (r['category'], r['word_start'])) not in ('1', '1.0'):
        continue
    k = p + (r['at'], r['future'], r['category'], r['word_start'])
    a = acc[r['at']]
    fr = float(r['frcnn'] or 0) >= 0.5
    a[0] += 1; a[1] += int(r['present']); a[2] += fr; a[3] += vq.get(k, 0); a[4] += int(r['present']) and not fr
for at in sorted(acc, key=int):
    n, m2, fr, v, oo = acc[at]
    print('step %2s n %d  q M2 rule %.3f  q Faster R-CNN only %.3f  q VQAScore %.3f  OWL-only share of M2 finds %.1f%%' % (at, n, m2 / n, fr / n, v / n, 100 * oo / max(1, m2)))
