"""data/train.npz 로 검증하고 ../wave_model.npz 를 새로 만듦. 음원 없이 됨.
   python train.py            검증 + 저장(예전 모델은 wave_model.prev.npz)
   python train.py --check    검증만"""
import csv, faulthandler, json, re, shutil, sys, time, warnings
STUCK_S = 120                                  # 이만큼 진행이 없으면 지금 어디에 있는지를 화면·학습기록에 남김
def watch(): faulthandler.dump_traceback_later(STUCK_S, repeat=True)
if __name__ == '__main__':
    watch(); print('@@0 학습 도구 불러오는 중', flush=True)
import numpy as np
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from common import *
warnings.filterwarnings('ignore', message='Unknown solver options')   # 예전 scikit-learn + 새 SciPy 의 알림

BASELINE_ROWS = 240        # 처음부터 들어 있는 정답 행 수

def fit(F, X, lab, w, tr, classes):
    y = lab[tr]; sw = w[tr].copy()
    for c in classes:                                   # 적은 종류에 조금 더 무게
        sw[y == c] *= (w[tr].sum()/len(classes)/max(w[tr][y == c].sum(), 1e-9))**0.5
    forest = ExtraTreesClassifier(300, max_features=0.1, min_samples_leaf=2, random_state=0, n_jobs=-1).fit(F[tr].astype(np.float32), y, sample_weight=sw)
    sc = StandardScaler().fit(X[tr])
    lin = LogisticRegression(C=0.01, max_iter=5000).fit(np.clip(sc.transform(X[tr]), -6, 6), y, sample_weight=sw)
    return forest, sc, lin

def keep_prob(model, F, X):
    forest, sc, lin = model
    p = 0
    for est, q in ((forest, forest.predict_proba(F.astype(np.float32))), (lin, lin.predict_proba(np.clip(sc.transform(X), -6, 6)))):
        p = p + q[:, [i for i, c in enumerate(est.classes_) if c in KEEP]].sum(1)/2
    return p

MULTI_MIN = 15             # 복수 사운드 답이 이만큼(파일 2개 이상) 모여야 따로 판정을 켬
FALSE_MAX = 0.03           # 말소리 답 중 잘못 살려도 되는 비율
CATCH_MIN = 0.5            # 그 기준에서 복수 사운드를 이만큼은 찾아야 켬

def multi_detector(F, X, lab, w, fil, row):
    """복수 사운드 대 말소리만 가르는 판정. 말 규칙이 지운 곳을 되살릴지 정하는 데만 씀.
    반환: (wave_model.npz 에 더할 값(조건이 안 되면 빈 dict), {행: 점수})"""
    pos, neg = lab == 'multi', (lab == 'speech') | (lab == 'mix')
    n, nf = len(set(row[pos])), len(set(fil[pos]))
    if n < MULTI_MIN or nf < 2:
        print(f'복수 사운드 따로 판정: 꺼짐 (답 {n}개·파일 {nf}개 / {MULTI_MIN}개·2개 이상 필요)')
        return {}, {}
    idx = pos | neg
    def fit_one(tr):
        sc = StandardScaler().fit(X[tr])
        return sc, LogisticRegression(C=0.01, max_iter=5000, class_weight='balanced').fit(np.clip(sc.transform(X[tr]), -6, 6), pos[tr], sample_weight=w[tr])
    p = np.zeros(len(lab))
    for g in np.unique(fil[idx]):
        sc, lin = fit_one(idx & (fil != g))
        te = idx & (fil == g)
        p[te] = lin.predict_proba(np.clip(sc.transform(X[te]), -6, 6))[:, 1]
    best = {int(r): float(p[idx & (row == r)].max()) for r in np.unique(row[idx])}     # 한 창이라도 넘으면 살리므로 최댓값
    said = np.array([best[int(r)] for r in np.unique(row[neg])])
    want = np.array([best[int(r)] for r in np.unique(row[pos])])
    allowed = int(len(said)*FALSE_MAX)
    thr = max(0.5, float(np.sort(said)[::-1][allowed]) + 1e-4) if len(said) else 0.5
    print(f'복수 사운드 따로 판정(파일 빼고): 기준 {thr:.2f}, 찾음 {(want >= thr).sum()}/{len(want)}, 말소리를 잘못 살림 {(said >= thr).sum()}/{len(said)}')
    if (want >= thr).mean() < CATCH_MIN:
        print('  → 아직 구분이 약해 끔 (답을 더 모으거나 학습3 으로 분석을 맡기세요)')
        return {}, best
    sc, lin = fit_one(idx)
    print('  → 켬')
    return dict(multi_mean=sc.mean_.astype(np.float32), multi_scale=sc.scale_.astype(np.float32),
                multi_coef=lin.coef_[0].astype(np.float32), multi_bias=np.float32(lin.intercept_[0]), multi_thr=np.float32(thr)), best

