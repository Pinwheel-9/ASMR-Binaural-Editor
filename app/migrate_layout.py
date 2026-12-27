"""예전 배치(모든 파일이 바깥에 있던 것)에서 app 폴더로 사용자 자료를 옮기고 옛 파일을 지움. 옛 자료가 우선."""
import os, sys
from pathlib import Path
APP = Path(__file__).resolve().parent
ROOT = APP.parent
FOLDERS = ('training', 'logs', 'learning', 'models', 'ffmpeg', 'language')
DATA = ('params.json', 'params.json.bak', 'presets.json', 'queue.json', 'answers.csv', 'wave_model.npz', 'wave_model.prev.npz',
        'ear_model.npz', 'language_setting.txt', 'ffmpeg_path.txt')
OLD = ('build.py', 'detect.py', 'dpi.py', 'ear.py', 'ear_ranges.py', 'i18n.py', 'learn_run.py', 'learn_ui.py', 'learned.py', 'learned.json',
       'migrate.py', 'music.py', 'player.py', 'review.py', 'test_fixes.py', 'transcribe.py', 'wavefeat.py', 'icon.ico', '.gitignore',
       'setup_tools.bat', 'Learn_Setup.bat', 'Split_Audio.bat', 'Transcribe.bat', 'Learn3_Request_Analysis.bat',
       'USAGE.ko.txt', 'USAGE.txt', 'TRAINING.txt', 'THIRD_PARTY_NOTICES.txt',
       'gui.py')   # gui.py 가 '예전 배치' 표시라 맨 끝에 지움

def move(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    os.replace(src, dst)

def main():
    if not (ROOT / 'gui.py').exists(): return
    print('Moving your settings and training results into the app folder...')
    for name in FOLDERS:
        for f in sorted((ROOT / name).rglob('*')):
            if not f.is_file(): continue
            dst = APP / f.relative_to(ROOT)
            if f.suffix in ('.py', '.pyc') or (name == 'language' and dst.exists()): f.unlink()   # 새 코드·번역은 그대로 둠
            else: move(f, dst)
    for f in [ROOT / n for n in DATA] + sorted(ROOT.glob('*.done')):
        if f.exists(): move(f, APP / f.name)
    for n in OLD:
        (ROOT / n).unlink(missing_ok=True)
    for name in FOLDERS + ('__pycache__',):
        top = ROOT / name
        for f in top.rglob('*.pyc'): f.unlink()
        for d in sorted((p for p in top.rglob('*') if p.is_dir()), reverse=True) + [top]:
            try: d.rmdir()
            except OSError: pass

if __name__ == '__main__':
    try:
        main()
    except OSError as e:
        sys.exit(f'Could not move files ({e}). Close the editor and other programs using this folder, then run again.')
