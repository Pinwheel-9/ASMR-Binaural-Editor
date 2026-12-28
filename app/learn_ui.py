"""GUI 안의 학습 화면. 검토 후(검토 목록의 행)와 검토 전(새로 분석한 문항)이 같은 창을 씀. numpy 없이 돎."""
import array, json, os, random, shutil, subprocess, sys, tempfile, time, wave, zipfile
import tkinter as tk
from tkinter import font as tkfont, messagebox, simpledialog, ttk
import i18n
import review

from dpi import dp, fit_window
BASE = os.path.dirname(os.path.abspath(__file__))
WORKDIR = os.path.join(BASE, "training")
PENDING = os.path.join(WORKDIR, "_questions.json")      # 검토 전 문항(답하다 닫아도 이어서)
DRAFT = os.path.join(WORKDIR, "_question_answers.json")          # 검토 후에 답하고 아직 반영하지 않은 것
LABELS = review.NAMES[:11]
EAR_ASK = ("손+미미나메", "미미나메만", "복수 사운드")
SEC = 6


def read_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def write_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)


def space_key(app):
    """누른 단추에 포커스가 남아 스페이스바가 그 단추를 다시 누르던 것을 막고, 재생/일시정지로 씀"""
    def press(e):
        top = e.widget.winfo_toplevel()
        if isinstance(top, LearnWindow):
            top.toggle()
        elif top is app and app.nb.select() == str(app.review_tab):
            app.play_pause()
        elif not e.widget.instate(["disabled"]):
            e.widget.invoke()
        return "break"
    for cls in ("TButton", "TCheckbutton", "TRadiobutton", "TMenubutton"):
        app.bind_class(cls, "<space>", press if cls != "TMenubutton" else
                       lambda e: press(e) if app.nb.select() == str(app.review_tab) else None)


def available(app):
    if os.path.exists(os.path.join(WORKDIR, "train.py")):
        return True
    messagebox.showwarning("학습", "'training' 폴더가 없어 학습할 수 없습니다.", parent=app)
    return False


def stale():
    """정답지에 복수 사운드(지움) 답이 있는데 지금 모델이 아직 배우지 않았으면 True (새 답이 없어도 다시 학습)"""
    try:
        with open(os.path.join(BASE, "answers.csv"), encoding="utf-8-sig") as f:
            if ",모르겠음," not in f.read():
                return False
        with zipfile.ZipFile(os.path.join(BASE, "wave_model.npz")) as z:
            return "mix".encode("utf-32-le") not in z.read("classes.npy")
    except (OSError, KeyError, zipfile.BadZipFile):
        return False


def restore(mark="_learning.txt"):
    """학습 전에 복사해 둔 파일로 되돌림. 되돌렸으면 True"""
    path = os.path.join(WORKDIR, mark)
    try:
        with open(path, encoding="utf-8") as f:
            back = f.read().strip()
        data = os.path.join(WORKDIR, "data")
        where = {"answers.csv": BASE, "wave_model.npz": BASE, "ear_model.npz": BASE,
                 "train.npz": data, "train_meta.json": data, "ear.npz": data}
        for name, folder in where.items():
            if os.path.exists(os.path.join(back, name)):
                shutil.copy2(os.path.join(back, name), os.path.join(folder, name))
        os.remove(path)
        return True
    except OSError:
        return False


def undo(app):
    if app.proc is not None or not available(app):
        return
    if messagebox.askyesno("학습 되돌리기", "마지막 학습 전 상태로 되돌릴까요?", parent=app):
        done = restore("_last_training.txt")
        messagebox.showinfo("학습 되돌리기", "되돌렸습니다. 다시 만들면 적용됩니다." if done else "되돌릴 학습이 없습니다.", parent=app)


