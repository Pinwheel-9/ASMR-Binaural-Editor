"""수정 항목 회귀 검사. python test_fixes.py <프로그램 폴더>"""
import sys, subprocess, tempfile
from pathlib import Path
import numpy as np
sys.path.append(sys.argv[1]); import build, detect
SR, F = build.SR, build.F; P = dict(build.D, pair_window=3, pair_stay=3)
rng = np.random.default_rng(1); ok = True
def noise(s, L=0.1, R=0.001):
    a = rng.standard_normal((int(s*SR), 2)).astype(np.float32); a[:, 0] *= L; a[:, 1] *= R; return a
def check(name, cond, info=''):
    global ok; ok &= bool(cond); print(('통과' if cond else '실패'), name, info)

a = np.vstack([noise(5), np.zeros((SR*6, 2), np.float32), noise(5)]); log = []
b = build.squeeze(a, P, 100.0, log)
gap = [(j-i)*0.05 for i, j in detect.runs(build.frames(b).max(1) < -50)]
check('긴 무음 → 0.5초', len(gap) == 1 and abs(gap[0]-0.5) <= 0.05, f'{gap}')
check('무음 목록이 원본 시각', len(log) == 1 and 105 < log[0][0] < 106, f'{log}')

x = noise(40); piece = dict(audio=x, side='L', t=0.0, uid=object(), cuts=[])
q = [dict(piece, audio=x[s:e], s0=s, e0=e) for s, e in ((0, 10*SR), (10*SR, 25*SR), (25*SR, 40*SR))]
y, at = build.stitch(q, P)
check('이어져 있던 구절은 그대로', len(y) == len(x) and np.array_equal(y, x), f'{len(x)-len(y)}샘플 차이')
check('구절 결과 위치', [round(v) for v in at] == [0, 10, 25], f'{at}')
y2, at2 = build.stitch([q[2], q[0]], P)
check('떨어진 구절은 설정한 만큼 겹침', len(y2) == 25*SR - int(P['xfade_s']*SR), f'{len(y2)/SR:.2f}s')

# 양쪽 이음새가 겹치지 않게
def ph(side, n, seed):
    out = []
    for i in range(n):
        v = noise(12, 0.1, 0.001) if side == 'L' else noise(12, 0.001, 0.1)
        out.append(dict(audio=v, side=side, t=i*20.0, uid=object(), s0=0, e0=len(v), f=(-20.0, 2.0)))
    return out
L, R = ph('L', 12, 1), ph('R', 12, 2)
tl, tr, _, _ = build.pair_near(L, R, P)
sl, sr = [], []; build.stitch(tl, P, sl); build.stitch(tr, P, sr)
check('pair_near 내용 보존', len(tl) == 12 and len(tr) == 12)

