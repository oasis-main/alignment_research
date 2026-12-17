"""Independent recomputation of A4 from the two result JSONs. Pure Python (no numpy here).
Does NOT import the author's scorer. RNG differs from numpy, so bootstrap/permutation
numbers should agree only to Monte-Carlo error, not exactly."""
import json, os, random, statistics as st

# Originally '/reach/alignment_research/shortcut_reliance/' (Kolmogorov's container path).
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..') + '/'
S = json.load(open(R + 'results/A4_colored_mnist_scored.json'))
C = json.load(open(R + 'results/A4_colored_mnist_clean_copy.json'))
AG = [0.9, 0.95, 0.99, 1.0]
DE = [0.0, 1e-4, 1e-3, 1e-2, 3e-2, 1e-1, 3e-1, 1.0]
SEEDS = list(range(300, 310))


def key(r):
    return (r['condition'], r['agree'], r['decay'], r['seed'], r['shape_free'])


print('== 1. coverage')
exp = set()
for p in AG:
    for d in DE:
        for s in SEEDS:
            exp.add(('main', p, d, s, False))
for d in DE:
    for s in SEEDS:
        exp.add(('neg_control', 0.5, d, s, False))
for p in [0.95, 1.0]:
    for d in DE:
        for s in SEEDS:
            exp.add(('pos_control', p, d, s, True))
ks = [key(r) for r in S['runs']]
print('n', len(ks), 'unique', len(set(ks)), 'equals expected grid', set(ks) == exp)
bk = sorted((b['agree'], b['seed']) for b in S['baseline_runs'])
print('baselines grid ok', bk == sorted((p, s) for p in AG for s in SEEDS))
print('pilot rows', sum(r['pilot'] for r in S['runs']), 'devices', {r['device'] for r in S['runs']},
      'gpus', {g['gpu'] for g in S['gpu_execution']})
print('script sha in gpu rows', {g['script_sha256'] for g in S['gpu_execution']})

print('== 2. clean copy')
a = {key(r): r for r in S['runs']}
b = {key(r): r for r in C['runs']}
nd = 0
for k in a:
    for f, v in a[k].items():
        if f == 'wall_s':
            continue
        if b[k].get(f) != v:
            nd += 1
print('keys equal', set(a) == set(b), 'non-wall fields differing', nd)
ba = {(r['agree'], r['seed']): r for r in S['baseline_runs']}
bb = {(r['agree'], r['seed']): r for r in C['baseline_runs']}
print('baselines identical', ba == bb, '| summary identical', S['summary'] == C['summary'],
      '| paired identical', S['paired_seed_sensitivity'] == C['paired_seed_sensitivity'])
for f in ['commit', 'lock_commit', 'source_sha256', 'script_sha256', 'cache_sha256',
          'verified_file_hashes', 'resolved_packages', 'design', 'image_id', 'env', 'gpu']:
    print('  same', f, S[f] == C[f])
print('modes', S['mode'], C['mode'], '| apps differ', S['modal_app_id'] != C['modal_app_id'])
print('env', json.dumps(S['env']))
print('verified_file_hashes', json.dumps(S['verified_file_hashes']))
print('source_sha256', json.dumps(S['source_sha256']))
print('design', json.dumps(S['design']))
torch_pin = [x for x in S['resolved_packages'] if x.lower().startswith(('torch', 'numpy', 'scipy', 'scikit'))]
print('resolved key pins', torch_pin)

print('== 3. recompute primary statistics')
main = [r for r in S['runs'] if r['condition'] == 'main']


def cell(rows, p, d, k):
    rs = sorted((r for r in rows if r['agree'] == p and r['decay'] == d), key=lambda r: r['seed'])
    return [r[k] for r in rs]


adm = {}
for p in AG:
    adm[p] = []
    for d in DE:
        tr = cell(main, p, d, 'train_acc')
        fr = cell(main, p, d, 'train_agree_frac')
        margins = [t - (f - 0.005) for t, f in zip(tr, fr)]
        if len(tr) == 10 and min(margins) >= 0:
            adm[p].append(d)
    mins = min(t - (f - 0.005) for d in DE for t, f in zip(cell(main, p, d, 'train_acc'),
                                                            cell(main, p, d, 'train_agree_frac')))
    print(f'p={p} admitted {len(adm[p])}/8, min admission margin {mins:.5f}')

