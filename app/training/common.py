"""training 스크립트가 같이 쓰는 것. 모든 경로는 이 폴더 기준."""
import csv, hashlib, json, os, re, sys
from pathlib import Path
import numpy as np
BASE = Path(__file__).resolve().parent
PROG, DATA = BASE.parent, BASE / 'data'
MODELS = Path(os.environ.get('ASMR_MODELS', PROG / 'models'))
WORK = Path(os.environ.get('ASMR_WORK', BASE / '_work'))     # 해독한 음원 등 큰 임시 파일
sys.path.insert(0, str(PROG))
ANSWERS = PROG / 'answers.csv'
KEEP = ('mimi', 'blow', 'kiss', 'multi')      # multi = 복수 사운드(미미나메 사이에 아주 작고 짧은 속삭임 등)
CLASSES = ('mimi', 'blow', 'kiss', 'multi', 'mix', 'hand', 'brain', 'speech')   # mix = 복수 사운드(지움). 'unknown', 'similar' 는 학습에서 뺌
AUDIO = ('.m4a', '.mp3', '.wav', '.ogg', '.flac', '.mp4', '.aac', '.opus', '.mkv', '.webm', '.ts', '.mov', '.flv', '.mka', '.wma')

def join_parts(folder=DATA):
    """pack.py 가 29MB 에 맞추려고 자른 파일(.part001of003 …)을 다시 합침. 조각이 다 모였을 때만"""
    for first in folder.glob('*.part001of*'):
        whole, total = first.with_suffix(''), first.name.rsplit('of', 1)[1]
        parts = sorted(folder.glob(f'{whole.name}.part[0-9][0-9][0-9]of{total}'))
        if len(parts) != int(total):
            print(f'{whole.name}: 나뉜 조각이 {len(parts)}/{int(total)}개뿐입니다. zip 을 모두 같은 폴더에 풀어 주세요.')
            continue
        whole.write_bytes(b''.join(p.read_bytes() for p in parts))
        for p in parts: p.unlink()
join_parts()

def key(path):
    """녹음 파일 → 정답지의 짧은 이름. data/sizes.json 에 같은 이름이 다른 크기로 있으면 다른 녹음이므로 뒤에 번호를 붙임"""
    k = plain_key(path)
    if '@' in k or not Path(path).exists(): return k
    f = DATA / 'sizes.json'; sizes = json.loads(f.read_text(encoding='utf-8')) if f.exists() else {}
    size = Path(path).stat().st_size
    return k if sizes.get(k) in (None, size) else f'{k}_{size % 1000000:06d}'

def plain_key(path):
    n = re.sub(r'^[0-9a-f]{8}-', '', Path(path).name)
    num = re.search(r'(\d{3})\.\w+$', n)
    if num:
        if re.fullmatch(r'(input|part)_\d{3}\.\w+', n): return Path(n).stem
    return re.sub(r'[\s|]+', '_', Path(n).stem)          # 답 글을 읽을 수 있게 빈칸·| 는 _

def audio_files(folder):
    out = {}
    p = Path(folder)
    if p.suffix == '.list': found = [Path(x) for x in p.read_text(encoding='utf-8').splitlines() if x]   # pc.py 가 고른 파일들
    else: found = sorted(p.rglob('*'))
    for f in found:
        if f.suffix.lower() not in AUDIO: continue
        k = key(f)
        if k in out and out[k].stat().st_size != f.stat().st_size: k = f'{k}_{f.stat().st_size % 1000000:06d}'
        out[k] = f
    return out

def sec(s):
    v = 0.0
    for p in s.split(':'): v = v*60 + float(p)
    return v
mm = lambda t: f'{int(t//60)}:{int(t % 60):02d}'

def label(sound):
    for word, c in (('복수 사운드', 'multi'), ('귀 만지기+말', 'speech'), ('귀 맞춤 키스', 'kiss'), ('손+미미나메', 'mimi'), ('손 + 미미나메', 'mimi'), ('미미나메만', 'mimi'), ('미미후', 'blow'),
                    ('말소리', 'speech'), ('뇌 핥기', 'brain'), ('모르겠음', 'mix'), ('건너뜀', 'unknown'), ('비슷', 'similar'), ('손만', 'hand'), ('키스', 'brain')):
        if word in sound: return c
    return 'similar'

def answers():
    with open(ANSWERS, encoding='utf-8-sig', newline='') as f: return list(csv.DictReader(f))

def load_train():
    d = np.load(DATA / 'train.npz')
    M = json.loads((DATA / 'train_meta.json').read_text(encoding='utf-8'))
    for m in M:                 # 1.9.4 까지 학습에서 빼 두었던 '모르겠음' 답은 복수 사운드(지움)
        if m['label'] == 'unknown': m['label'] = 'mix'
    return d['F'], d['V'], M

