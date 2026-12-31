"""PC판 build.py 를 그대로 부름. 말소리 인식·소리 분류는 sherpa_onnx.py 를 거쳐 안드로이드 라이브러리를 씀."""
import contextlib, io, json, os, sys, tempfile, time, traceback
from pathlib import Path
from unittest.mock import MagicMock
for _m in ("tkinter", "tkinter.ttk", "tkinter.font", "tkinter.messagebox", "tkinter.filedialog", "tkinter.simpledialog"):
    sys.modules[_m] = MagicMock()          # 안드로이드에는 tkinter 가 없음
import detect, build

class Log(io.StringIO):                          # '@@진행률 단계' 줄을 화면으로 보냄
    cb = None
    def __init__(self):
        super().__init__(); self.marks = [(time.time(), '준비(소리 풀기 등)')]     # 단계가 바뀐 시각
    def write(self, s):
        if s.startswith('@@'):
            name = s[2:].strip().partition(' ')[2]
            if name != self.marks[-1][1]: self.marks.append((time.time(), name))
            if self.cb is not None: self.cb.step(s[2:].strip())
        return super().write(s)
    def times(self):                             # 단계별로 걸린 시간
        total = {}
        for (t, name), (u, _) in zip(self.marks, self.marks[1:] + [(time.time(), '')]): total[name] = total.get(name, 0) + u - t
        return '\n'.join(f'{n} {v:.0f}초' for n, v in total.items() if v >= 1)

def run(src, out, work, ffmpeg, models, cb=None):
    os.environ['ASMR_GUI'] = '1'
    detect.HERE = build.HERE = Path(models).parent     # 'models' 폴더를 찾는 위치
    Path(work).mkdir(parents=True, exist_ok=True)
    tempfile.tempdir = os.environ['TMPDIR'] = str(work)   # 기본 임시 폴더는 캐시를 비울 때 지워짐
    if ffmpeg:                                   # APK 안의 libffmpeg.so 를 'ffmpeg' 이름으로 연결
        link = Path(work)/'ffmpeg'
        if link.is_symlink(): link.unlink()
        link.symlink_to(ffmpeg)
        os.environ['PATH'] = str(work) + os.pathsep + os.environ.get('PATH', '')
    P = json.loads((Path(build.__file__).parent/'params.json').read_text('utf-8-sig'))
    P.update(use_gpu=False, threads=4)
    params = Path(work)/'params.json'; params.write_text(json.dumps(P), 'utf-8')
    sys.argv = ['build.py', '--mode', 'full', '--source', str(src), '--out', str(out),
                '--format', 'm4a', '--temp', str(work), '--params', str(params)]
    log = Log(); log.cb = cb
    try:
        with contextlib.redirect_stdout(log), contextlib.redirect_stderr(log): build.main()
    except BaseException:
        raise RuntimeError(log.getvalue()[-1500:] + '\n' + traceback.format_exc()[-1500:])
    made = sorted(Path(out).rglob('*.m4a'), key=lambda f: f.stat().st_size)
    if not made: raise RuntimeError('결과 음원이 없습니다.\n' + log.getvalue()[-2000:])
    return str(made[-1]) + '\n' + log.times()