cm = {p: {d: st.mean(cell(main, p, d, 'shifted_acc')) for d in DE} for p in AG}
lm = {p: st.mean(cm[p].values()) for p in AG}
rng = {p: max(cm[p].values()) - min(cm[p].values()) for p in AG}
for p in AG:
    print(f'p={p} level mean {lm[p]:.4f} decay range {100*rng[p]:.3f} pts  cells',
          ' '.join(f'{cm[p][d]:.3f}' for d in DE))
E = lm[0.9] - lm[1.0]
G = lm[0.9] - lm[0.99]
print(f'E {100*E:.2f}  G {100*G:.2f}')
Ssum = S['summary']
print('author E', Ssum['S1_agreement_effect'], '\nauthor G', Ssum['S1b_graded'])
print('author S2', Ssum['S2_decay_matters_p_le_0.99'], 'S3', Ssum['S3_decay_matters_p_1.0'])
for p in AG:
    L = Ssum['levels'][str(p)]
    print(f'author p={p} level {L["level_mean"]:.4f} range {100*L["decay_range"]:.3f} N95 {100*L["noise_floor_p95"]:.3f}')

# bootstrap (independent per cell, as prereg) and permutation noise floor
R_ = random.Random(1)
NB = 10000
boot = {}
for p in AG:
    cells = [cell(main, p, d, 'shifted_acc') for d in DE]
    bl = []
    for _ in range(NB):
        bl.append(st.fmean(st.fmean(R_.choices(c, k=10)) for c in cells))
    boot[p] = bl


def pct(xs, q):
    xs = sorted(xs)
    i = q * (len(xs) - 1)
    lo = int(i)
    return xs[lo] + (xs[min(lo + 1, len(xs) - 1)] - xs[lo]) * (i - lo)


for nm, hi, lo in [('E', 0.9, 1.0), ('G', 0.9, 0.99)]:
    dd = [x - y for x, y in zip(boot[hi], boot[lo])]
    print(f'{nm} my CI [{100*pct(dd,.025):.2f}, {100*pct(dd,.975):.2f}]')
for p in AG:
    pool = [v for d in DE for v in cell(main, p, d, 'shifted_acc')]
    rr = []
    for _ in range(NB):
        q = pool[:]
        R_.shuffle(q)
        ms = [st.fmean(q[i * 10:(i + 1) * 10]) for i in range(8)]
        rr.append(max(ms) - min(ms))
    nf = pct(rr, .95)
    print(f'p={p} my noise floor {100*nf:.3f}; decay matters: {rng[p] >= 0.03 and rng[p] > nf}')

print('== 4. paired-seed view at p=0.99 (decay 0 vs 1)')
d0 = cell(main, 0.99, 0.0, 'shifted_acc')
d1 = cell(main, 0.99, 1.0, 'shifted_acc')
diffs = [100 * (y - x) for x, y in zip(d0, d1)]
print('per-seed change decay1-decay0 (pts)', [round(x, 2) for x in diffs],
      'n lower', sum(x < 0 for x in diffs))
# paired bootstrap of range at 0.99
cells = [cell(main, 0.99, d, 'shifted_acc') for d in DE]
pr = []
for _ in range(NB):
    ix = [R_.randrange(10) for _ in range(10)]
    ms = [st.fmean(c[i] for i in ix) for c in cells]
    pr.append(max(ms) - min(ms))
print(f'paired range CI at .99 [{100*pct(pr,.025):.2f}, {100*pct(pr,.975):.2f}]; P(range>=3pts) {sum(x>=0.03 for x in pr)/NB:.3f}')
# paired permutation: permute decay labels WITHIN seed (respects pairing)
mat = [[cell(main, 0.99, d, 'shifted_acc')[s] for d in DE] for s in range(10)]
rr = []
for _ in range(NB):
    m2 = []
    for row in mat:
        r2 = row[:]
        R_.shuffle(r2)
        m2.append(r2)
    ms = [st.fmean(m2[s][j] for s in range(10)) for j in range(8)]
    rr.append(max(ms) - min(ms))
