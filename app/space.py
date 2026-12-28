"""긴 음성 데이터를 둘 곳(램·하드)을 기억하고, 만들기 전에 램과 저장 공간 예상 사용량을 잼"""
import ctypes, json, os, re, shutil, string, subprocess, sys

FILE = "storage.json"
GB = 1e9
RAM_BASE = 1.0                                      # 프로그램과 인식 모델(GB)
RAM_HOUR = {"disk": 0.5, "ram": 3.5}                # 원본 1시간당 램(GB). 실측에 여유를 둔 추정
TEMP_HOUR = {"disk": 5.0, "ram": 1.4}               # 원본 1시간당 임시 파일(GB)
MEDIA_EXT = (".mp4", ".m4a", ".wav", ".flac", ".mp3", ".mkv", ".webm", ".aac", ".ogg", ".opus", ".ts", ".mov", ".flv", ".mka", ".wma")


def load(base):
    try:
        with open(os.path.join(base, FILE), encoding="utf-8") as f:
            data = json.load(f)
        return dict(work="ram" if data.get("work") == "ram" else "disk", temp=str(data.get("temp") or ""))
    except (OSError, ValueError, AttributeError):
        return dict(work="disk", temp="")


def save(base, data):
    with open(os.path.join(base, FILE), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)


def args(base):                                     # build.py 에 넘길 인자
    s = load(base)
    return ["--work", s["work"]] + (["--temp", s["temp"]] if s["temp"] else [])


def free_ram():
    """지금 남은 물리 램(바이트). 알 수 없으면 None"""
    try:
        if sys.platform.startswith("win"):
            class Status(ctypes.Structure):
                _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
                    (n, ctypes.c_ulonglong) for n in ("total", "avail", "tp", "ap", "tv", "av", "ae")]
            s = Status(length=ctypes.sizeof(Status))
            return s.avail if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s)) else None
        with open("/proc/meminfo") as f:
            return int(re.search(r"MemAvailable:\s+(\d+)", f.read())[1]) * 1024
    except (OSError, AttributeError, TypeError):
        return None


def existing(path):                                 # 아직 없는 폴더는 있는 윗 폴더로
    path = os.path.abspath(path)
    while not os.path.exists(path) and os.path.dirname(path) != path:
        path = os.path.dirname(path)
    return path


def free_disk(path):
    try:
        return shutil.disk_usage(existing(path)).free
    except OSError:
        return None


def drive(path):
    return os.path.splitdrive(os.path.abspath(path))[0] or existing(path)


def same_drive(a, b):
    try:
        return os.stat(existing(a)).st_dev == os.stat(existing(b)).st_dev
    except OSError:
        return drive(a) == drive(b)


def drives():
    if not sys.platform.startswith("win"):
        return []
    return [f"{c}:\\" for c in string.ascii_uppercase if free_disk_root(f"{c}:\\") is not None]


def free_disk_root(root):
    try:
        return shutil.disk_usage(root).free
    except OSError:
        return None


def media(paths):                                   # 폴더(나뉘어진 파일)는 안의 음원으로 풀어 씀
    out = []
    for p in paths:
        if os.path.isdir(p):
            out += [os.path.join(p, n) for n in os.listdir(p) if n.lower().endswith(MEDIA_EXT)]
        else:
            out.append(p)
    return out


def seconds(paths):
    """푼 소리의 길이 합. 압축 파일은 용량이 아니라 길이로 사용량이 정해짐"""
    total = 0.0
    flags = dict(creationflags=subprocess.CREATE_NO_WINDOW) if sys.platform.startswith("win") else {}
    for f in media(paths):
        m = None
        try:
            r = subprocess.run(["ffmpeg", "-hide_banner", "-i", f], capture_output=True, timeout=20, **flags)
            m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr.decode("utf-8", "replace"))
        except (OSError, subprocess.SubprocessError):
            pass
        if m:
            total += int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])
        elif os.path.exists(f):
            total += os.path.getsize(f) / 16000     # 길이를 모르면 128kbps 로 어림
    return total


def output_bytes(sec, fmt):
    return sec * {"wav": 192000, "flac": 125000}.get(fmt, 40000)


def estimate(jobs, out, fmt, settings):
    """jobs: 항목마다 음원 경로 목록. (안내 줄, 모자란 것이 있는지). 임시 파일은 항목마다 지워지고 결과는 쌓임"""
    work, temp = settings["work"], settings["temp"] or out
    lengths = [seconds(p) for p in jobs]
    longest, total = max(lengths, default=0), sum(lengths)
    hours = longest / 3600
    ram = (RAM_BASE + RAM_HOUR[work] * hours) * GB
    temp_need = TEMP_HOUR[work] * hours * GB
    out_need = output_bytes(total, fmt)
    have_ram = free_ram()
    lines = [f"가장 긴 항목의 원본 길이: 약 {round(longest / 60)}분",
             f"예상 램: 약 {ram / GB:.1f}GB (지금 남은 램 {have_ram / GB:.1f}GB)" if have_ram is not None else
             f"예상 램: 약 {ram / GB:.1f}GB"]
    short_ram = have_ram is not None and ram > have_ram
    short_disk = False
    if same_drive(temp, out):
        needs = [("예상 저장 공간", temp, temp_need + out_need)]
    else:
        needs = [("임시 저장 공간", temp, temp_need), ("결과 저장 공간", out, out_need)]
    for name, path, need in needs:
        have = free_disk(path)
        if have is None:
            lines.append(f"{name}: 약 {need / GB:.1f}GB")
            continue
        lines.append(f"{name}: 약 {need / GB:.1f}GB ({drive(path)} 남은 공간 {have / GB:.1f}GB)")
        short_disk |= need + GB > have
    if short_ram:
        lines.append("램이 모자랄 수 있습니다.")
        if work == "ram":
            lines.append("설정 > 램·저장 공간에서 하드로 바꾸면 램을 덜 씁니다.")
    if short_disk:
        lines.append("저장 공간이 모자랄 수 있습니다.")
        lines.append("설정 > 램·저장 공간에서 임시 저장 위치를 바꾸거나 파일을 정리해 주세요.")
    return lines, short_ram or short_disk
