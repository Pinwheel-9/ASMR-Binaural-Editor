"""다음에 물어볼 구간 고르기: 아직 답하지 않은 곳에서 지금 모델이 개선48과 갈리거나 애매한 6초를 고름.
   data/current.json(지금 모델로 프로그램을 돌린 결과)이 모델과 맞으면 그것을, 아니면 확률로 어림한 것을 씀.
   python make_page.py 음원폴더 [개수=70]   (폴더에 새 녹음만 넣으면 새 녹음에서만 고름)     → items.json·items_feat.npz 갱신(답은 편집기의 학습 창에서)"""
import hashlib, json, random, re, sys
import numpy as np
from common import *
import clips, learned, ear

MULTI, MULTI_MAX_S = '말에섞임', 8
GROUPS = ('파형끔만 살림', '파형켬만 살림', MULTI, '애매', '귀갈림', '무작위')

def curve(grid, vec, model, n_sec):
    n = min(len(grid), len(vec)); G = grid[:n].astype(np.float64); ok = np.isfinite(G).all(1); p = np.zeros(n)
    if ok.any():
        P = learned._proba(model, G[ok], np.sqrt(vec[:n][ok].astype(np.float64)))
        p[ok] = P[:, [i for i, c in enumerate(model['classes']) if c in KEEP]].sum(1)
    out, cnt = np.zeros(n_sec), np.zeros(n_sec)
    for i in range(n): out[2*i:2*i + 4] += p[i]; cnt[2*i:2*i + 4] += 1
    return np.where(cnt > 0, out/np.maximum(cnt, 1), out[cnt > 0][-1]/cnt[cnt > 0][-1])

