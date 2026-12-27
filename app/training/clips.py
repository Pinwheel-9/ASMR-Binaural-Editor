"""정답지 구간만 원본에서 잘라 'training_audio' 으로 보관(다시 압축하지 않고 그대로 복사).
파형 특징(wavefeat.py)을 바꾸려면 정답 구간의 소리가 있어야 해서, 새 정답이 생길 때마다 만들어 둠.
   python clips.py 음원폴더 [저장폴더=training/training_audio]     이미 있는 구간은 건너뜀
파일 이름이 '짧은이름@시작밀리초.m4a' 라서 따로 목록이 필요 없음"""
import subprocess, sys
from common import *

def have_clips(folder):
    out = {}
    for p in Path(folder).rglob('*@*.m4a'):
        k, ms = p.stem.rsplit('@', 1)
        out.setdefault(k, []).append((int(ms)/1000, p))
    return out

def cut(path, k, s, e, dst=None):
    """원본의 s~e 초(앞뒤 0.5초 여유)를 잘라 저장"""
    dst = Path(dst or BASE / 'training_audio'); dst.mkdir(parents=True, exist_ok=True)
    start = max(0, s - .5); ms = int(round(start*1000))
    codec = ['-c:a', 'copy'] if Path(path).suffix.lower() == '.m4a' else ['-c:a', 'aac', '-b:a', '256k']
    subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-y', '-ss', f'{ms/1000:.3f}', '-i', str(path), '-t', f'{e - start + .5:.3f}', '-vn', *codec, str(dst / f'{k}@{ms}.m4a')], check=True)

def main(src, dst):
    dst = Path(dst); dst.mkdir(parents=True, exist_ok=True)
    files = {k: f for k, f in audio_files(src).items() if '@' not in f.stem}
    missing, n = set(), 0
    for r in answers():
        k, s, e = r['파일'], sec(r['시작']), sec(r['끝'])
        start = max(0, s - .5)
        if (dst / f'{k}@{int(round(start*1000))}.m4a').exists(): continue
        if k not in files: missing.add(k); continue
        cut(files[k], k, s, e, dst); n += 1
    print('새로 자른 구간', n, '→', dst)
    if missing: print(f'(이번 폴더에 없는 예전 음원 {len(missing)}개는 건너뜀. 그 구간은 이미 나눠 준 training_audio에 있으니 다시 달라고 하지 말 것)')

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else BASE / 'training_audio')