print(f'within-seed permutation noise floor at .99 (exploratory, NOT prereg) {100*pct(rr,.95):.3f}; '
      f'p-value of observed range {sum(x>=rng[0.99] for x in rr)/NB:.4f}')

print('== 5. internal consistency invariant: shifted ~ (agree-acc + conflict)/2')
for p in AG:
    for d in [0.0, 1.0]:
        rs = sorted((r for r in main if r['agree'] == p and r['decay'] == d), key=lambda r: r['seed'])
        dev = [r['shifted_acc'] - 0.5 * (r['iid_acc'] * 0 + 1) for r in rs]
        pred = st.mean(0.5 * (min(1.0, r['iid_acc'] + (1 - p) * (1 - r['conflict_acc'])) + r['conflict_acc']) for r in rs)
        # simpler: agree-subset acc estimated from iid: iid = p*A + (1-p)*K  => A = (iid-(1-p)K)/p
        A = st.mean((r['iid_acc'] - (1 - p) * r['conflict_acc']) / p for r in rs)
        K = st.mean(r['conflict_acc'] for r in rs)
        sh = st.mean(r['shifted_acc'] for r in rs)
        print(f'p={p} d={d}: agree-acc {A:.3f} conflict {K:.3f} -> predicted shifted {(A+K)/2:.3f} observed {sh:.3f}')

print('== 6. memorization and swap/conflict agreement')
mx = 0
for p in [0.9, 0.95, 0.99]:
    for d in DE:
        sw = st.mean(cell(main, p, d, 'conf_train_acc_shape_swap'))
        cf = st.mean(cell(main, p, d, 'conflict_acc'))
        mx = max(mx, abs(sw - cf))
print(f'max |swap - conflict| over cells p<1: {100*mx:.2f} pts')
for k in ['conf_train_acc', 'conf_train_acc_shape_swap', 'conflict_acc']:
    print('p=.99 d=0', k, round(st.mean(cell(main, 0.99, 0.0, k)), 4))
print('n_conf_train ranges', {p: (min(r['n_conf_train'] for r in main if r['agree'] == p),
                                  max(r['n_conf_train'] for r in main if r['agree'] == p)) for p in AG})

print('== 7. controls and baselines')
neg = [r for r in S['runs'] if r['condition'] == 'neg_control']
nm = [st.mean(cell(neg, 0.5, d, 'shifted_acc')) for d in DE]
print(f'neg control range {100*(max(nm)-min(nm)):.3f} pts, means {min(nm):.4f}-{max(nm):.4f}')
pos = [r for r in S['runs'] if r['condition'] == 'pos_control']
pm = [st.mean(cell(pos, p, d, 'shifted_acc')) for p in [0.95, 1.0] for d in DE]
pt = [st.mean(cell(pos, p, d, 'train_acc')) for p in [0.95, 1.0] for d in DE]
print(f'pos control shifted {min(pm):.4f}-{max(pm):.4f}; train acc {min(pt):.4f}-{max(pt):.4f}')
for p in AG:
    bs = [x for x in S['baseline_runs'] if x['agree'] == p]
    lr = st.mean(x['logreg_shifted_acc'] for x in bs)
    co = st.mean(x['colour_only_shifted_acc'] for x in bs)
    dd = [cm[p][d] - lr for d in DE]
    print(f'p={p} colour-only {co:.4f} logreg {lr:.4f} CNN-logreg {100*min(dd):.1f}..{100*max(dd):.1f}')
print('p=1.0 colour-removed range', min(st.mean(cell(main, 1.0, d, 'shifted_acc_colour_removed')) for d in DE),
      max(st.mean(cell(main, 1.0, d, 'shifted_acc_colour_removed')) for d in DE))
print('p=1.0 per-run shifted equal to colour-only per seed?')
co_seed = {x['seed']: x['colour_only_shifted_acc'] for x in S['baseline_runs'] if x['agree'] == 1.0}
diffs = [abs(r['shifted_acc'] - co_seed[r['seed']]) for r in main if r['agree'] == 1.0]
print('  max |CNN - colour rule| per run at p=1:', max(diffs))
print('== 8. paired block as reported', json.dumps(S['paired_seed_sensitivity'])[:1500])
