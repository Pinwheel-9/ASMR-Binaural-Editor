"""저장 공간 정리와 오류 보고 묶음"""
import glob, os, platform, re, shutil, subprocess, sys, tkinter as tk, time, zipfile
from tkinter import filedialog, messagebox, ttk
import i18n, space
from dpi import dp

KINDS = (("cache", "분석 기록 (지우면 다음에 만들 때 다시 분석)"),
         ("preview", "검토 탭의 듣기 조각 (지우면 다시 만들기 전까지 검토에서 들을 수 없음)"),
         ("temp", "중단된 작업이 남긴 임시 파일"))

def size_of(path):
    if os.path.islink(path):
        return 0
    if os.path.isfile(path):
        return os.path.getsize(path)
    total = 0
    for root, _, names in os.walk(path):
        for n in names:
            try:
                total += os.lstat(os.path.join(root, n)).st_size
            except OSError:
                pass
    return total

def human(n):
    return f"{n / 1e9:.1f} GB" if n >= 1e9 else f"{n / 1e6:.1f} MB"

def targets(out, temp=""):
    """{종류: [경로]}. 프로그램이 만든 것이 확실한 것만 고름(원본·결과·설정은 넣지 않음)"""
    found = {k: [] for k, _ in KINDS}

    def inside(folder, pattern="*"):
        return glob.glob(os.path.join(glob.escape(folder), pattern))

    cache = os.path.join(out, "_cache")
    for p in inside(cache):
        if os.path.islink(p):
            continue
        if os.path.isdir(p) and (os.path.exists(os.path.join(p, "source.md5")) or inside(p, "*.segments.json")):
            found["cache"].append(p)
            found["temp"] += inside(p, "_work_*")
    roots = [cache] + ([os.path.join(temp, "ASMR_temp")] if temp else [])
    for root in roots:
        found["temp"] += inside(root, "_spill_*") + inside(root, "_work_*")
    found["temp"] += inside(os.path.join(out, "audio"), "_saving.*")
    found["preview"] = [p for p in inside(os.path.join(out, "_preview")) if not os.path.islink(p)]
    return found

def remove(paths):
    """(비운 바이트, 지우지 못한 수)"""
    freed = failed = 0
    for p in paths:
        if not os.path.lexists(p):
            continue
        before = size_of(p)
        try:
            if os.path.isdir(p) and not os.path.islink(p):
                shutil.rmtree(p)
            else:
                os.remove(p)
            freed += before
        except OSError:
            failed += 1
            freed += before - (size_of(p) if os.path.exists(p) else 0)
    return freed, failed

def cleanup_dialog(app, out):
    if app.proc is not None:
        return messagebox.showwarning("알림", "지금 만드는 중입니다. 끝난 뒤에 해 주세요.")
    found = targets(out, space.load(app.base)["temp"])
    sizes = {k: sum(map(size_of, v)) for k, v in found.items()}
    if not any(found.values()):
        return messagebox.showinfo("저장 공간 정리", "지울 것이 없습니다.")
    win = tk.Toplevel(app)
    win.title("저장 공간 정리"); win.resizable(False, False); win.transient(app)
    body = ttk.Frame(win, padding=16); body.pack(fill="both", expand=True)
    picks = {}
    for kind, label in KINDS:
        picks[kind] = tk.BooleanVar(win, value=kind == "temp")
        ttk.Checkbutton(body, variable=picks[kind], text=i18n.tr(label) + "  —  " + human(sizes[kind])).pack(anchor="w", pady=2)
    ttk.Label(body, text="원본 음원, 완성한 음성, 설정과 학습 결과는 지우지 않습니다.", wraplength=dp(520)).pack(anchor="w", pady=(10, 0))

    def go():
        if app.proc is not None:
            return messagebox.showwarning("알림", "지금 만드는 중입니다. 끝난 뒤에 해 주세요.", parent=win)
        chosen = [p for k, _ in reversed(KINDS) if picks[k].get() for p in found[k]]
        if not chosen:
            return
        app.silence()                       # 듣던 조각을 놓아야 지울 수 있음
        freed, failed = remove(chosen)
        win.destroy()
        app.refresh()
        text = i18n.tr(f"{human(freed)} 비웠습니다.")
        if failed:
            text += "\n" + i18n.tr(f"{failed}개는 다른 프로그램이 쓰고 있어 지우지 못했습니다.")
        messagebox.showinfo("저장 공간 정리", text)

    bar = ttk.Frame(body); bar.pack(fill="x", pady=(14, 0))
    ttk.Button(bar, text="닫기", command=win.destroy).pack(side="right")
    ttk.Button(bar, text="지우기", command=go).pack(side="right", padx=(0, 8))
    win.bind("<Escape>", lambda e: win.destroy())
    win.wait_visibility(); win.grab_set()
    return win