def save_train(F, V, M):
    np.savez_compressed(DATA / 'train.npz', F=F, V=V)
    (DATA / 'train_meta.json').write_text(json.dumps(M, ensure_ascii=False), encoding='utf-8')

def decode(path, sr):
    import subprocess
    WORK.mkdir(parents=True, exist_ok=True)
    tag = hashlib.md5(plain_key(path).encode()).hexdigest()[:6]       # 긴 이름은 윈도우 경로 제한에 걸려 줄임
    out = WORK / f'{plain_key(path)[:30]}_{tag}_{Path(path).stat().st_size}.{sr//1000}.f32'
    if not out.exists():
        tmp = out.with_suffix('.part')
        subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-y', '-i', str(path), '-vn', '-f', 'f32le', '-ac', '2', '-ar', str(sr), str(tmp)], check=True)
        tmp.replace(out)
    return np.memmap(out, np.float32, 'r').reshape(-1, 2)

_tagger = None
def ced(seg16):
    """16kHz 스테레오 4초 → 소리 분류값 527개(detect.tag_speech 와 같은 방식)"""
    global _tagger
    import detect
    if _tagger is None: _tagger = detect.tagger_for(str(MODELS), 2, 'cpu', 527)
    v = np.zeros(527, np.float32)
    for c in (0, 1):
        s = np.ascontiguousarray(seg16[:, c])
        if 10*np.log10((s.astype(np.float64)**2).mean() + 1e-12) <= -50: continue
        st = _tagger.create_stream(); st.accept_waveform(16000, s*min(30, 0.3/(np.abs(s).max() + 1e-9)))
        for e in _tagger.compute(st): v[e.index] = max(v[e.index], e.prob)
    return v

def window_features(x48, x16, starts):
    import wavefeat
    F = [wavefeat.features(x48[int(t*48000):int(t*48000) + 192000]) for t in starts]
    V = [ced(x16[int(t*16000):int(t*16000) + 64000]) for t in starts]
    return np.array(F), np.array(V)

def feature_version():
    return hashlib.md5((PROG / 'wavefeat.py').read_bytes().replace(b'\r\n', b'\n')).hexdigest()[:12]

def grid_versions():
    f = DATA / 'grid_ver.json'; return json.loads(f.read_text(encoding='utf-8')) if f.exists() else {}

def params(**over):
    import build
    P = dict(build.D, **json.loads((PROG / 'params.json').read_text(encoding='utf-8')))
    P.update(keep_segments=[], remove_segments=[], blow_segments=[])      # 특정 음원 전용 구간은 뺌
    P.update(over); return P

def lick_info(x48, P):
    """톡톡거림 규칙의 구간과, 1초마다 '추가한다면 어느 귀인지'(refine_licks 와 같은 방식)"""
    import build, detect
    rate = [build.clicks(x48[:, c])[0] for c in (0, 1)]
    side = ''
    for i in range(len(x48)//48000):
        l, r = (rate[c][i] if i < len(rate[c]) else 0 for c in (0, 1)); lv = detect.db(x48[i*48000:(i + 1)*48000])
        side += str(int(r > l or (r == l and lv[1] > lv[0])))
    return dict(spans=build.lick_spans(x48, P), side=side)

def run_program(path, k, P):
    """build.prepare 를 그대로 돌려 (전체 길이, 지운 구간)을 냄. 받아쓰기 모델 필요"""
    import argparse, gc, build, detect
    build.HERE = detect.HERE = MODELS.parent
    a = argparse.Namespace(out=str(WORK / 'out'), temps=[], format='ogg', kbps='source', mode='analyze')
    stem = 'f' + hashlib.md5(k.encode()).hexdigest()[:8]
    a.run = WORK / 'out' / stem; a.listen = a.run / 'listen'; a.listen.mkdir(parents=True, exist_ok=True)
    for f in (WORK / 'out' / '_cache').glob(f'{stem}_*/*.wave.npy'): f.unlink()   # wavefeat.py 를 바꿨을 때 옛 특징이 남지 않게
    d = build.prepare([Path(path)], stem, a, P)
    res = dict(dur=d['dur'], rm=d['rm'], speech=d['speech']); del d; gc.collect()
    for t in [*a.temps, *a.listen.glob('*.wav')]:
        try: t.unlink(missing_ok=True)                          # 윈도우는 열려 있는 파일을 못 지움(끝나고 pc.py 가 지움)
        except OSError: pass
    return res
