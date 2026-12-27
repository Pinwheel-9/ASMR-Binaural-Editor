"""학습 창의 답을 정답지와 학습 데이터에 더함. 음원 없이 됨.
   python add_answers.py 답변.txt      (여러 번 실행해도 같은 구간은 한 번만)"""
import csv, json, re, sys
import numpy as np
from common import *

def score_before(text, items):
    """이 답들을 학습하기 전의 성적: 파형 끔(base38.json)과 마지막으로 돌린 켬(current.json). 6초의 절반 넘게 남으면 '살림'"""
    load = lambda n: json.loads((DATA / n).read_text(encoding='utf-8')) if (DATA / n).exists() else {}
    base, cur, kinds = load('base38.json'), load('current.json').get('files', {}), load('items.json')
    def kept(d, t):
        x = np.arange(t + .05, t + 6, .1); gone = np.zeros(len(x), bool)
        for a, b in d['rm']: gone |= (x >= a) & (x < b)
        return (~gone).mean() > .5
    res = []
    for line in text.splitlines():
        m = re.match(r'\s*(\d+)\.\s*(.+?)\s*\|\s*(\S+)\s+([\d:]+)-([\d:]+)', line)
        if not m or '건너뜀' in m[2] or (m[3], sec(m[4])) not in items or m[3] not in base or m[3] not in cur: continue
        truth = '살림' in m[2] or '바람' in m[2]; t = sec(m[4])
        res.append((kinds[items[m[3], t]]['kind'].split(' p=')[0], kept(base[m[3]], t) == truth, kept(cur[m[3]], t) == truth))
    for g in sorted({r[0] for r in res}) + ['전체']:
        q = [r for r in res if g in (r[0], '전체')]
        if q: print(f'[학습 전] {g}: {len(q)}문항, 끔 {sum(r[1] for r in q)} 켬 {sum(r[2] for r in q)}')

def add_ears(text, items, feats):
    """'귀=왼쪽' 답으로 귀 판정(ear_model.npz)을 다시 학습. '둘 다'는 학습에서 뺌"""
    import ear
    model = dict(np.load(ear.MODEL)) if ear.MODEL.exists() else None
    known = set(ear.load_data()[3])
    rows, hit, asked = [], 0, 0
    for line in text.splitlines():
        m = re.match(r'\s*\d+\.\s*.+?\s*\|\s*(\S+)\s+([\d:]+)-[\d:]+.*\|\s*귀=(왼쪽|오른쪽|둘 다)\s*$', line)
        if not m or (m[1], sec(m[2])) not in items or f'E{items[m[1], sec(m[2])]}' not in feats: continue
        D = feats[f'E{items[m[1], sec(m[2])]}']; name = f'{m[1]}@{int(sec(m[2]))}'
        side = {'왼쪽': 1, '오른쪽': 0, '둘 다': None}[m[3]]
        if side is not None and model is not None and name not in known and np.abs(D).sum():
            asked += 1; hit += int((ear.proba(model, D).mean() > .5) == (side == 1))
        rows.append((name, D, side))
    if not rows: return
    if asked: print(f'[학습 전] 어느 귀: {asked}문항 중 {hit}개 맞음')
    ear.add(rows); print(f'귀 판정 다시 학습: 답 {len(rows)}개 반영, 학습 창 {ear.train()}개')

def main(path):
    text = Path(path).read_text(encoding='utf-8-sig')
    items = {(i['file'], i['start']): n for n, i in enumerate(json.loads((DATA / 'items.json').read_text(encoding='utf-8')))}
    feats = np.load(DATA / 'items_feat.npz')
    add_ears(text, items, feats)
    rows = answers(); F, V, M = load_train()
    have = {(r['파일'], sec(r['시작'])) for r in rows}
    added, Fs, Vs = [], [F], [V]
    head = re.search(r'\[(.+?)\]', text); head = head[1] if head else '학습'
    round_ = 1 + len({r['출처'].split(' 확인')[0] for r in rows if ' 확인' in r['출처']} | {'개선39' for r in rows if r['출처'].startswith('개선39')})
    for line in text.splitlines():
        m = re.match(r'\s*(\d+)\.\s*(.+?)\s*\|\s*(\S+)\s+([\d:]+)-([\d:]+)', line)
        if not m: continue
        no, answer, k, a, b = m.groups()
        t = sec(a)
        if (k, t) in have: continue
        if (k, t) not in items:
            print('학습 목록에 없는 구간이라 건너뜀:', line); continue
        sound = re.sub(r'\s*\((살림|지움|바람 불기)\)\s*$', '', answer).replace(' + ', '+')
        c = label(sound)
        if c == 'unknown': continue          # 모르겠음 (건너뜀): 배우지 않음
        action = '살림' if c in KEEP else '지움'
        rows.append({'파일': k, '시작': a, '끝': b, '소리': sound, '처리': action, '출처': f'{head} 확인{round_} {no}번'})
        n = items[k, t]; f, v = feats[f'F{n}'], feats[f'V{n}']
        Fs.append(f); Vs.append(v)
        M += [dict(row=len(rows) - 1, file=k, t=t + j, label=c, keep=c in KEEP, weight=1/len(f)) for j in range(len(f))]
        have.add((k, t)); added.append(c)
    if not added:
        print('새로 더할 답이 없습니다.'); return
    score_before(text, items)
    with open(ANSWERS, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator='\r\n'); w.writeheader(); w.writerows(rows)
    save_train(np.concatenate(Fs), np.concatenate(Vs), M)
    print('더함', len(added), {c: added.count(c) for c in set(added)}, '→ 다음: python train.py')

if __name__ == '__main__':
    main(sys.argv[1])
