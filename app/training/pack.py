"""전달용 zip 만들기(한글 이름이 깨지지 않게 파이썬 zipfile 로).
   python pack.py 저장폴더            → asmr_program_v1.0.0.zip   (버전 = gui.py VERSION, 작업을 이어갈 때 쓰는 전체본. 배포용은 release.py)
   python pack.py 저장폴더 --clips    → 정답 구간 소리도 28MB 씩 asmr_training_audio_v버전_1.zip …  (training/training_audio 의 것)
   python pack.py 저장폴더 --request  → asmr_분석요청_v버전.zip + 이 PC에 있는 정답 구간 소리 전부 asmr_분석요청_소리_v버전_1.zip …"""
import re, sys, zipfile, zlib
from pathlib import Path
from common import *
from clips import have_clips

SKIP_DIRS = {'_work', '__pycache__', 'backup', 'training_audio'}
TYPES = {'.py', '.json', '.npz', '.csv', '.md', '.txt', '.bat', '.html', '.sh', '.ico'}
BIG = ('grid.npz', 'ced.npz', 'items_feat.npz')
LIMIT = 29_000_000                     # 대화에 올릴 수 있게 zip 하나는 29MB 이하
ROOM = LIMIT - 1_000_000               # 파일 이름·목록이 차지할 여유

def wanted(p):
    """프로그램 폴더 바로 아래와 training만(넣어 둔 음원·결과·파이썬·모델이 섞이지 않게)"""
    rel = p.relative_to(PROG)
    return (p.is_file() and p.suffix.lower() in TYPES and (len(rel.parts) == 1 or rel.parts[0] in ('training', 'language'))
            and not SKIP_DIRS & set(rel.parts[:-1]) and not p.name.endswith(('_review.html', '.prev.npz', 'ffmpeg_path.txt', 'language_setting.txt')))

def entries(p):
    """(zip 안 이름, 내용, 압축 크기). 혼자서도 한도를 넘는 파일은 .part001of003 … 으로 자름(풀면 common.py 가 합침)"""
    name, data = f'asmr_program/{p.relative_to(PROG).as_posix()}', p.read_bytes()
    size = len(zlib.compress(data))
    if size <= ROOM: yield name, data, size; return
    total = (len(data) + ROOM - 1)//ROOM
    for n, at in enumerate(range(0, len(data), ROOM), 1):
        chunk = data[at:at + ROOM]
        yield f'{name}.part{n:03d}of{total:03d}', chunk, len(zlib.compress(chunk))

def write(out, stem, files):
    """files 를 29MB 이하의 zip 들로 저장. 하나에 다 들어가면 stem.zip, 넘치면 stem_data1.zip … 을 더 만듦"""
    groups, used = [[]], 0
    for p in sorted(files, key=lambda p: p.name in BIG):          # 큰 자료는 뒤에(첫 zip 에 코드가 모이게)
        for name, data, size in entries(p):
            if groups[-1] and used + size > ROOM: groups.append([]); used = 0
            groups[-1].append((name, data)); used += size
    for n, group in enumerate(groups):
        z = out / (f'{stem}_data{n}.zip' if n else f'{stem}.zip')
        with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as f:
            for name, data in group: f.writestr(name, data)
        print(z, f'{z.stat().st_size/1e6:.1f}MB')

def sound_parts(out, prefix, clips):
    part, size, f = 0, 1e99, None
    for p in clips:
        if size + p.stat().st_size > ROOM:
            if f: f.close()
            part, size = part + 1, 0
            f = zipfile.ZipFile(out / f'{prefix}_{part}.zip', 'w', zipfile.ZIP_STORED)
        f.write(p, f'training_audio/{p.name}'); size += p.stat().st_size
    if f: f.close()
    print('소리 묶음', part, '개')

def clip_of(have, row):
    """정답 행의 소리 조각. 1.0.2 앞 버전의 앱 검토는 시작 시각의 소수점까지 이름에 넣었으므로 1초 안에서 찾음"""
    want = max(0, sec(row['시작']) - .5)
    near = [(s - want, p) for s, p in have.get(row['파일'], []) if -.001 <= s - want < .999]
    return min(near)[1] if near else None

def main(out, clips=False, request=False):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    ver = re.search(r'^VERSION = "([\d.]+)"', (PROG / 'gui.py').read_text(encoding='utf-8'), re.M)[1]
    stem = f'asmr_{"분석요청" if request else "program"}_v{ver}'
    files = [p for p in sorted(PROG.rglob('*')) if wanted(p)]
    write(out, stem, files)
    folder = BASE / 'training_audio'
    if clips: sound_parts(out, f'asmr_training_audio_v{ver}', sorted(folder.glob('*@*.m4a')))
    if request:                                     # 특징(wavefeat.py)을 바꾸려면 틀린 것만이 아니라 모든 정답 구간의 소리가 필요
        clips_now = have_clips(folder)
        found = [clip_of(clips_now, r) for r in answers() if not r['파일'].startswith('기본')]   # '기본' = 배포본에 든 학습 자료(소리 없음)
        have = [p for p in found if p]
        sound_parts(out, f'asmr_분석요청_소리_v{ver}', have)
        print(f'정답 구간 {len(found)}개 중 {len(have)}개의 소리를 담음')
        if len(have) < len(found): print(f'(소리가 없는 {len(found) - len(have)}개: 예전에 받은 asmr_training_audio zip 을 같이 올리거나, training 폴더에 한 번 풀어 두세요)')

if __name__ == '__main__':
    main(sys.argv[1], '--clips' in sys.argv, '--request' in sys.argv)