# 좌우 균형: 옮길 만한 짧은 장면이 없어도 크게 잘리지 않아야 함
def scene(side, secs, t):
    parts = []
    for i in range(int(secs//15)):
        parts += [noise(14.6, *((0.1, 0.001) if side == 'L' else (0.001, 0.1))), noise(0.4, 0.0002, 0.0002)]
    v = np.vstack(parts); return dict(audio=v, side=side, t=t, uid=object(), cuts=[])
pieces = [scene('L', 300, 0), scene('R', 120, 300)]
before = sum(len(p['audio']) for p in pieces)
moved = build.balance(pieces)
tot = {s: sum(len(p['audio']) for p in pieces if p['side'] == s)/SR for s in 'LR'}
check('긴 장면뿐일 때도 좌우 길이 맞춤', abs(tot['L']-tot['R']) <= 30, f"L {tot['L']:.0f}s / R {tot['R']:.0f}s, {moved}")
check('옮겨도 내용 손실 없음', sum(len(p['audio']) for p in pieces) == before)
check('옮긴 뒤 좌우가 맞게 바뀜', all((build.frames(p['audio'])[:, 0].mean() > build.frames(p['audio'])[:, 1].mean()) == (p['side'] == 'L') for p in pieces))

# 이음새 겹침 회피가 실제로 효과가 있는지
def seams_near(g):
    total = 0
    for seed in range(8):
        r = np.random.default_rng(seed)
        def ph2(side):
            out = []
            for i in range(20):
                v = noise(int(r.integers(8, 21)), *((0.1, 0.001) if side == 'L' else (0.001, 0.1)))
                out.append(dict(audio=v, side=side, t=i*20.0, uid=object(), s0=0, e0=len(v), f=(-20.0, 2.0)))
            return out
        tl, tr, _, _ = build.pair_near(ph2('L'), ph2('R'), dict(P, seam_guard_s=g))
        a, b = [], []; build.stitch(tl, P, a); build.stitch(tr, P, b)
        total += sum(1 for v in a if any(abs(v-w) < 3*SR for w in b))
    return total
off, on = seams_near(0), seams_near(3.0)
check('이음새 겹침 회피', on < off, f'끔 {off}곳 → 켬 {on}곳')

# 가운데 소리 지우기
one = noise(20, 0.1, 0.0005); two = noise(20, 0.1, 0.1); x = np.vstack([one, two, one])
c = build.center_spans(x, P)
check('가운데 구간 찾기', len(c) == 1 and abs(c[0][0]-20) <= 1 and abs(c[0][1]-40) <= 1, f'{[(round(a,1), round(b,1)) for a,b in c]}')

# 가운데라도 좌우가 따로 나는 소리(손 + 핥기)는 살리고, 한 소리(뇌 핥기·키스)만 지움
mono = noise(20, 0.1, 0.1); mono[:, 1] = mono[:, 0]
x = np.vstack([noise(20, 0.1, 0.1), mono, noise(20, 0.1, 0.1)])
single, both = build.split_center(x, [(0.0, 60.0)], build.D)
keep_ = build.subtract([(0.0, 60.0)], build.subtract([(0.0, 60.0)], both))
check('좌우 따로인 가운데는 살림', len(both) == 2 and sum(e-s for s, e in both) >= 37, f'{both}')
check('한 소리 가운데는 잇기로 살아나지 않음', all(e <= 21 or s >= 39 for s, e in both), f'{keep_}')

# 미미후: 끊지 않고, 반대쪽 핥기는 계속, 좌우 번갈아
Q = dict(build.D, blow_after_s=0)
L2, R2, sp, _ = build.place_blows(noise(120, 0.1, 0.0), noise(120, 0.0, 0.1), [(10.0, noise(16, 0.2, 0.0)), (11.0, noise(6, 0.2, 0.0))], [(0.0, 120*SR)], Q)
check('미미후 길이 유지·좌우 번갈아', [(round((e-s)/SR), k) for s, e, k, _ in sp] == [(16, 0), (6, 1)])
check('간격 7~13초', 7 <= (sp[1][0]-sp[0][1])/SR <= 13)
o = [L2, R2]
check('미미후 중 반대쪽 핥기 계속', all(np.abs(o[1-k][s:e]).max() > 0.01 for s, e, k, _ in sp))
R3 = 3*SR
check('미미후 앞에서 핥기가 서서히 빠짐', all(np.abs(o[k][s-SR//100:s]).max() < 0.01 and np.abs(o[k][s-4*SR:s-3*SR]).max() > 0.01 for s, e, k, _ in sp))
check('미미후 끝나고 3초 뒤 핥기', all(np.abs(o[k][e:e+R3]).max() == 0 and np.abs(o[k][e+R3+SR:e+R3+2*SR]).max() > 0 for s, e, k, _ in sp))

A = dict(build.D)
base = lambda: (noise(300, 0.1, 0.0), noise(300, 0.0, 0.1), [(10.0, noise(5, 0.2, 0.0))], [(0.0, 300*SR)], A)
check('긴 핥기가 없으면 미미후 버림', not build.place_blows(*base(), [(0, 0, 100)])[2])
sp2 = build.place_blows(*base(), [(1, 0, 150)])[2]
check('긴 핥기 끝에 그쪽부터', [(round(s/SR), k) for s, e, k, _ in sp2] == [(150, 1)])

g_ = dict(audio=noise(150, 0.1, 0.0), side='L', t=0.0, cuts=[], uid=object(), long=True)
check('긴 핥기는 구절로 안 나눔', len(build.phrases(g_)) == 1)
sp3 = build.place_blows(noise(300, 0.1, 0.0), noise(300, 0.0, 0.1), [(i, noise(5, 0.2, 0.0)) for i in (1.0, 2.0, 3.0)], [(0.0, 300*SR)], dict(A, blow_per_spot=2), [(1, 0, 150)])[2]
check('한 자리 최대 개수', len(sp3) == 2)

# 리미터
a = noise(3, 0.05, 0.05); a[SR:SR+200] = 0.99; a[2*SR:2*SR+50, 0] = -0.9
b, ev, red = build.limiter(a.copy(), 0.708)
check('리미터 상한', np.abs(b).max() <= 0.708 + 1e-6 and len(ev) == 2, f'{len(ev)}곳 {red:.1f}dB')
check('리미터가 다른 곳은 안 건드림', np.array_equal(a[:SR-500], b[:SR-500]))

# 조각 경계
with tempfile.TemporaryDirectory() as t:
    t = Path(t); x = (rng.standard_normal((SR*6, 2))*0.1).astype(np.float32)
    subprocess.run(['ffmpeg','-v','error','-f','f32le','-ar','48000','-ac','2','-i','-','-c:a','aac','-b:a','320k',str(t/'all.m4a')], input=x.tobytes(), check=True)
    subprocess.run(['ffmpeg','-v','error','-i',str(t/'all.m4a'),'-c','copy','-f','segment','-segment_time','2','-reset_timestamps','1',str(t/"it's_%03d.m4a")], check=True)
    parts = sorted(t.glob("it*.m4a")); build.decode_raw(parts, t/'j.f32'); build.decode_raw([t/'all.m4a'], t/'w.f32')
    j = np.fromfile(t/'j.f32', np.float32).reshape(-1, 2); w = np.fromfile(t/'w.f32', np.float32).reshape(-1, 2)
    n = min(len(j), len(w)) - SR
    offs = min(range(-3000, 3001, 8), key=lambda o: float(np.abs(j[SR+o:2*SR*2+o]-w[SR:2*SR*2]).mean()))
    d = np.abs(j[SR+offs:n+offs] - w[SR:n]).max()
    check('나눈 AAC를 이어 풀면 통째로 푼 것과 같음(따옴표 파일명 포함)', d < 1e-4, f'조각 {len(parts)}개, 최대 차이 {d:.1e}, 위치차 {offs}')
# 개선60: 귀 직접 지정 · 귀 판정
import ear, ear_ranges
got = ear_ranges.parse(['시작 ~ 2분 35초 R', '2:35-5:00 왼쪽', '13분 31초 ~ 끝까지 오른쪽', '5:00-5:05 둘 다'])
check('귀 지정 읽기', got == [(0, 155, 'R'), (155, 300, 'L'), (811, ear_ranges.END, 'R'), (300, 305, 'B')], f'{got}')
try: ear_ranges.parse(['2:00 R']); bad = False
except ValueError: bad = True
check('잘못 적은 귀 지정은 알림', bad)
xe = noise(60, 0.01, 0.01); Pe = dict(build.D, wave_on=False)
r = build.choose_ears(xe, [(0.0, 30.0, 'L')], Path('x.vec.npy'), [(10, 20, 'R'), (40, 43, 'R')], Pe)
check('직접 지정이 귀를 바꾸고 짧아도 남김', r == [(0, 10, 'L'), (10, 20, 'R'), (20, 30, 'L'), (40, 43, 'R')], f'{r}')
check('지정이 없으면 그대로', build.choose_ears(xe, [(0.0, 30.0, 'L')], Path('x.vec.npy'), [], Pe) == [(0.0, 30.0, 'L')])
Xe = rng.standard_normal((60, 8)); ye = (Xe[:, 0] > 0).astype(float); m = ear.fit(Xe, ye, np.ones(60))
check('좌우를 바꾸면 판정도 반대', np.allclose(ear.proba(m, Xe) + ear.proba(m, -Xe), 1))
# 프리셋: 장면 고르기 · 같이 쉬기
def beats(side, secs, gap, amp, t):              # gap 초마다 한 번씩 소리
    v = noise(secs, amp*0.02, amp*0.02)
    for i in range(0, len(v) - SR//50, int(gap*SR)): v[i:i+SR//50] += noise(0.02, amp, amp)
    v[:, 1 if side == 'L' else 0] *= 0.01
    return dict(audio=v, side=side, t=t, uid=object(), cuts=[])
pool = [beats(k, 40, g, a, i*40.0) for k in 'LR' for i, (g, a) in enumerate(((0.8, 0.03), (0.2, 0.3), (0.8, 0.03), (0.2, 0.3)))]
calm = build.pick_regions(pool, dict(build.D, rate_max=2.5)); hot = build.pick_regions(pool, dict(build.D, rate_min=4))
rate = lambda s: np.mean([np.nanmean(build.tempo(p)) for p in s])
check('느리게 핥는 곳만 고르기', len(calm) == 4 and rate(calm) < 2, f'{len(calm)}개 {rate(calm):.1f}/초')
check('빠르게 핥는 곳만 고르기', len(hot) == 4 and rate(hot) > 4, f'{len(hot)}개 {rate(hot):.1f}/초')
check('좌우 비슷하게 남김', abs(sum(len(p['audio']) for p in calm if p['side'] == 'L') - sum(len(p['audio']) for p in calm if p['side'] == 'R')) <= 16*SR)
check('속도는 바꾸지 않음', all(np.array_equal(q['audio'], next(p for p in pool if p['uid'] is q['uid'])['audio'][q['base']:q['base']+len(q['audio'])]) for q in calm))
every = build.pick_regions(pool, dict(build.D))
check('설정이 0이면 버리는 것 없음', sum(len(p['audio']) for p in every) == sum(len(p['audio']) for p in pool))
every = [dict(p, base=0) for p in every]
def seq(k):
    return [dict(p, s0=p['base'], e0=p['base'] + len(p['audio']), t_end=p['t'] + len(p['audio'])/SR)
            for p in every if p['side'] == k]
mix, placed_, sp = build.arrange_rests(seq('L'), seq('R'), [], [(5.0, noise(5, 0.2, 0.0))],
                                       dict(build.D, rest_s=3, scene_s=20, blow_gap_min_s=20, blow_gap_max_s=20))
still = [(j-i)*0.05 for i, j in detect.runs(np.abs(mix[:len(mix)//F*F]).reshape(-1, F, 2).max((1, 2)) == 0)]
check('양쪽이 같이 쉼', len([s for s in still if s >= 1.4]) >= 3, f'{[round(s, 1) for s in still if s >= 1]}')
check('미미후는 쉬는 자리에', len(sp) == 1 and np.abs(mix[sp[0][0]:sp[0][1], 0]).max() > 0 and np.abs(mix[sp[0][0]:sp[0][1], 1]).max() < 0.02)
# 귀마다 따로: 한쪽만 쉬고 반대쪽은 이어짐
def scene(side, t, s):
    v = noise(s, 0.1, 0.0) if side == 'L' else noise(s, 0.0, 0.1)
    return dict(audio=v, side=side, t=float(t), t_end=float(t + s), uid=object(), s0=0, e0=len(v))
Q = dict(build.D, ear_rest_s=2, scene_fade_s=4, keep_order=True)
tl = [scene('L', 0, 60), scene('L', 100, 60)]; tr = [scene('R', 10, 25), scene('R', 50, 25), scene('R', 90, 25), scene('R', 130, 30)]
mix, placed_, sp = build.arrange_ears(tl, tr, [], Q, even=False)
on = build.frames(mix) > -50
quiet_ = lambda m: [(i*0.05, j*0.05) for i, j in detect.runs(m) if (j - i)*0.05 >= 1]
check('한쪽 귀만 쉼', len(quiet_(~on[:, 1])) >= 2 and len(quiet_(~on[:, 0])) >= 1 and not quiet_(~on[:, 0] & ~on[:, 1]),
      f'R {quiet_(~on[:, 1])}')
first = [r for r in placed_ if r[0] == 'R']
check('쉬는 시간 뒤 다음 장면', abs(first[1][2] - (first[0][2] + first[0][3]) - 2) < 0.6, f'{first[1][2] - first[0][3]:.1f}초')
env = build.frames(mix)[:, 1]; at = int((first[0][2] + first[0][3])/0.05)
check('장면 끝이 천천히 작아짐', env[at-60] - env[at-20] > 4 and env[at-20] - env[at-6] > 4, f'{env[at-60]:.0f} {env[at-20]:.0f} {env[at-6]:.0f}dB')
mix2, _, sp2 = build.arrange_ears(tl, tr, [(5.0, noise(5, 0.2, 0.0))], dict(Q, blow_gap_min_s=20, blow_gap_max_s=20), even=False)
check('미미후는 쉬는 귀에', len(sp2) == 1, f'{len(sp2)}개')
# 핥기 사이의 조용한 곳은 남기고, 소리가 있는 곳은 그대로 뺌
y = np.vstack([noise(10), noise(5, 0.0005, 0.0005), noise(10), noise(5, 0.2, 0.2), noise(10)])
got = build.keep_quiet_gaps(y, [(0.0, 10.0, 'L'), (15.0, 25.0, 'L'), (30.0, 40.0, 'L')], build.D)
check('조용한 틈만 남김', got == [(0.0, 25.0, 'L'), (30.0, 40.0, 'L')], f'{got}')
v = np.array([2, 2, 2, 2, np.nan, np.nan, np.nan, np.nan, np.nan, 2, 2, 2, 2.0])
check('조용한 곳이 있어도 구간이 안 끊김', build.regions(v, 0, 3, quiet=True) == [(0, 13)] and len(build.regions(v, 0, 3, least=4)) == 2)

# 조용한 틈에서 자르기: 2초 핥고 0.3초 쉼이 반복되는 소리
def licks(secs, ch=0, every=2.3, hole=0.3, seed=5):
    a = np.random.default_rng(seed).standard_normal((int(secs*SR), 2)).astype(np.float32)*0.0003
    n = len(a); t = 0.0
    while t < secs:
        i, j = int(t*SR), min(n, int((t + every - hole)*SR)); a[i:j, ch] *= 300; t += every
    return a
def in_gap(a, p, ch=0):
    return 20*np.log10(np.sqrt((a[max(0, p-600):p+600, ch]**2).mean()) + 1e-9) < -40
Q = dict(P, quiet_edges=True, quiet_edge_db=15, quiet_edge_max_s=5, min_lick_s=5, quiet_in_max_s=0)
x = licks(60); i, j = int(10.5*SR), int(40.7*SR)
got, ears_ = build.quiet_edges(x, [(i, j, False)], {(i, j): 'L'}, [], Q)
check('조각 앞뒤를 틈에 맞춤', len(got) == 1 and all(in_gap(x, p) for p in got[0][:2]), f'{[v/SR for v in got[0][:2]]}')
solid = licks(60, every=1000, hole=0); lost = []
got, _ = build.quiet_edges(solid, [(i, j, False)], {(i, j): 'L'}, [(9.0, 10.4), (41.0, 45.0)], Q, dropped=lost)
check('틈이 없으면 자르지 않고 뺌', not got and len(lost) == 1)
got, _ = build.quiet_edges(solid, [(i, j, False)], {(i, j): 'L'}, [(9.0, 10.4), (41.0, 45.0)], Q, keep=[(20.0, 21.0)])
check('직접 남기라고 한 곳은 빼지 않음', len(got) == 1)
far = licks(60); far[int(8*SR):int(30*SR), 0] = licks(22, every=1000, hole=0)[:, 0]     # 시작 뒤 19초 동안 틈 없음
got, _ = build.quiet_edges(far, [(int(11*SR), int(50*SR), False)], {(int(11*SR), int(50*SR)): 'L'}, [], Q)
check('5초 안에 틈이 없으면 더 찾음', len(got) == 1 and in_gap(far, got[0][0]) and in_gap(far, got[0][1]), f'{[v/SR for v in got[0][:2]]}')
Q5 = dict(Q, quiet_in_max_s=5)
s0, e0 = int(16*SR), int(50*SR)      # 바깥 5초 안에도 틈이 없는 시작점
got, _ = build.quiet_edges(far, [(s0, e0, False)], {(s0, e0): 'L'}, [], Q5)
check('안쪽 5초 안에 틈이 없으면 그 안에서 자름', len(got) == 1 and s0 <= got[0][0] <= s0 + 5*SR and e0 - got[0][1] <= 5*SR, f'{[v/SR for v in got[0][:2]]}')
lost = []
got, _ = build.quiet_edges(solid, [(i, j, False)], {(i, j): 'L'}, [(9.0, 10.4), (41.0, 45.0)], Q5, dropped=lost)
check('틈이 아예 없어도 5초 넘게 자르지 않음', len(got) == 1 and not lost and got[0][0] - i <= 5*SR and j - got[0][1] <= 5*SR)
ps = licks(100)
sc = build.cut_scenes(dict(audio=ps, side='L', t=0.0, cuts=[]), P=Q)
check('장면 나누기도 틈에서', len(sc) > 3 and all(in_gap(ps, v['base']) for v in sc[1:]) and sum(len(v['audio']) for v in sc) == len(ps))
tempo_ = build.tempo
build.tempo = lambda p: np.where((np.arange(100) % 30) < 16, 2.0, 6.0).astype(float)
rg = build.pick_regions([dict(audio=ps, side='L', t=0.0, cuts=[], uid=object())], dict(Q, rate_min=0, rate_max=3))
build.tempo = tempo_
spans_ = [(q['base'], q['base'] + len(q['audio'])) for q in rg]
check('빠르기로 골라도 틈에서', rg and all(in_gap(ps, p) for s, e in spans_ for p in (s, e) if 0 < p < len(ps)), f'{[(s/SR, e/SR) for s, e in spans_]}')
check('겹치게 고르지 않음', all(a_[1] <= b_[0] for a_, b_ in zip(spans_, spans_[1:])))
def sc_(secs, ch, t): return dict(audio=licks(secs, ch), side='LR'[ch], t=t, t_end=t + secs, cuts=[], uid=object(), s0=0, e0=int(secs*SR))
tl, tr = [sc_(20, 0, 0)], [sc_(20, 1, 30), sc_(33, 1, 80)]
mix, rows_, _ = build.arrange_ears(tl, tr, [], dict(Q, lick_only=False, ear_rest_s=1.5, scene_fade_s=1.0, keep_order=True), even=False)
last = np.nonzero(np.abs(mix[:, 1]) > 0.02)[0][-1]
check('끝 길이를 맞출 때도 틈에서', last < len(mix) - SR//20, f'오른쪽 마지막 소리 {last/SR:.2f} / 전체 {len(mix)/SR:.2f}')

# v1.2.8: 최소 길이는 실제로 핥는 시간(톡톡거림)으로 잼
def clicky(secs, ch=0):
    a = np.random.default_rng(7).standard_normal((int(secs*SR), 2)).astype(np.float32)*0.0003
    for i in range(0, len(a) - 400, int(0.15*SR)): a[i:i+400, ch] *= 500
    return a
hush_ = np.random.default_rng(8).standard_normal((2*SR, 2)).astype(np.float32)*0.0003
breath = np.random.default_rng(9).standard_normal((8*SR, 2)).astype(np.float32)*0.05
t1, t2, t3 = (build.lick_time(v, 'L', P) for v in (clicky(10), np.vstack([clicky(2), hush_, clicky(4)]), breath))
check('이어 핥으면 전체가 핥는 시간', t1 > 9, f'{t1:.1f}초')
check('2초 핥고 2초 쉬고 4초 핥으면 쉼은 뺌', 5 < t2 < 7, f'{t2:.1f}초')
check('숨소리만 있으면 0초', t3 < 1, f'{t3:.1f}초')
def cs_(secs, ch, t): return dict(sc_(secs, ch, t), audio=clicky(secs, ch))
mix, rows_, _ = build.arrange_ears([cs_(20, 0, 0)], [cs_(16, 1, 30), cs_(20, 1, 80)], [], dict(Q, ear_rest_s=1.5, scene_fade_s=1.0, keep_order=True), even=False)
check('끝에서 조금만 남는 장면은 뺌', np.abs(mix[int(16.5*SR):, 1]).max() < 0.02 and len([r for r in rows_ if r[0] == 'R']) == 1, f'{len(rows_)}행')


# v1.0.3: 모자란 쪽 다시 쓰기 · 원본 번갈아 · 좌우 바꿈 · 뇌 핥기
P3 = dict(build.D, pair_window=3, pair_stay=3)
def pc(side, secs, t):
    v = noise(secs, *((0.1, 0.001) if side == 'L' else (0.001, 0.1)))
    return dict(audio=v, side=side, t=t, uid=object(), cuts=[])
S = [[pc('L', 30, 0), pc('L', 30, 40)], [pc('R', 12, 80)]]
build.fill_short(S, P3)
lap = max(float(P3['xfade_s']), float(P3['fill_xfade_s']))        # 겹쳐 이으며 줄어드는 길이까지 셈
tot = [sum(len(p['audio'])/SR - (lap if p.get('loop') else 0) for p in v) for v in S]
check('짧은 쪽을 긴 쪽 길이에 맞춤', abs(tot[0] - tot[1]) <= 8, f'{tot}')
j_ = build.join_scenes([dict(audio=p['audio'], t=p['t'], flip=False, members=[(p, 0.0)]) for p in S[1]], dict(P3, xfade_s=0.3, fill_xfade_s=2))
check('이어 붙인 뒤에도 길이가 맞음', abs(len(j_['audio'])/SR - tot[0]) <= 8, f"{len(j_['audio'])/SR:.1f}s / {tot[0]:.1f}s")
check('다시 쓴 조각은 같은 귀', all(p['side'] == 'R' for p in S[1]))
P4 = dict(P3, min_scene_s=15, ear_rest_s=1.5, scene_fade_s=2, blow_after_s=0, blow_first_s=0, keep_order=True)
blows = [(5.0, noise(3, 0.2, 0.002))]
mix, placed, spots = build.alternate_original([pc('L', 60, 0)], [pc('R', 60, 70)], P4, blows)
check('원본 번갈아에 미미후가 들어감', len(spots) == 1, f'{len(spots)}')
check('원본 번갈아에 쉬는 시간이 들어감', len(mix) > 123*SR, f'{len(mix)/SR:.1f}s')
m = noise(30, 0.1, 0.001); w = m.copy()
build.swap_sides(w, 1, 2); c = len(w)//2
check('바꾸는 지점에서 작아짐', np.abs(w[c-10:c+10]).max() < 0.02)
check('바꾼 뒤 좌우가 뒤바뀜', np.array_equal(w[c+3*SR:], m[c+3*SR:, ::-1]))
w = m.copy(); P5 = dict(P3, brain_on=True, brain_move_s=5, brain_hold_s=0)
build.brain_lick(w, P5)
at = lambda s: build.detect.db(w[int(s*SR):int((s+0.2)*SR)])
check('뇌 핥기: 처음은 왼쪽', at(0)[0] - at(0)[1] > 20)
check('뇌 핥기: 가운데를 지남', abs(at(2.4)[0] - at(2.4)[1]) < 2)
check('뇌 핥기: 반대쪽 귀에 닿음', at(4.9)[1] - at(4.9)[0] > 20)
w = m.copy(); build.brain_lick(w, dict(P5, brain_width=50))
check('폭 50%면 가운데까지 갔다가 돌아옴', abs(at(2.4)[0] - at(2.4)[1]) < 2 and at(4.9)[0] - at(4.9)[1] > 20)
def fs_(secs, t, **k):
    v = noise(secs, 0.1, 0.001); return dict(audio=v, t=float(t), flip=False, members=[(dict(audio=v, side='L', **k), 0.0)])
for f_ in (2, 4):
    j_ = build.join_scenes([fs_(20, 0), fs_(20, 100, loop=True)], dict(P3, xfade_s=0.3, fill_xfade_s=f_))
    check(f'장면을 이을 때도 다시 쓴 조각은 {f_}초 겹침', abs(len(j_['audio'])/SR - (40 - f_)) < 0.05, f"{len(j_['audio'])/SR:.2f}s")
j_ = build.join_scenes([fs_(20, 0), fs_(20, 100)], dict(P3, xfade_s=0.3, fill_xfade_s=2))
check('다시 쓰지 않은 장면은 그대로', abs(len(j_['audio'])/SR - 39.7) < 0.05, f"{len(j_['audio'])/SR:.2f}s")
def end_left(fill, lim=5):              # 긴 쪽에 틈이 앞부분에만 있을 때, 왼쪽 마지막 소리가 끝에서 몇 초 앞인지
    a_ = pc('L', 100, 0); a_['audio'][20*SR:22*SR] = 0
    P5 = dict(P3, quiet_edges=True, quiet_in_max_s=lim, fill_short=fill, keep_order=True, ear_rest_s=1.5, min_scene_s=0, scene_fade_s=2)
    m_, _, _ = build.arrange_ears([a_], [pc('R', 60, 200)], [], P5, even=False)
    on_ = np.nonzero(np.abs(m_[:, 0]) > 0.02)[0]
    return (len(m_) - on_[-1])/SR
check('채우기를 켜면 끝에서 멀리 되돌아가 자르지 않음', end_left(True) < 5, f'{end_left(True):.1f}s')
check('채우기를 꺼도 끝에서 멀리 되돌아가 자르지 않음', end_left(False) < 5, f'{end_left(False):.1f}s')
check('틈 찾는 한도 0이면 예전처럼 틈까지 되돌아감', end_left(False, 0) > 30, f'{end_left(False, 0):.1f}s')
def last_wait(second):           # 오른쪽이 다 나간 뒤 왼쪽 마지막 장면: 왼쪽 장면 사이가 몇 초 비는지
    P6 = dict(P3, keep_order=True, ear_rest_s=1.5, scene_fade_s=5, min_scene_s=0, seam_guard_s=15, lick_only=False, rest_jitter_s=0)
    q = lambda side, secs, t: dict(pc(side, secs, t), t_end=t + secs)
    m_, rows6, _ = build.arrange_ears([q('L', 100, 0), q('L', second, 300)], [q('R', 80, 500), q('R', 130, 700)], [], P6, even=False)
    on6 = [s for e, q, s, d in rows6 if e == 'L']
    return on6[1] - 100.0
for sec_, what in ((105, '끝이 오른쪽 끝보다 조금 앞'), (120, '끝이 잘려 나감')):
    check(f'들리지 않는 끝 때문에 마지막 장면을 늦추지 않음({what})', last_wait(sec_) <= 1.6, f'{last_wait(sec_):.1f}s')
def mid_wait(cap):               # 곡 중간: 간격을 맞추려면 8초 넘게 늦춰야 할 때 왼쪽이 가장 길게 비는 시간
    P7 = dict(P3, keep_order=True, ear_rest_s=1.5, scene_fade_s=5, min_scene_s=0, seam_guard_s=15, lick_only=False, rest_jitter_s=0)
    if cap is not None: P7['guard_wait_s'] = cap
    q = lambda side, secs, t: dict(pc(side, secs, t), t_end=t + secs)
    _, rows7, _ = build.arrange_ears([q('L', 60, 0), q('L', 95, 200), q('L', 50, 400)], [q('R', 150, 600), q('R', 200, 900)], [], P7, even=False)
    l = sorted((s, s + d) for e, _, s, d in rows7 if e == 'L')
    return max(b[0] - a[1] for a, b in zip(l, l[1:]))
check('곡 중간에서도 한쪽 귀를 오래 비우지 않음', mid_wait(None) <= 4.5, f'{mid_wait(None):.1f}s')
check('(대조) 한도를 13초로 두면 예전처럼 길게 빔', mid_wait(13) > 8, f'{mid_wait(13):.1f}s')
def tp(side, secs, t):            # 원본 시각까지 있는 시험 조각
    d = pc(side, secs, t); d.update(t_end=t + secs, s0=0, e0=len(d['audio'])); return d
g8 = build.split_scenes([tp('L', 100, 50)], 2)
a8, b8 = g8[0][0], g8[1][0]
check('장면을 나눈 조각의 원본 끝 시각·범위', abs(a8['t_end'] - b8['t']) < 0.1 and abs(b8['t_end'] - 150) < 0.1 and a8['e0'] == b8['s0'], f"{a8['t_end']:.1f} / {b8['t']:.1f}")
P9 = dict(P3, fill_short=True, rest_s=3, scene_s=25, min_scene_s=0, rest_jitter_s=0)
S9 = [[tp('L', 25, t) for t in (100, 200, 300, 400, 500, 600)], [tp('R', 25, t) for t in (0, 350)]]
build.fill_short(S9, P9)
_, rows9, _ = build.arrange_rests(S9[0], S9[1], [], [], P9)
order9 = [q['t'] for side, q, at, n in sorted(rows9, key=lambda r: r[2]) if side == 'L']
check('채우기 + 양쪽이 같이 쉬기: 긴 쪽 순서가 섞이지 않음', order9 == sorted(order9), f'{[int(v) for v in order9]}')
S10 = [[tp('L', 300, 0)], [tp('R', 46, 500)]]
build.fill_short(S10, dict(P3, fill_short=True))
starts10 = [round(q['t'] - 500) for q in S10[1][1:]]
check('같은 조각을 다시 쓸 때 시작 위치를 바꿈', len(set(starts10)) >= 3, f'{starts10}')
def op(side, secs, t):            # 원본 소리 모드 시험 조각
    d = tp(side, secs, t); d['base'] = int(t*SR); d['s0'] = d['base']; d['e0'] = d['s0'] + len(d['audio']); return d
seq11 = [op('L', 60, t) for t in (0, 100, 200, 300, 400)] + [op('R', 30, 500)]
u11, moved11 = build.mirror_balance(seq11, P3)
tot11 = {s: sum(len(q['audio']) for q in u11 if q['side'] == s)/SR for s in 'LR'}
check('원본 소리: 반대쪽으로 뒤집어 분량 맞춤', abs(tot11['L'] - tot11['R']) <= 20, f"{tot11['L']:.0f} / {tot11['R']:.0f}")
check('원본 소리: 순서는 그대로', [q['t'] for q in u11] == sorted(q['t'] for q in u11))
blow11 = (150.0, noise(2, 0.05, 0.05))
m11, placed11, spots11 = build.original_order(u11, P3, [blow11])
order11 = [q['t'] for side, q, at in sorted(placed11, key=lambda v: v[2])]
check('원본 소리 + 원래 순서: 번갈아 모으지 않음', order11 == sorted(order11), f'{[int(v) for v in order11]}')
before11 = sum(len(q['audio']) for q in u11 if q['t'] < 150)/SR
check('미미후는 원래 자리', len(spots11) == 1 and abs(spots11[0][0]/SR - before11) < 10, f'{spots11[0][0]/SR:.0f} / {before11:.0f}')
quiet11 = [s for s in range(0, len(m11) - SR, SR) if min(np.abs(m11[s:s+SR]).max(0)) == 0]
check('원본 소리: 양쪽 귀 소리를 지우지 않음', not quiet11, f'{len(quiet11)}초')
whole12 = op('B', 100, 0); whole12['audio'][:, 1] *= 0.1          # 좌우 따로 녹음(통째 조각), 왼쪽이 큼
u12, moved12 = build.mirror_balance(build.label_both([whole12]), P3)
tot12 = {s: sum(len(q['audio']) for q in u12 if q['side'] == s)/SR for s in 'LR'}
check('원본 소리: 좌우 따로 녹음도 버리지 않고 분량 맞춤', abs(sum(tot12.values()) - 100) < 1 and abs(tot12['L'] - tot12['R']) <= 25 and moved12, f"{tot12['L']:.0f} / {tot12['R']:.0f}")
check('좌우 바꿈 구간 판정', [build.swapped_at(t, 300, 2) for t in (0, 99, 100, 199, 200, 299)] == [False, False, True, True, False, False])
import gui
check('기본 프리셋은 핥기만 남기기 값을 정함', all(v.get('lick_only') == (n != '단일 음성 잡음 제거') for n, v in gui.PRESETS.items()))
with tempfile.TemporaryDirectory() as t13:          # 조각 폴더: 번호 순서, 사본은 한 번만
    for n_, body in (('1', b'a'), ('2', b'b'), ('10', b'c'), ('10 (1)', b'c')): (Path(t13)/f'{n_}.wav').write_bytes(body)
    files13 = build.inputs(t13)[0]
    check('조각 폴더는 번호 순서', [f.stem for f in files13] == ['1', '2', '10 (1)', '10'], f'{[f.stem for f in files13]}')
    check('내용이 같은 파일은 한 번만', [f.stem for f in build.drop_same(files13)] == ['1', '2', '10 (1)'])
    broken = Path(t13)/'broken.m4a'; broken.write_bytes(b'x')
    r13 = subprocess.run([sys.executable, str(Path(sys.argv[1])/'build.py'), '--concat', str(broken), str(broken), '--out', str(Path(t13)/'out')],
                         capture_output=True, encoding='utf-8', errors='replace', env=dict(__import__('os').environ, ASMR_GUI='1', PYTHONIOENCODING='utf-8'))
    check('깨진 파일은 파일 이름으로 알림', r13.returncode and 'Traceback' not in r13.stderr and '소리를 읽지 못했습니다: broken.m4a' in r13.stderr, r13.stderr[-200:])
P14 = dict(P, quiet_edges=True)
def ear14(secs, side):            # 2초마다 조용한 틈이 있는 한쪽 귀 소리
    v = noise(secs, *((0.1, 0.0) if side == 0 else (0.0, 0.1)))
    for i in range(0, len(v), 2*SR): v[i:i+SR//4] = 0
    return v
for quiet14 in (True, False):
    L14, R14 = ear14(30, 0), ear14(60, 1)
    l14, r14, n14, _ = build.cut_longer(L14, R14, [[1, 50*SR]], dict(P14, quiet_edges=quiet14))
    mix14 = l14[:n14] + r14[:n14]
    silent14 = max((0.05*(j - i) for i, j in detect.runs(build.frames(mix14).max(1) < -50)), default=0)
    check(f'긴 핥기까지 늘릴 때 양쪽이 비지 않음(틈에서 자르기 {quiet14})', n14 == 50*SR and silent14 < 1, f'{n14/SR:.1f}s 무음 {silent14:.1f}s')
l15, r15, n15, _ = build.cut_longer(ear14(30, 0), ear14(60, 1), [], P14)
check('긴 핥기가 없으면 짧은 쪽에 맞춤', abs(n15/SR - 30) < 0.1, f'{n15/SR:.1f}s')
def why(total, duo=False, mono=False):     # 만들 소리가 없을 때의 안내
    import io, contextlib
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        try: build.stop_empty(total, duo, mono)
        except SystemExit as e: return out.getvalue() + str(e)
check('모노 음원 하나는 모노라고 알림', '모노' in why(dict(L=0, R=0), mono=True) and '프리셋' not in why(dict(L=0, R=0), mono=True))
check('남은 소리가 없으면 프리셋을 권하지 않음', '프리셋' not in why(dict(L=0, R=0)) and '겹칠' not in why(dict(L=0, R=0)))
check('한쪽에 몰린 음원 하나에만 프리셋을 권함', '프리셋' in why(dict(L=10, R=0)) and '프리셋' not in why(dict(L=10, R=0), duo=True))
# 한쪽이 많으면 옮기기: 긴 장면밖에 없어도 나눠서 옮김
def big16(side, secs, t):
    v = licks(secs, 'LR'.index(side))
    q = dict(audio=v, side=side, t=float(t), t_end=t + secs, uid=object(), s0=0, e0=len(v), base=0, cuts=[], long=False)
    return dict(audio=v, t=float(t), members=[(q, 0)], flip=False)
for a16, b16 in ((150, 50), (200, 0)):
    S16 = [[big16('L', a16, 0)], [big16('R', b16, 300)] if b16 else []]
    build.even_scenes(S16, 0.0, build.D)
    got16 = [sum(len(v['audio']) for v in s)/SR for s in S16]
    check(f'긴 장면은 나눠서 반대쪽으로({a16}/{b16})', abs(got16[0] - got16[1]) < 15, f'{[round(x) for x in got16]}')
import music
hit = np.r_[np.ones(900), np.tile([1, 0, 0], 100), np.zeros(100)].astype(bool)     # 음악 15분 뒤 말소리에서 가끔 잡힘
check('음악의 듬성한 꼬리는 뗌', music._trim(hit, 0, 1200)[0] == 0 and 890 <= music._trim(hit, 0, 1200)[1] <= 925, f'{music._trim(hit, 0, 1200)}')
check('처음부터 듬성한 작은 음악은 그대로', music._trim(np.tile([1, 0, 0], 100).astype(bool), 0, 300) == (0, 300))
print('모두 통과' if ok else '실패 있음'); sys.exit(0 if ok else 1)
