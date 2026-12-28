"""GUI 의 '학습' 이 따로 띄우는 작업(화면이 멈추지 않게). python learn_run.py 작업.json
   prepare: 검토 전. 새 음원을 처음부터 분석(run_new → make_page)해 물어볼 구간을 만듦
   apply  : 답을 정답지에 더하고 다시 학습. source='review'(검토 후) / 'new'(검토 전)"""
import csv, json, os, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'training'))

def run(script, *args):
    """training의 스크립트 실행. 출력(@@ 진행률 포함)을 그대로 GUI 로 넘기고 모아서 돌려줌"""
    p = subprocess.Popen([sys.executable, '-u', str(HERE / 'training' / script), *map(str, args)], cwd=HERE / 'training',
                         env=dict(os.environ, PYTHONUTF8='1', PYTHONIOENCODING='utf-8'), stdin=subprocess.DEVNULL,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding='utf-8', errors='replace')
    lines = []
    for line in p.stdout:
        print(line, end='', flush=True); lines.append(line)
    if p.wait():
        sys.exit(f'실패했습니다({script}).')
    return ''.join(lines)

def need_packages():
    try:
        import sklearn, scipy
    except ImportError:
        print('학습용 패키지를 처음 한 번 받습니다...', flush=True)
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', 'scikit-learn==1.6.1'])

def prepare(job):
    import common, pc
    if any(not (common.MODELS / n / 'model.int8.onnx').exists() for n in pc.NEEDED):
        sys.exit('모델이 아직 없습니다. 먼저 [시작]을 한 번 눌러 모델을 받아 주세요.')
    common.WORK.mkdir(parents=True, exist_ok=True)
    todo = common.WORK / '이번.list'; todo.write_text('\n'.join(job['files']), encoding='utf-8')
    f = common.DATA / 'items.json'
    load = lambda: json.loads(f.read_text(encoding='utf-8'))
    first = len(load())
    try:
        run('run_new.py', todo)
        run('make_page.py', todo, job['want'])
        paths = common.audio_files(todo)
        new = [dict(n=n, key=i['file'], start=i['start'], kind=i['kind'], path=str(paths[i['file']]), who='원본')
               for n, i in enumerate(load()) if n >= first]
        Path(job['pending']).write_text(json.dumps(new, ensure_ascii=False), encoding='utf-8')
    finally:
        pc.clean()