def scrub(text):
    """로그에 남은 사용자 폴더 이름을 가림"""
    home = os.path.expanduser("~")
    if len(home) > 3:
        for h in {home, home.replace("\\", "/"), home.replace("\\", "\\\\")}:
            text = re.sub(re.escape(h), "~", text, flags=re.I)
    return re.sub(r"([\\/]+(?:Users|home)[\\/]+)[^\\/\r\n\"']+", r"\1user", text, flags=re.I)

def first_line(cmd):
    try:
        flags = dict(creationflags=subprocess.CREATE_NO_WINDOW) if sys.platform.startswith("win") else {}
        r = subprocess.run(cmd, capture_output=True, timeout=15, **flags)
        return r.stdout.decode("utf-8", "replace").strip().splitlines()[0] if not r.returncode else "?"
    except (OSError, IndexError, subprocess.SubprocessError):
        return "?"

def info_text(base, version):
    from importlib import metadata
    lines = [f"ASMR Binaural Editor v{version}", platform.platform(), f"Python {platform.python_version()}",
             first_line(["ffmpeg", "-version"]), "GPU: " + first_line(["nvidia-smi", "--query-gpu=name,driver_version", "--format=csv,noheader"]),
             f"CPU: {os.cpu_count()}", f"storage: {space.load(base)['work']}", f"language: {i18n.code}"]
    for name in ("numpy", "sherpa-onnx"):
        try:
            lines.append(f"{name} {metadata.version(name)}")
        except metadata.PackageNotFoundError:
            lines.append(f"{name} (not installed)")
    ram = space.free_ram()
    if ram:
        lines.append(f"free RAM: {ram / 1e9:.1f} GB")
    return "\n".join(lines) + "\n"

def write_report(dest, base, version, log_dir, out):
    """최근 로그 8개와 최근 결과 3개의 길이·설정 기록. 음원은 넣지 않음"""
    def newest(paths, n):
        return sorted(paths, key=os.path.getmtime, reverse=True)[:n]

    logs = newest(glob.glob(os.path.join(glob.escape(log_dir), "*.log")), 8)
    runs = newest([os.path.dirname(p) for p in glob.glob(os.path.join(glob.escape(out), "*", "source.txt"))], 3)
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("info.txt", scrub(info_text(base, version)))

        def add(path, name):
            try:
                with open(path, encoding="utf-8-sig", errors="replace") as f:
                    z.writestr(name, scrub(f.read()[-2_000_000:]))
            except OSError:
                pass

        for p in logs:
            add(p, "logs/" + os.path.basename(p))
        for n, run in enumerate(runs, 1):
            for name in ("length_report.csv", "params_used.json", "limiter.csv"):
                add(os.path.join(run, name), f"run{n}/{name}")

def report_dialog(app, out, version, log_dir):
    text = ("최근 로그와 실행 기록을 zip 하나로 묶습니다. 음원과 완성한 음성은 넣지 않습니다. "
            "사용자 폴더 이름은 가리지만 음원 파일 이름은 그대로 들어가니 보내기 전에 확인해 주세요.")
    if not i18n._ask(i18n.tr("오류 보고 묶음"), i18n.tr(text), [(i18n.tr("만들기"), True), (i18n.tr("취소"), False)],
                     True, parent=app, icon="question"):
        return
    path = filedialog.asksaveasfilename(title="오류 보고 묶음", defaultextension=".zip", filetypes=[("ZIP", "*.zip")],
                                        initialfile=f"ASMR_report_{time.strftime('%Y%m%d-%H%M')}.zip")
    if not path:
        return
    try:
        write_report(path, app.base, version, log_dir, out)
    except (OSError, ValueError) as e:
        return messagebox.showerror("오류", f"묶음을 만들지 못했습니다: {e}")
    messagebox.showinfo("오류 보고 묶음", f"오류 보고 묶음을 만들었습니다: {path}")