def main():
    files = audio_files(sys.argv[1]); want = int(sys.argv[2]) if len(sys.argv) > 2 else 70
    files = {k: f for k, f in files.items() if len(decode(f, 48000)) >= 48000*20}
    model = dict(np.load(PROG / 'wave_model.npz'))
    grid, vec = np.load(DATA / 'grid.npz'), np.load(DATA / 'ced.npz')
    base = json.loads((DATA / 'base38.json').read_text(encoding='utf-8'))
    licks = json.loads((DATA / 'licks.json').read_text(encoding='utf-8'))
    used = {}
    for r in answers(): used.setdefault(r['파일'], []).append((sec(r['시작']), sec(r['끝'])))
    cur = DATA / 'current.json'; cur = json.loads(cur.read_text(encoding='utf-8')) if cur.exists() else {}
    real = cur.get('model') == hashlib.md5((PROG / 'wave_model.npz').read_bytes()).hexdigest()
    print('지금 판정:', '실제 처리 결과' if real else '확률로 어림')
    def mask(rm, n):
        m = np.ones(n, bool)
        for a, b in rm: m[int(round(a)):int(round(b))] = False
        return m
    cand = []
    ver = grid_versions(); todo = sorted(k for k in files if ver.get(k) != feature_version())
    if todo: sys.exit(f'먼저 python run_new.py 음원폴더 를 실행하세요: {todo}')
    for k in sorted(files):
        n = int(base[k]['dur']); c = curve(grid[k], vec[k], model, n); old = mask(base[k]['rm'], n)
        new = mask(cur['files'][k]['rm'], n) if real and k in cur['files'] else np.where(c < .25, False, np.where(c > .5, True, old))
        x = decode(files[k], 48000)
        loud = np.array([(np.asarray(x[i*48000:(i + 1)*48000], np.float64)**2).mean(0).max() > 10**-4.2 for i in range(n)])
        def free(t): return 0 <= t <= n - 6 and loud[t:t + 6].sum() >= 3 and not any(t < e + 2 and t + 6 > s - 2 for s, e in used.get(k, []))
        # 두 판정이 실제로 다른 3초 이상 구간을 가운데 둔 6초(길수록 먼저)
        for g, d in (('파형끔만 살림', old & ~new), ('파형켬만 살림', ~old & new)):
            e = np.flatnonzero(np.diff(np.r_[0, d.astype(int), 0]))
            for a, b in zip(e[::2], e[1::2]):
                t = int(min(max((a + b)/2 - 3, 0), n - 6))
                if b - a >= 3 and free(t): cand.append((g, k, t, float(c[t:t + 6].mean()), int(b - a)))
        # 복수 사운드 후보: 말 규칙이 짧게 지웠는데 앞뒤 1초에 톡톡거림 핥기가 있는 곳(짧을수록 먼저)
        for a, b in (cur['files'][k].get('speech', []) if real and k in cur['files'] else []):
            lick = lambda t: any(s <= t < e for s, e, _ in licks[k]['spans'])
            t = int(min(max((a + b)/2 - 3, 0), n - 6))
            if 0 < b - a <= MULTI_MAX_S and lick(a - 1) and lick(b + 1) and free(t):
                cand.append((MULTI, k, t, float(c[t:t + 6].mean()), int(MULTI_MAX_S - (b - a)) + 1))
        # 귀 갈림: 톡톡거림 규칙이 고른 귀와 학습한 귀 판정이 다르거나, 학습한 판정이 애매한 곳
        if ear.MODEL.exists():
            post = ear.smooth(ear.proba(dict(np.load(ear.MODEL)), ear.windows(x)))
            for s, e, side in licks[k]['spans']:
                for t in range(int(s), int(e) - 5, 6):
                    i = slice(t//2, t//2 + 2)
                    if len(post[i]) and free(t):
                        q = float(post[i].mean())
                        if (q < .65 if side == 'L' else q > .35): cand.append(('귀갈림', k, t, float(c[t:t + 6].mean()), int(100*abs(q - (side == 'L')))))
        for t in range(2, n - 8, 3):
            q, o, w = c[t:t + 6].mean(), old[t:t + 6].mean(), new[t:t + 6].mean()
            if free(t) and abs(o - w) <= .1 and (o >= .9 or o <= .1) and .25 < q < .5: cand.append(('애매', k, t, float(q), 0))
            elif free(t): cand.append(('무작위', k, t, float(q), 0))      # 평균 성적을 알려면 필요
        print('살핌', k, flush=True)
    random.Random(len(used)).shuffle(cand)
    chosen = []; cap = max(4, -(-want // max(len({c[1] for c in cand}), 1)))     # 한 파일에서 고르는 최대 개수
    for g, share in zip(GROUPS, (.15, .15, .2, .1, .15, .25)):
        got, per = 0, {}
        pool = [c for c in cand if c[0] == g]
        who = lambda c: re.sub(r'_\d+$', '', c[1])
        seen = {}
        for i, c in enumerate(pool): seen.setdefault(who(c), []).append(i)
        rank = {i: n for v in seen.values() for n, i in enumerate(sorted(v, key=lambda i: -pool[i][4]))}   # 녹음원을 번갈아
        for c in (pool[i] for i in sorted(range(len(pool)), key=rank.get)):
            if got >= round(want*share): break
            if per.get(c[1], 0) >= cap or any(d[1] == c[1] and abs(d[2] - c[2]) < (12 if d[4] else 60) for d in chosen): continue
            chosen.append(c); got += 1; per[c[1]] = per.get(c[1], 0) + 1
    for c in sorted(cand, key=lambda c: c[0] != '무작위'):   # 갈린 곳이 모자라면 무작위로 채움
        if len(chosen) >= want: break
        if c not in chosen and not any(d[1] == c[1] and abs(d[2] - c[2]) < 12 for d in chosen): chosen.append(c)
    if not chosen: print('새로 물을 구간이 없습니다.'); return
    random.Random(1).shuffle(chosen)
    for g in GROUPS: print(f'후보 {g}: {sum(c[0] == g for c in cand)}개, 고름 {sum(c[0] == g for c in chosen)}개')     # 묶음 이름까지 번역되게 한 줄씩
    D = []                                                   # 예전 문항도 남겨 둠(늦게 온 답도 받을 수 있게)
    items = json.loads((DATA / 'items.json').read_text(encoding='utf-8'))
    feats = dict(np.load(DATA / 'items_feat.npz')); first = len(items)
    WORK.mkdir(parents=True, exist_ok=True)
    for n, (g, k, t, p) in enumerate((c[:4] for c in chosen), first):
        D.append(dict(kind=f'{g} p={p:.2f}'))
        items.append(dict(file=k, start=float(t), kind=D[-1]['kind']))
        clips.cut(files[k], k, float(t), float(t) + 6)          # 답이 다른 대화로 가도 원음이 남게
        x48, x16 = decode(files[k], 48000), decode(files[k], 16000)
        feats[f'F{n}'], feats[f'V{n}'] = window_features(x48, x16, [t, t + 1, t + 2])
        E = [ear.diff(x48[int(s*48000):int(s*48000) + 192000]) for s in (t, t + 1, t + 2)]
        if all(v is not None for v in E): feats[f'E{n}'] = np.array(E)
        print(n - first + 1, '/', len(chosen), flush=True)
    (DATA / 'items.json').write_text(json.dumps(items, ensure_ascii=False), encoding='utf-8')
    np.savez_compressed(DATA / 'items_feat.npz', **feats)
    print(len(D), '개 고름')

if __name__ == '__main__':
    main()
