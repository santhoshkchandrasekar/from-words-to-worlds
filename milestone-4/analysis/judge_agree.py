import csv
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]
R = REPO / 'milestone-3' / 'exp1' / 'Results'
M2 = REPO / 'milestone-2' / 'exp1' / 'Results' / 'm2_detector' / 'prospective' / 'scores.csv'
from collections import Counter
sel = {(r['seed_id'], r['caption_idx']): r for r in csv.DictReader(open(R / 'm3_futures/selection.csv'))}
miss = {(r['seed_id'], r['caption_idx'], r['category'], r['word_start']): r['missing'] for r in csv.DictReader(open(M2))}
vq = {(r['seed_id'], r['caption_idx'], r['at'], r['future'], r['category'], r['word_start']): int(r['present_vqa'])
      for r in csv.DictReader(open(R / 'm3_vqa/e2_vqa.csv'))}
allc, missc, by_at = Counter(), Counter(), {}
owl_only = Counter()
for r in csv.DictReader(open(R / 'm3_futures/judges.csv')):
    k = (r['seed_id'], r['caption_idx'], r['at'], r['future'], r['category'], r['word_start'])
    if k not in vq:
        continue
    pair = (int(r['present']), vq[k])
    allc[pair] += 1
    m = miss.get((r['seed_id'], r['caption_idx'], r['category'], r['word_start']))
    if sel[(r['seed_id'], r['caption_idx'])]['group'] == 'failing' and m in ('1', '1.0'):
        missc[pair] += 1
        by_at.setdefault(r['at'], Counter())[pair] += 1
        if pair[0] == 1:
            fr = float(r['frcnn'] or 0)
            owl_only[('frcnn>=0.5' if fr >= 0.5 else 'owl only', pair[1])] += 1
def show(name, c):
    n = sum(c.values()); agree = c[(1, 1)] + c[(0, 0)]
    print(name, 'n', n, 'agree %.1f%%' % (100 * agree / n), 'M2 yes: VQA agrees %d of %d (%.1f%%)' % (c[(1, 1)], c[(1, 1)] + c[(1, 0)], 100 * c[(1, 1)] / max(1, c[(1, 1)] + c[(1, 0)])),
          'M2 no: VQA says present %d of %d (%.1f%%)' % (c[(0, 1)], c[(0, 1)] + c[(0, 0)], 100 * c[(0, 1)] / max(1, c[(0, 1)] + c[(0, 0)])))
show('all objects, all futures', allc)
show('missing objects, all futures', missc)
for a in sorted(by_at, key=int):
    show(' at step ' + a, by_at[a])
print(dict(owl_only))
