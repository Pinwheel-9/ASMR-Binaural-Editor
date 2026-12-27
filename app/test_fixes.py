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

print('모두 통과' if ok else '실패 있음'); sys.exit(0 if ok else 1)