def run(app, job, label, done):
    """learn_run.py 를 [시작]과 같은 방식으로 실행(진행률·중단·로그)"""
    path = os.path.join(WORKDIR, "_learn_jobs.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(job, f, ensure_ascii=False)
    app.label, app.stopped, app.on_done = label, False, done
    app.silence(); app.nb.select(app.log_tab); app.log.delete("1.0", "end"); app.start_log()
    app.launch(app.base_cmd()[:2] + [os.path.join(BASE, "learn_run.py"), path])


# ---------------------------------------------------------------- 검토 후
SURE_GAP = 0.1                     # 이만큼 안에서 맞으면 "확실". 자동으로 담는 문항의 약 1/4 을 여기서 확인받음
DOUBT, DOUBT_MAX = 0.3, 30        # 프로그램 판정과 학습 모델이 이만큼 어긋나면 '애매', 한 번에 담는 최대 개수


def learned_marks():
    """이미 배운 구간: (음원 → 짧은 이름 함수, {이름: [(시작, 끝, 소리)]})"""
    try:
        if WORKDIR not in sys.path:
            sys.path.insert(0, WORKDIR)
        import common
        out = {}
        for r in common.answers():
            out.setdefault(r["파일"], []).append((common.sec(r["시작"]), common.sec(r["끝"]), r["소리"]))
        return common.key, out
    except (ImportError, OSError, KeyError, ValueError):
        return None, {}


def review_items(app):
    """① 내가 바꾼 판정(저장된 기록) ② 지금 고른 행 ③ 애매한 행. 행이 다시 나뉘어도 ①은 남음"""
    segs, labels = app.read_segs(), app.labels()
    key, marks = learned_marks()
    out = []

    def add(who, a, b, why, label, guess="", middle=False):
        length = b - a
        starts = [a + SEC * i for i in range(int(length // SEC))] or [a - (SEC - length) / 2]
        if middle:
            starts = [a + (length - SEC) / 2]
        for t in starts:
            for path, start, dur in app.sources.get(who, []):
                if not (start <= t + SEC / 2 < start + dur and dur >= SEC):
                    continue
                local = round(min(max(t - start, 0), dur - SEC), 1)
                if any(x["path"] == path and abs(x["start"] - local) < 3 for x in out):
                    continue
                known = next((l for s, e, l in marks.get(key(path), []) if min(e, local + SEC) - max(s, local) >= 4),
                             None) if key else None
                if known and why == "애매":
                    continue
                out.append(dict(path=path, start=local, who=who, shown=local + start, why=why, guess=guess,
                                known=known, label=label or known))

    def overlap(r, a, b):
        return max(0.0, min(r["b"], b) - max(r["a"], a))

    for a, b, kind, who in sorted(labels, key=lambda v: (v[3], v[0])):
        near = [r for r in app.items if r["who"] == who and overlap(r, a, b) > 0]
        on = sum(overlap(r, a, b) * (1 if r["on"] else -1) for r in near) > 0
        inc = review.included(segs, dict(who=who, a=a, b=b, k=kind, on=on))
        sure = kind in LABELS and kind != review.SKIP and review.RULE[kind] == inc and b - a >= 3
        add(who, a, b, "내가 바꿈", kind if sure else None, f"내 판정: {kind} · {'포함' if inc else '미포함'}")
    doubt = []
    for r in app.items:                       # 구간 칸을 직접 고친 행(판정 기록이 없는 것)
        if review.included(segs, r) != r["on"]:
            add(r["who"], r["a"], r["b"], "내가 바꿈", None, f"프로그램 판정: {r['k']}")
    for r in app.picked():
        kind = review.label_of(labels, r)
        sure = kind in LABELS and kind != review.SKIP and review.RULE[kind] == review.included(segs, r) and r["b"] - r["a"] >= 4
        add(r["who"], r["a"], r["b"], "선택", kind if sure else None, f"판정: {kind}")
    for r in app.items:
        k, p = r["k"], r.get("p")
        if k not in LABELS or k == "미미후" or r["b"] - r["a"] < 3:
            continue
        score = abs(review.RULE[k] - p) if p is not None else 0
        if "애매" in r["note"]:
            score = max(score, 0.5)
        if score >= DOUBT:
            chance = "" if p is None else f" · 살릴 확률 {p:.0%}"
            doubt.append((score, r, f"프로그램 판정: {k}{chance}"))
    before = len(out)
    for _, r, text in sorted(doubt, key=lambda v: -v[0]):
        if len(out) - before >= DOUBT_MAX:
            break
        add(r["who"], r["a"], r["b"], "애매", None, text, middle=True)

    # 확실·배운 곳도 섞음: 모델이 자신 있게 틀린 것을 잡고, 배운 답의 실수를 고칠 수 있게
    hard = out[before:]
    del out[before:]
    quota = max(5, round(len(hard) / 3))
    mix = random.Random(len(app.items))               # 다시 열어도 같은 문항
    usable = [r for r in app.items if r["k"] in LABELS and r["k"] != "미미후" and r["b"] - r["a"] >= 3 and "애매" not in r["note"]]

    def balanced(rows):                               # 살림과 지움을 번갈아
        a, b = ([r for r in rows if review.RULE[r["k"]] == v] for v in (True, False))
        mix.shuffle(a); mix.shuffle(b)
        return [r for pair in zip(a, b) for r in pair] + a[len(b):] + b[len(a):]

    def take(rows, why, n):
        start = len(out)
        for r in rows:
            if len(out) - start >= n:
                break
            size = len(out)
            add(r["who"], r["a"], r["b"], why, None, f"프로그램 판정: {r['k']}", middle=True)
            if len(out) > size and bool(out[-1]["known"]) != (why == "배움"):
                out.pop()

    take(balanced(usable), "배움", quota // 3)
    sure = [r for r in usable if r["k"] != review.SKIP and r.get("p") is not None and abs(review.RULE[r["k"]] - r["p"]) <= SURE_GAP]
    take(balanced(sure), "확실", quota - (len(out) - before))
    easy = out[before:]
    del out[before:]
    for i, x in enumerate(easy):                      # 애매한 것 3개마다 하나
        hard.insert(min(len(hard), i * 4 + 3), x)
    return out + hard


def after_review(app):
    if app.proc is not None or not available(app):
        return
    items = review_items(app)
    if not items:
        return messagebox.showinfo("학습", "먼저 [검토] 탭에서 판정을 바꾸거나, 배울 행을 골라 주세요.", parent=app)
    LearnWindow(app, items, "review")


# ---------------------------------------------------------------- 검토 전
def before_review(app):
    if app.proc is not None or not available(app):
        return
    if os.path.exists(PENDING):
        answer = messagebox.askyesnocancel("검토 전 학습", "답하던 문항이 있습니다. 이어서 할까요?\n(아니요: 버리고 새로 분석)", parent=app)
        if answer is None:
            return
        if answer:
            return open_pending(app)
    ids = app.qtree.selection() or ([app.view] if app.view else [])
    files, jobs = [], [app.job(i) for i in ids if app.job(i)]
    for job in jobs:
        for p in job["paths"]:
            if os.path.isdir(p):
                files += [os.path.join(d, n) for d, _, names in os.walk(p) for n in sorted(names)]
            else:
                files.append(p)
    if not files:
        return messagebox.showwarning("학습", "대기열에서 학습할 항목을 골라 주세요.", parent=app)
    files = list(dict.fromkeys(files))          # 같은 음원을 여러 번 넣었어도 한 번만
    want = simpledialog.askinteger("검토 전 학습", "몇 문항을 물어볼까요?\n(분석은 14분 파일 하나에 몇 분 걸립니다)",
                                   initialvalue=30, minvalue=5, maxvalue=100, parent=app)
    if not want:
        return
    if os.path.exists(PENDING):
        os.remove(PENDING)

    def done(ok):
        if ok and os.path.exists(PENDING):
            open_pending(app)
        elif ok:
            messagebox.showinfo("학습", "새로 물을 구간이 없습니다.", parent=app)
    run(app, dict(task="prepare", files=files, want=want, pending=PENDING), "검토 전 분석", done)


def open_pending(app):
    try:
        with open(PENDING, encoding="utf-8") as f:
            items = [i for i in json.load(f) if os.path.exists(i["path"])]
    except (OSError, ValueError):
        items = []
    if items:
        LearnWindow(app, items, "new")
    else:
        messagebox.showinfo("학습", "이어서 답할 문항이 없습니다.", parent=app)


def explain(guess):                    # "프로그램 판정: 종류 · 살릴 확률 97%" 를 조각마다 번역
    def part(p):
        head, sep, tail = p.partition(": ")
        if sep:
            return f"{i18n.tr(head)}: {i18n.tr(review.shown(tail))}"
        head, sep, tail = p.rpartition(" ")
        if head == "살릴 확률":
            return f"{i18n.tr(head)} {tail}"
        return i18n.tr(p)
    return " · ".join(map(part, guess.split(" · ")))


class LearnWindow(tk.Toplevel):
    def __init__(self, app, items, source):
        super().__init__(app)
        app.silence()
        self.app, self.items, self.source = app, items, source
        self.at, self.data, self.player, self.began, self.pos = 0, b"", None, 0, 0.0
        self.opened = False
        self.load_draft()
        self.title("학습 · " + ("검토 후" if source == "review" else "검토 전"))
        self.transient(app)
        left = ttk.Frame(self); left.pack(side="left", fill="y", padx=10, pady=10)
        self.tree = ttk.Treeview(left, columns=("t", "w", "a"), show="headings", selectmode="browse", height=12)
        font = tkfont.nametofont("TkDefaultFont")          # 열 너비는 화면 언어의 가장 긴 글자에 맞춤
        longest = dict(w=[i18n.tr(s) for s in ("새 문항", "애매", "확실", "배움", "내가 바꿈", "선택")],
                       a=[f'{i18n.tr(review.shown(n))} {i18n.tr("(배움)")}' for n in LABELS])
        extra = 0
        for c, t, w in (("t", "구간", 100), ("w", "종류", 80), ("a", "답", 130)):
            width = max([dp(w)] + [font.measure(s) + dp(14) for s in longest.get(c, ())])
            extra += width - dp(w)
            self.tree.heading(c, text=t); self.tree.column(c, width=width, anchor="center", stretch=False)
        extra = round(extra * 100 / dp(100))              # fit_window 는 배율 100% 기준 값을 받음
        fit_window(self, 1040 + extra, 690, 960 + extra, 675)     # 넓어진 열만큼 창도 넓힘
        bar = ttk.Scrollbar(left, command=self.tree.yview); self.tree.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y"); self.tree.pack(side="left", fill="y")
        for i in range(len(items)):
            self.tree.insert("", "end", iid=str(i))
            self.row(i)
        self.tree.bind("<<TreeviewSelect>>", lambda e: self.show(int(self.tree.selection()[0])))
        main = ttk.Frame(self); main.pack(side="left", fill="both", expand=True, padx=(0, 10), pady=10)
        self.head = ttk.Label(main, justify="left"); self.head.pack(anchor="w")
        if source == "review" and app.items and not any("p" in r for r in app.items):
            ttk.Label(main, foreground="#D9730D",
                      text="[시작]을 한 번 다시 누르면 애매한 곳이 확률순으로 담깁니다.").pack(anchor="w")
        self.wave = tk.Canvas(main, height=dp(140), bg="white", highlightthickness=1, highlightbackground="#CBD2DC")
        self.wave.pack(fill="x", pady=6)
        self.wave.bind("<Button-1>", lambda e: self.play(e.x / max(1, self.wave.winfo_width())))
        self.wave.bind("<Configure>", lambda e: self.draw())
        r = ttk.Frame(main); r.pack(fill="x")
        self.play_btn = ttk.Button(r, text="▶ 재생", width=-12, command=self.toggle); self.play_btn.pack(side="left")
        ttk.Button(r, text="■ 정지", command=self.stop_sound).pack(side="left", padx=6)
        ttk.Label(r, text="재생 음량").pack(side="left", padx=(8, 4))
        ttk.Scale(r, from_=0, to=100, variable=app.play_vol, length=dp(120)).pack(side="left")
        self.vol_text = ttk.Label(r, width=-5); self.vol_text.pack(side="left", padx=4)
        self.auto = tk.BooleanVar(value=True)
        ttk.Checkbutton(r, text="옮기면 자동 재생", variable=self.auto).pack(side="left", padx=8)
        self.vol_trace = app.play_vol.trace_add("write", self.volume)
        self.volume()
        ttk.Label(main, text="스페이스: 재생/일시정지 · 숫자 1~9, 0: 답 · ← →: 이동 · 파형 위: 왼쪽 / 아래: 오른쪽").pack(anchor="w", pady=(4, 0))
        grid = ttk.Frame(main); grid.pack(fill="x", pady=6)
        order = ("손+미미나메", "미미나메만", "귀 맞춤 키스", "복수 사운드", "미미후",        # 왼쪽 줄: 살림·바람, 1~5
                 "손만", "뇌 핥기·키스", "말소리", "귀 만지기+말", "모르겠음")          # 오른쪽 줄: 지움, 6~9, 0
        for n, name in enumerate(order):
            how = "바람" if name == "미미후" else "살림" if review.RULE[name] else "지움"
            num = (n + 1) % 10
            title = i18n.tr("복수 사운드" if name == "모르겠음" else name)
            ttk.Button(grid, text=f"{num}. {title} ({i18n.tr(how)})", command=lambda v=name: self.answer(v)).grid(
                row=n % 5, column=n // 5, sticky="ew", padx=3, pady=2)
            self.bind(str(num), lambda e, v=name: self.answer(v))
        self.bind("-", lambda e: self.answer(review.SKIP))
        self.bind("<KP_Subtract>", lambda e: self.answer(review.SKIP))
        grid.columnconfigure((0, 1), weight=1)
        if source == "review":
            note = ttk.Label(main, justify="left", foreground="#5B6572", text="'확실'·'배움' 문항(약 25%)은 프로그램이 이미 확신하거나 배운 곳이 실제로 맞는지 다시 확인하는 용도입니다.")
            note.pack(fill="x", pady=(0, 6))
            note.bind("<Configure>", lambda e: note.configure(wraplength=e.width))
        self.ear = tk.StringVar()
        r = ttk.Frame(main); r.pack(fill="x")
        ttk.Label(r, text="미미나메는 어느 쪽?").pack(side="left")
        self.ears = [ttk.Radiobutton(r, text=t, value=v, variable=self.ear, command=self.set_ear)
                     for t, v in (("왼쪽", "왼쪽"), ("오른쪽", "오른쪽"), ("둘 다·모름", ""))]
        for b in self.ears:
            b.pack(side="left", padx=6)
        r = ttk.Frame(main); r.pack(fill="x", pady=6)
        ttk.Button(r, text="◀ 이전", command=lambda: self.go(self.at - 1)).pack(side="left")
        ttk.Button(r, text="건너뛰기 ▶", command=lambda: self.go(self.at + 1)).pack(side="left", padx=6)
        ttk.Button(r, text="답 지우기", command=lambda: self.answer(None)).pack(side="left")
        ttk.Button(r, text=f"-. {i18n.tr(review.shown(review.SKIP))}",
                   command=lambda: self.answer(review.SKIP)).pack(side="right")
        bottom = ttk.Frame(main); bottom.pack(side="bottom", fill="x")
        self.check, self.rebuild = tk.BooleanVar(value=False), tk.BooleanVar(value=True)
        ttk.Checkbutton(bottom, text="정확도 검사까지 (몇 분 더)", variable=self.check).pack(anchor="w")
        ttk.Checkbutton(bottom, text="반영 뒤 바로 다시 만들기", variable=self.rebuild).pack(anchor="w")
        self.count = ttk.Label(bottom); self.count.pack(side="left")
        ttk.Button(bottom, text="학습 반영", style="Go.TButton", command=self.apply).pack(side="right")
        self.bind("<space>", lambda e: (self.toggle(), "break")[1])
        self.bind("<Left>", lambda e: self.go(self.at - 1))
        self.bind("<Right>", lambda e: self.go(self.at + 1))
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.go(next((i for i, x in enumerate(items) if not x.get("label")), 0))
        self.after(400, lambda: setattr(self, "opened", True))
        self.update_idletasks()                 # 좁은 화면: 오른쪽이 잘리지 않게 답 열을 줄임
        need = max(f.winfo_reqwidth() for f in main.winfo_children() if isinstance(f, ttk.Frame))
        over = left.winfo_reqwidth() + need + 30 - min(dp(1040 + extra), self.winfo_screenwidth() - dp(16))
        if over > 0:
            self.tree.column("a", width=max(dp(130), self.tree.column("a", "width") - over))
            self.tree.configure(displaycolumns=("t", "w", "a"))     # 줄인 폭으로 다시 배치
        self.grab_set(); self.focus_set()

    def row(self, i):
        x = self.items[i]
        t = x.get("shown", x["start"])
        who = "" if x["who"] == "원본" else x["who"] + " "
        answer = i18n.tr(review.shown(x["label"])) if x.get("label") else "-"
        if x.get("known") and x.get("label") == x["known"]:
            answer += " " + i18n.tr("(배움)")
        self.tree.item(str(i), values=(f"{who}{review.clock(t)}", x.get("why", "새 문항"), answer))

    def go(self, i):
        i = max(0, min(len(self.items) - 1, i))
        self.tree.selection_set(str(i)); self.tree.see(str(i))

    def show(self, i):
        self.stop_sound()
        self.at, x = i, self.items[i]
        t = x.get("shown", x["start"])
        text = f"{i + 1}/{len(self.items)}  {os.path.basename(x['path'])}   {review.clock(t)} ~ {review.clock(t + SEC)}"
        self.head.configure(text=text + ("\n" + explain(x["guess"]) if x.get("guess") else ""))
        kw = {"creationflags": subprocess.CREATE_NO_WINDOW} if sys.platform.startswith("win") else {}
        try:
            self.data = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-ss", f"{x['start']:.3f}", "-t", str(SEC),
                                        "-i", x["path"], "-vn", "-f", "s16le", "-ac", "2", "-ar", "48000", "-"],
                                       capture_output=True, timeout=30, check=True, **kw).stdout
            self.data = self.data[:len(self.data) // 4 * 4]
        except (OSError, subprocess.SubprocessError):
            self.data = b""
        self.draw(); self.refresh()
        if self.opened and self.auto.get():
            self.play()

    def draw(self):
        c = self.wave
        c.delete("all")
        data, W = array.array("h", self.data), max(200, c.winfo_width())
        step = len(data) / 2 / W
        for ch, mid, color in ((0, dp(38), "#2563C9"), (1, dp(106), "#D9730D")):
            for px in range(W):
                h = max(map(abs, data[int(px * step) * 2 + ch:int((px + 1) * step) * 2:16]), default=0) / 32768 * dp(33)
                c.create_line(px, mid - h, px, mid + h + 1, fill=color)
        if self.pos:
            self.playhead(self.pos)

    def playhead(self, frac):
        x = self.wave.winfo_width() * frac
        self.wave.delete("head")
        self.wave.create_line(x, 0, x, dp(142), width=dp(2), tags="head")

    def volume(self, *_):
        v = self.app.play_vol.get()
        self.vol_text.configure(text=f"{round(v)}%")
        if self.player and sys.platform.startswith("win"):
            self.player.volume = v / 100

    def halt(self):
        self.began = 0
        if self.player:
            (self.player.stop if sys.platform.startswith("win") else self.player.terminate)()
            self.player = None
        self.play_btn.configure(text="▶ 재생")

    def stop_sound(self):
        self.halt()
        self.pos = 0.0
        self.wave.delete("head")

    def toggle(self):
        if not self.began:
            return self.play(self.pos)
        at = min(0.999, (time.time() - self.began) / (len(self.data) / 4 / 48000))
        self.halt()
        self.pos = at
        self.playhead(at)

    def play(self, frac=0.0):
        self.halt()
        rest = self.data[int(len(self.data) // 4 * frac) * 4:]
        if not rest:
            return
        try:
            vol = self.app.play_vol.get() / 100
            if sys.platform.startswith("win"):
                import player
                self.player = player.Player(rest, 2, 48000, vol)
            else:
                scaled = array.array("h", (int(v * vol) for v in array.array("h", rest)))
                path = os.path.join(tempfile.gettempdir(), "asmr_learn.wav")
                with wave.open(path, "wb") as w:
                    w.setnchannels(2); w.setsampwidth(2); w.setframerate(48000); w.writeframes(scaled.tobytes())
                self.player = subprocess.Popen(["ffplay", "-v", "quiet", "-nodisp", "-autoexit", path])
        except (OSError, RuntimeError, wave.Error):
            return
        length = len(self.data) / 4 / 48000
        me = self.began = time.time() - frac * length
        self.play_btn.configure(text="❚❚ 일시정지")

        def move():
            if self.winfo_exists() and self.began == me:
                at = (time.time() - me) / length
                if at < 1:
                    self.playhead(at)
                    self.after(40, move)
                else:
                    self.stop_sound()
        move()

    def refresh(self):
        x = self.items[self.at]
        self.ear.set(x.get("ear", ""))
        ask = x.get("label") in EAR_ASK and x["who"] == "원본"
        for b in self.ears:
            b.state(["!disabled" if ask else "disabled"])
        self.count.configure(text=f"답한 문항 {sum(bool(i.get('label')) for i in self.items)} / {len(self.items)}"
                                  f" · 새로 반영할 것 {len(self.fresh())}")

    def fresh(self):
        return [i for i in self.items if i.get("label") not in (None, "", review.SKIP)
                and (i["label"] != i.get("known") or i.get("ear"))]

    def load_draft(self):
        """검토 후: 답해 두고 닫아도 다시 열면 그대로"""
        if self.source != "review":
            return
        saved = read_json(DRAFT)
        for x in self.items:
            x.update(saved.get(f"{x['path']}|{x['start']}", {}))

    def save(self):
        if self.source == "new":
            write_json(PENDING, self.items)
            return
        saved = read_json(DRAFT)
        for x in self.items:
            k = f"{x['path']}|{x['start']}"
            if x.get("label") and (x["label"] != x.get("known") or x.get("ear")):
                saved[k] = {f: x[f] for f in ("label", "ear") if f in x}
            else:
                saved.pop(k, None)
        write_json(DRAFT, saved)

    def answer(self, name):
        x = self.items[self.at]
        x["label"] = name
        if name not in EAR_ASK:
            x.pop("ear", None)
        self.row(self.at); self.save(); self.refresh()
        if name and not (name in EAR_ASK and x["who"] == "원본"):
            self.go(self.at + 1)

    def set_ear(self):
        self.items[self.at]["ear"] = self.ear.get()
        self.save(); self.go(self.at + 1)

    def close(self):
        self.stop_sound()
        self.app.play_vol.trace_remove("write", self.vol_trace)
        self.destroy()
        if self.app.nb.select() == str(self.app.review_tab):
            self.app.tree.focus_set()
        else:
            self.app.focus_set()

    def apply(self):
        app = self.app
        answers = self.fresh()
        if not answers and not stale():
            return messagebox.showwarning("학습", "새로 반영할 답이 없습니다.", parent=self)
        if app.proc is not None:
            return messagebox.showwarning("학습", "지금 만드는 중입니다. 끝난 뒤에 눌러 주세요.", parent=self)
        rebuild, check, source = self.rebuild.get(), self.check.get(), self.source
        if rebuild and not app.flags["wave_on"].get():
            app.flags["wave_on"].set(True)          # 꺼져 있으면 학습한 것이 반영되지 않음
        self.close()

        def done(ok):
            if not ok:
                if restore():
                    app.append("학습이 끝나지 않아 정답지와 모델을 되돌렸습니다.\n")
                return
            old = PENDING if source == "new" else DRAFT
            if answers and os.path.exists(old):
                os.remove(old)
            paths = {os.path.normcase(a["path"]) for a in answers}
            jobs = [j for j in app.jobs if any(p == q or p.startswith(os.path.join(q, ""))
                    for q in map(os.path.normcase, j["paths"]) for p in paths)]
            for job in jobs:
                job["set"]["wave_on"] = True     # 음원마다의 설정에서도 학습 반영을 켬
                if job["state"] == "완료":
                    app.set_state(job, "다시")
            if rebuild and jobs:
                app.run_build(only=[j["id"] for j in jobs])
        restore()                                   # 지난번에 끊긴 학습이 있으면 먼저 되돌림
        run(app, dict(task="apply", source=source, answers=answers, check=check), "학습", done)
