"""배경음악·노래가 들리는 구간 찾기. numpy 만 씀.
1) 음정이 일정하게 이어지는 뾰족한 소리가 좌우 귀에 같은 크기로 있으면 방송에 깔린 음악(아주 작아도 잡힘).
   핥는 소리·바람·속삭임은 이런 음이 없고, 마이크로 녹음한 소리는 좌우 크기가 다름.
2) 소리 분류(CED)가 노래·허밍·음악이라고 분명히 말하는 곳."""
import csv
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import os
import numpy as np

SR = 48000
N, H = 8192, 4096                        # 171ms 창, 85ms 간격(5.9Hz 칸)
LO, HI = int(180/SR*N), int(3000/SR*N)   # 음을 찾는 높이 180~3000Hz
SIDE = 20                                # 뾰족한지 비교하는 앞뒤 칸 수
W = np.hanning(N).astype(np.float32)


def _peaks(y, prom):
    """(프레임, 높이) 표: 주변보다 prom dB 넘게 뾰족한 곳, 그리고 그 크기(dB)"""
    fr = np.lib.stride_tricks.sliding_window_view(y, N)[::H]*W
    P = 10*np.log10(np.abs(np.fft.rfft(fr, axis=1)[:, LO-SIDE:HI+SIDE])**2 + 1e-12)
    Q = P[:, SIDE:-SIDE]
    c = np.cumsum(np.pad(P, ((0, 0), (1, 0))), axis=1)
    mean = (c[:, 2*SIDE+1:] - c[:, :-2*SIDE-1])/(2*SIDE+1)
    cand = (Q > -30) & (Q >= P[:, SIDE-1:-SIDE-1]) & (Q >= P[:, SIDE+1:-SIDE+1]) & (Q - mean > prom*0.6)
    t, f = np.nonzero(cand)                              # 후보만 가운뎃값과 비교(빠르게)
    if len(t):
        med = np.median(P[t[:, None], f[:, None] + np.arange(2*SIDE+1)], axis=1)
        bad = Q[t, f] - med <= prom
        cand[t[bad], f[bad]] = False
    return cand, Q


def _wide(m):                             # 앞뒤 1칸
    out = m.copy(); out[:, 1:] |= m[:, :-1]; out[:, :-1] |= m[:, 1:]
    return out


def _lasting(M, k):                       # k 프레임 이상 이어진 음만
    D = _wide(M)
    run = np.zeros(D.shape, np.int32); acc = np.zeros(D.shape[1], np.int32)
    for i in range(len(D)):
        acc = np.where(D[i], acc + 1, 0); run[i] = acc
    alive = np.zeros(D.shape[1], bool); keep = np.zeros_like(D)
    for i in range(len(D) - 1, -1, -1):
        alive = (alive & D[i]) | (run[i] >= k); keep[i] = alive
    return keep & M


def tone_seconds(x, prom=10, k=5, chunk=60):
    """1초마다: 좌우에 같은 음이 이어지는지"""
    n = len(x)//SR
    def one(a):
        b = min(n, a + chunk)
        y = np.asarray(x[a*SR:b*SR + N], np.float32)
        if len(y) < N: return a, np.zeros(b - a, bool)
        (l, lv), (r, rv) = (_peaks(y[:, c], prom) for c in (0, 1))
        hit = _lasting(l & _wide(r) & (np.abs(lv - rv) < 8), k).any(1)
        out = np.zeros(b - a, bool)
        for s in range(b - a):
            part = hit[s*SR//H:(s + 1)*SR//H]
            out[s] = len(part) > 0 and part.mean() > 0.05
        return a, out
    out = np.zeros(n, bool)
    with ThreadPoolExecutor(max(1, min(4, os.cpu_count() or 1))) as pool:
        for a, v in pool.map(one, range(0, n, chunk)): out[a:a + len(v)] = v
    return out


def _sung(vec_file, labels, sing_prob, music_prob):
    """분류값(2초 간격 4초 창)에서 노래·음악이 분명한 창의 가운데 2초 [(시작, 끝)]"""
    if vec_file is None or not Path(vec_file).exists() or not labels or not Path(labels).exists(): return []
    with open(labels, encoding='utf-8') as f: names = [r[2] for r in list(csv.reader(f))[1:]]
    V = np.load(vec_file)
    if V.ndim != 2 or V.shape[1] != len(names): return []
    pick = lambda words: [i for i, n in enumerate(names) if n in words]
    sing = V[:, pick(('Singing', 'Song', 'Humming', 'Choir', 'Chant', 'Lullaby'))].max(1)
    music = V[:, pick(('Music',))].max(1)
    return [(2.0*i + (1 if i else 0), 2.0*i + 3) for i in np.flatnonzero((sing >= sing_prob) | (music >= music_prob))]


def spans(x, vec_file=None, labels=None, join_s=20, min_hits=3, pad_s=3, bridge_s=90, sing_prob=0.2, music_prob=0.5):
    """[(시작초, 끝초)]. 음이 들린 초가 join_s 안에 min_hits 번 이상 모인 곳만(한두 번 삑 소리는 넘어감)"""
    groups = []
    for t in np.flatnonzero(tone_seconds(x)):
        if groups and t - groups[-1][-1] <= join_s: groups[-1].append(int(t))
        else: groups.append([int(t)])
    out = [(max(0.0, g[0] - pad_s), min(len(x)/SR, g[-1] + 1 + pad_s)) for g in groups if len(g) >= min_hits]
    bridged = []                          # 배경음악은 계속 흐르므로, 긴 감지 구간 사이가 가까우면 잇기(목소리에 가려 안 잡힌 곳)
    for s, e in out:
        if bridged and s - bridged[-1][1] <= bridge_s and e - s >= 8 and bridged[-1][1] - bridged[-1][0] >= 8:
            bridged[-1] = (bridged[-1][0], e)
        else: bridged.append((s, e))
    out = bridged
    out += _sung(vec_file, labels, sing_prob, music_prob)
    merged = []
    for s, e in sorted(out):
        if merged and s <= merged[-1][1]: merged[-1] = (merged[-1][0], max(merged[-1][1], e))
        else: merged.append((float(s), float(e)))
    return merged