def multi_report(rows, row, p, score):
    """복수 사운드로 답한 구간의 판정 상태(분석용). data/multi.csv"""
    cur = DATA / 'current.json'; cur = json.loads(cur.read_text(encoding='utf-8')).get('files', {}) if cur.exists() else {}
    with open(DATA / 'multi.csv', 'w', encoding='utf-8-sig', newline='') as f:
        out = csv.writer(f); out.writerow(['행', '파일', '시작', '끝', '살릴 확률', '따로 판정 점수', '말 규칙이 지운 초'])
        for r in sorted({int(r) for r in row}):
            a = rows[r]
            if label(a['소리']) != 'multi': continue
            d = cur.get(a['파일'], {}).get('speech')
            cut = '' if d is None else f"{sum(max(0, min(e, sec(a['끝'])) - max(s, sec(a['시작']))) for s, e in d):.1f}"
            out.writerow([r, a['파일'], a['시작'], a['끝'], f'{p[row == r].mean():.2f}', f'{score[r]:.2f}' if r in score else '', cut])

def progress(done, total, t0):
    """pc.py 가 '@@' 줄을 한 줄짜리 진행률로 보여 줌"""
    left = (time.time() - t0)/max(done, 1)*(total - done)
    eta = '' if not done or done == total else f' · 약 {left/60:.0f}분 남음' if left >= 90 else f' · 약 {left:.0f}초 남음'
    print(f'@@{100*done//total} {"학습" if done < total else "완료"}{eta}', flush=True)
    watch()

def main():
    print('@@0 자료 읽는 중', flush=True)
    F, V, M = load_train()
    F = F.astype(np.float64); V = np.sqrt(V.astype(np.float64)); X = np.c_[F, V]
    lab = np.array([m['label'] for m in M]); w = np.array([m['weight'] for m in M]); row = np.array([m['row'] for m in M])
    keep = np.array([m['keep'] for m in M]); fil = np.array([m['file'] for m in M])
    who = np.array([re.sub(r'_\d+$', '', f) for f in fil])
    classes = [c for c in CLASSES if (lab == c).any()]
    use = np.isin(lab, classes)
    fast = '--fast' in sys.argv                                    # 앱의 바로 학습: 검증을 건너뜀
    total = 1 if fast else len(np.unique(fil)) + len(np.unique(who)) + ('--check' not in sys.argv)      # 학습 횟수(마지막 저장용 1회 포함)
    done, t0 = 0, time.time(); progress(done, total, t0)
    for name, group in (() if fast else (('파일 빼고', fil), ('성우(녹음원) 빼고', who))):
        p = np.zeros(len(M))
        for g in np.unique(group):
            te = group == g
            p[te] = keep_prob(fit(F, X, lab, w, (group != g) & use, classes), F[te], X[te])
            done += 1; progress(done, total, t0)
        ids = np.unique(row[use])
        kt = np.array([keep[row == r][0] for r in ids]); kp = np.array([p[row == r].mean() > .5 for r in ids])
        print(f'{name}: 살림/지움 {(kp == kt).sum()}/{len(ids)}  살릴 것 놓침 {(~kp[kt]).sum()}  지울 것 남김 {kp[~kt].sum()}')
        if name == '파일 빼고':                           # 분석을 맡길 때 볼 틀린 구간
            rows = answers()
            with open(DATA / 'wrong.csv', 'w', encoding='utf-8-sig', newline='') as f:
                out = csv.writer(f); out.writerow(['행', '파일', '시작', '끝', '소리', '처리', '살릴 확률'])
                for r, truth, guess in zip(ids, kt, kp):
                    a = rows[r]
                    if truth != guess:
                        out.writerow([r, a['파일'], a['시작'], a['끝'], a['소리'], a['처리'], f'{p[row == r].mean():.2f}'])
        if name == '파일 빼고': keep_p = p.copy()
        old = ids < BASELINE_ROWS
        if (~old).any(): print(f'    그중 처음 {BASELINE_ROWS}행만(처음 자료만): {(kp == kt)[old].sum()}/{old.sum()}')
    print('학습 구간 수', {c: len(set(row[lab == c])) for c in classes})
    extra, score = multi_detector(F, X, lab, w, fil, row)
    if not fast: multi_report(answers(), row, keep_p, score)
    if '--check' in sys.argv: return
    forest, sc, lin = fit(F, X, lab, w, use, classes)
    names = list(forest.classes_); assert names == list(lin.classes_)
    T = [e.tree_ for e in forest.estimators_]; off = np.cumsum([0] + [t.node_count for t in T])
    val = np.concatenate([t.value[:, 0, :] for t in T]); val /= val.sum(1, keepdims=True)
    out = PROG / 'wave_model.npz'
    if out.exists(): shutil.copy(out, PROG / 'wave_model.prev.npz')
    child = lambda a: np.concatenate([np.where(getattr(t, a) < 0, -1, getattr(t, a) + o) for t, o in zip(T, off)]).astype(np.int32)
    np.savez_compressed(out, classes=np.array(names), roots=off[:-1].astype(np.int32), left=child('children_left'), right=child('children_right'),
        feature=np.concatenate([t.feature for t in T]).astype(np.int16), threshold=np.concatenate([t.threshold for t in T]).astype(np.float32),
        value=val.astype(np.float32), mean=sc.mean_.astype(np.float32), scale=sc.scale_.astype(np.float32),
        coef=lin.coef_.astype(np.float32), bias=lin.intercept_.astype(np.float32), **extra)
    progress(total, total, t0)
    print('저장:', out)

if __name__ == '__main__':
    main()
