"""학습에 같이 쓰는 것, 그리고 분석을 요청할 때 보낼 zip 만들기(Learn3_Request_Analysis.bat → python pc.py request)"""
import os, re, subprocess, sys, threading, time
from pathlib import Path
from common import *

OUT = PROG / 'learning'
import i18n, migrate
migrate.run(PROG)
if not os.environ.get("ASMR_GUI"): i18n.english_console()     # 편집기의 학습에서는 화면 언어로 옮기도록 원문 그대로 보냄
LOG = BASE / 'training_log.txt'
SAVE = (DATA / 'train.npz', DATA / 'train_meta.json', ANSWERS, PROG / 'wave_model.npz', DATA / 'ear.npz', PROG / 'ear_model.npz')   # 답 반영 때 바뀌는 것
NEEDED = ('sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17', 'sherpa-onnx-ced-mini-audio-tagging-2024-04-19')
now = lambda: time.strftime('%m%d_%H%M%S')

def say(text=''):
    print(text, flush=True)
    with open(LOG, 'a', encoding='utf-8') as f: f.write(''.join(i18n.english(x) for x in (text + '\n').splitlines(True)))

def run(script, *args):
    """training의 스크립트를 따로 실행하고 화면과 학습기록에 남김"""
    env = dict(os.environ, PYTHONUTF8='1', PYTHONIOENCODING='utf-8')
    p = subprocess.Popen([sys.executable, '-u', str(BASE / script), *map(str, args)], cwd=BASE, env=env,
                         stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding='utf-8', errors='replace')
    lines, bar = [], False
    state, t0, lock = ['', '시작하는 중'], time.time(), threading.Lock()
    def show():                                             # 진행률 한 줄(경과 시간이 계속 올라가면 살아 있는 것)
        print(f'\r    {state[0]:>3}{"%" if state[0] else " "}  {state[1][:25]:<25} {time.time() - t0:5.0f}초 지남', end='', flush=True)
    def tick():
        nonlocal bar
        while p.poll() is None:
            time.sleep(2)
            with lock:
                if p.poll() is None: show(); bar = True
    threading.Thread(target=tick, daemon=True).start()
    for line in p.stdout:
        if line.startswith('@@'):                            # 진행률은 한 줄에서 숫자만 바뀜(기록에는 안 남김)
            pct, _, msg = line[2:].strip().partition(' ')
            with lock: state[:] = pct, msg; show(); bar = True
            continue
        with lock:
            if bar: print(); bar = False
            say(line.rstrip()); lines.append(line)
    if bar: print()
    if p.wait():
        say(f'\n실패했습니다({script}). training 폴더의 training_log.txt 를 확인해 주세요.')
        sys.exit(1)
    return ''.join(lines)

def clean():
    """해독한 음원(1시간에 약 2GB)은 끝나면 지움. training/training_audio 은 그대로 둠"""
    for f in [*WORK.glob('*.f32'), *WORK.glob('*.part'), *WORK.glob('out/_cache/*/_work_*.f32'), WORK / 'clip.m4a']:
        try: f.unlink()
        except OSError: pass

def open_it(path):
    if hasattr(os, 'startfile'): os.startfile(path)

def no_quick_edit():
    """윈도우 창을 클릭하면 '선택' 상태가 되어 키를 누를 때까지 멈추는 것(빠른 편집)을 끔"""
    if os.name != 'nt': return
    try:
        import ctypes
        from ctypes import wintypes
        k = ctypes.windll.kernel32
        k.CreateFileW.restype = wintypes.HANDLE
        h = wintypes.HANDLE(k.CreateFileW('CONIN$', 0xC0000000, 3, None, 3, 0, None))     # 입력이 NUL 이어도 창을 잡음
        mode = wintypes.DWORD()
        if k.GetConsoleMode(h, ctypes.byref(mode)): k.SetConsoleMode(h, (mode.value & ~0x40) | 0x80)
    except Exception:
        pass

def version():
    m = re.search(r'^VERSION = "([\d.]+)"', (PROG / 'gui.py').read_text(encoding='utf-8'), re.M)
    return f'v{m[1]}' if m else ''

def request():
    say(f'===== 분석 요청 만들기 {time.strftime("%Y-%m-%d %H:%M")} =====')
    folder = OUT / 'analysis_request'
    for f in folder.glob('*.zip'): f.unlink()
    say('1/2 지금 성적 확인 중 (몇 분). 아래 % 가 올라갑니다. 창 안을 클릭하면 멈출 수 있으니, 멈춘 것 같으면 Enter 를 누르세요.')
    run('train.py', '--check')
    say('2/2 올릴 zip 만드는 중')
    run('pack.py', folder, '--request')
    say(f'\n{folder} 에 분석용 zip 을 만들었습니다.\n'
        '음원 조각과 파일 이름이 들어 있으니 공개된 곳에 올리지 말고, 믿을 수 있는 사람에게만 보내 주세요.\n'
        '고친 zip 을 받아 덮어쓰기 전까지는 편집기의 학습을 돌리지 마세요(그 결과가 사라집니다).')
    open_it(folder)

if __name__ == '__main__':
    no_quick_edit()
    print(version(), flush=True)
    request()