def pcm(path, start, sr):
    import numpy as np
    r = subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-ss', f'{start:.3f}', '-t', '6', '-i', path, '-vn',
                        '-f', 'f32le', '-ac', '2', '-ar', str(sr), '-'], capture_output=True, check=True)
    x = np.frombuffer(r.stdout[:len(r.stdout)//8*8], np.float32).reshape(-1, 2)
    return np.pad(x, ((0, max(0, 6*sr - len(x))), (0, 0)))[:6*sr]

def ear_diffs(x48):
    """6초 조각 → 귀 판정에 쓰는 창 3개의 좌우 특징 차이. 무음 창이 있으면 None"""
    import numpy as np, ear
    D = [ear.diff(x48[s*48000:(s + 4)*48000]) for s in (0, 1, 2)]
    return None if any(d is None for d in D) else np.array(D)

def add_review(answers):
    """검토 화면에서 고른 구간: 원본에서 특징을 바로 뽑아 더함. 같은 구간을 다시 답하면 새 답으로 바꿈"""
    import numpy as np, common as c, clips, ear
    rows = c.answers(); F, V, M = c.load_train()
    f = c.DATA / 'sizes.json'; sizes = json.loads(f.read_text(encoding='utf-8')) if f.exists() else {}
    Fs, Vs, ears, added, changed = [F], [V], [], 0, 0
    for i, a in enumerate(answers, 1):
        print(f'@@{100*i//len(answers)} 고른 구간의 파형 분석', flush=True)
        k, t, sound = c.key(a['path']), a['start'], a['label']
        if k not in sizes:                                  # 바로 저장해야 다음의 같은 이름·다른 녹음에 번호가 붙음
            sizes[k] = Path(a['path']).stat().st_size
            f.write_text(json.dumps(sizes, ensure_ascii=False), encoding='utf-8')
        side = {'왼쪽': 1, '오른쪽': 0}.get(a.get('ear'))
        cls = c.label(sound); keep = cls in c.KEEP
        new = {'파일': k, '시작': c.mm(t), '끝': c.mm(t + 6), '소리': sound, '처리': '살림' if keep else '지움', '출처': f'앱 검토 {time.strftime("%m%d")}'}
        same = [n for n, r in enumerate(rows) if r['파일'] == k and min(c.sec(r['끝']), t + 6) - max(c.sec(r['시작']), t) >= 4]
        if same:                                        # 이미 배운 구간: 판정과 귀만 바꿈
            before = changed
            for n in same:
                if rows[n]['소리'] == sound: continue
                rows[n].update(소리=sound, 처리=new['처리'], 출처=new['출처']); changed += 1
                for m in M:
                    if m['row'] == n: m.update(label=cls, keep=keep)
            if side is not None:
                name = f'{k}@{int(c.sec(rows[same[0]]["시작"]))}'
                _, y, _, g = ear.load_data()
                if not (g == name).any() or (y[g == name] != side).any():
                    D = ear_diffs(pcm(a['path'], t, 48000))
                    if D is not None:
                        ears.append((name, D, side))
                        if changed == before: changed += 1      # 귀만 바뀐 것도 반영할 답
            continue
        x48, x16 = pcm(a['path'], t, 48000), pcm(a['path'], t, 16000)
        fv, vv = c.window_features(x48, x16, [0, 1, 2])
        rows.append(new); Fs.append(fv.astype(F.dtype)); Vs.append(vv.astype(V.dtype)); added += 1
        M += [dict(row=len(rows) - 1, file=k, t=t + j, label=cls, keep=keep, weight=1/len(fv)) for j in range(len(fv))]
        clips.cut(a['path'], k, int(t), int(t) + 6)               # 배운 소리도 함께 보관
        if side is not None:
            D = ear_diffs(x48)
            if D is not None: ears.append((f'{k}@{int(t)}', D, side))
    if not added and not changed: return False
    with open(c.ANSWERS, 'w', encoding='utf-8-sig', newline='') as out:
        w = csv.DictWriter(out, list(rows[0]), lineterminator='\r\n'); w.writeheader(); w.writerows(rows)
    c.save_train(np.concatenate(Fs), np.concatenate(Vs), M)
    if ears: ear.add(ears); ear.train()
    print(f'새로 배운 구간 {added}개, 판정을 바꾼 구간 {changed}개')
    return True

def add_new(answers):
    """검토 전 문항: add_answers.py 로 더함"""
    import common as c, pc
    mark = lambda s: '바람 불기' if s == '미미후' else '살림' if c.label(s) in c.KEEP else '지움'
    lines = ['[앱]'] + [f"{i}. {a['label']} ({mark(a['label'])}) | {a['key']} {c.mm(a['start'])}-{c.mm(a['start'] + 6)} | {a['kind']}"
                        + (f" | 귀={a['ear']}" if a.get('ear') else '') for i, a in enumerate(answers, 1)]
    f = c.WORK / 'answers.txt'; c.WORK.mkdir(parents=True, exist_ok=True); f.write_text('\n'.join(lines), encoding='utf-8')
    return '새로 더할 답이 없습니다' not in run('add_answers.py', f)

def apply(job):
    import shutil, common as c, pc
    if not (c.MODELS / pc.NEEDED[1] / 'model.int8.onnx').exists():
        sys.exit('모델이 아직 없습니다. 먼저 [시작]을 한 번 눌러 모델을 받아 주세요.')
    back = c.BASE / 'backup' / time.strftime('%m%d_%H%M%S'); back.mkdir(parents=True, exist_ok=True)
    for f in pc.SAVE:
        if f.exists(): shutil.copy2(f, back / f.name)
    mark = c.BASE / '_learning.txt'; mark.write_text(str(back), encoding='utf-8')     # 중간에 끊기면 GUI 가 되돌림
    import learn_ui
    added = (add_review if job['source'] == 'review' else add_new)(job['answers'])
    if added or learn_ui.stale():        # 새 답이 없어도 지난 '복수 사운드 (지움)' 답을 아직 안 배웠으면 학습
        print('다시 학습하는 중', flush=True)
        run('train.py', *([] if job['check'] else ['--fast']))
        (c.BASE / '_last_training.txt').write_text(str(back), encoding='utf-8')
        print('새 판정을 저장했습니다. 다시 만들면 반영됩니다.')
    else:
        print('새로 더할 답이 없습니다(이미 배운 내용).')
    mark.unlink()

if __name__ == '__main__':
    job = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
    need_packages()
    (prepare if job['task'] == 'prepare' else apply)(job)
