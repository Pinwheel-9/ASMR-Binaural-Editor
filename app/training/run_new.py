"""새 녹음을 받았을 때 맨 먼저. 특징을 뽑고, 프로그램을 파형 판정 끔(개선48 방식)·켬으로 실제 실행해 data 에 더함.
   python run_new.py 음원폴더        (ffmpeg·모델 필요. 14분 파일당 몇 분)
   다음: python make_page.py 음원폴더"""
import hashlib, json, re, sys, time
import numpy as np
from common import *

def main():
    import wavefeat
    files = audio_files(sys.argv[1])
    grid, vec = dict(np.load(DATA / 'grid.npz')), dict(np.load(DATA / 'ced.npz'))
    load = lambda n: json.loads((DATA / n).read_text(encoding='utf-8'))
    base, licks = load('base38.json'), load('licks.json')
    names = json.loads((BASE / 'names.json').read_text(encoding='utf-8'))
    h = hashlib.md5((PROG / 'wave_model.npz').read_bytes()).hexdigest()
    cur = load('current.json') if (DATA / 'current.json').exists() else {}
    if cur.get('model') != h: cur = dict(model=h, files={})
    sizes, ver = load('sizes.json'), grid_versions()
    t0 = time.time()
    for no, (k, path) in enumerate(files.items(), 1):
        head = f'[{no}/{len(files)}]'
        print(head, k, '- 음원 푸는 중', flush=True)
        x48 = decode(path, 48000)
        if len(x48) < 48000*20: print('20초보다 짧아 건너뜀', k); continue
        if ver.get(k) != feature_version():                    # 처음이거나 wavefeat.py 가 바뀜
            x16 = decode(path, 16000); n = len(x48)//96000 - 1
            F, V = np.full((n, wavefeat.SIZE), np.nan, np.float32), np.zeros((n, 527), np.float16)
            print(head, '소리 특징 뽑는 중', flush=True)
            for i in range(n):
                print(f'@@{100*(i + 1)//n} 소리 특징', flush=True)
                seg = x48[i*96000:i*96000 + 192000]
                if 10*np.log10((np.asarray(seg, np.float64)**2).mean(0).max() + 1e-12) > -55:
                    F[i] = wavefeat.features(seg); V[i] = ced(x16[i*32000:i*32000 + 64000])
            grid[k], vec[k] = F, V
            licks[k] = lick_info(x48, params())
            names[k] = re.sub(r'^[0-9a-f]{8}-', '', Path(path).name)
            sizes[k] = Path(path).stat().st_size
            ver[k] = feature_version()
        if k not in base or base[k].get('rule_only'):
            print(head, '편집 흐름 확인 1/2 (말소리 분석 포함, 오래 걸림)', flush=True)
            base[k] = run_program(path, k, params(wave_on=False))
        print(head, '편집 흐름 확인 2/2 (파형 판정 켬)', flush=True)
        cur['files'][k] = run_program(path, k, params(wave_on=True))
        # 파일 하나 끝날 때마다 저장(중간에 끊겨도 다시 실행하면 이어짐)
        np.savez_compressed(DATA / 'grid.npz', **grid); np.savez_compressed(DATA / 'ced.npz', **vec)
        for n, d in (('base38.json', base), ('licks.json', licks), ('current.json', cur), ('sizes.json', sizes), ('grid_ver.json', ver)):
            (DATA / n).write_text(json.dumps(d, ensure_ascii=False), encoding='utf-8')
        (BASE / 'names.json').write_text(json.dumps(names, ensure_ascii=False, indent=1), encoding='utf-8')
        print('완료', k, f'남는 초 끔 {kept_seconds(base[k]):.0f} → 켬 {kept_seconds(cur["files"][k]):.0f}', flush=True)
        if no < len(files): print(f'{head} 끝. 남은 시간 약 {(time.time() - t0)/no*(len(files) - no)/60 + 1:.0f}분', flush=True)

def kept_seconds(d):
    t = np.arange(.05, d['dur'], .1); gone = np.zeros(len(t), bool)
    for a, b in d['rm']: gone |= (t >= a) & (t < b)
    return (~gone).sum()/10

if __name__ == '__main__':
    main()
