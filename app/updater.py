"""GitHub 릴리스의 -update.zip 으로 프로그램 파일을 바꿈. 설정·학습 결과는 건드리지 않음."""
import hashlib, json, os, re, shutil, tempfile, urllib.request, zipfile

REPO = "Pinwheel-9/ASMR-Binaural-Editor"
LATEST = f"https://api.github.com/repos/{REPO}/releases/latest"
TOP = "ASMR Binaural Editor/"            # update.zip 안의 맨 위 폴더
MAX_BYTES = 50 * 1024 * 1024             # update.zip 은 1MB 안팎
# 사용자가 바꾸는 파일. zip 에 실수로 들어 있어도 덮어쓰지 않음
KEEP = {"app/params.json", "app/presets.json", "app/queue.json", "app/answers.csv", "app/wave_model.npz",
        "app/ear_model.npz", "app/language_setting.txt", "app/ffmpeg_path.txt", "app/update_off.txt",
        "app/training/names.json", "app/storage.json"}
KEEP_DIRS = ("app/training/data/", "app/python/", "app/ffmpeg/", "app/models/", "app/logs/", "app/learning/", "out/")


def numbers(version):
    m = re.fullmatch(r"v?(\d+)\.(\d+)(?:\.(\d+))?", version.strip())
    return tuple(int(x or 0) for x in m.groups()) if m else None


def _open(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "ASMR-Binaural-Editor"}), timeout=15)


def check(current):
    """새 버전이 있으면 dict(version, url, sha256), 없으면 None. 연결할 수 없으면 예외"""
    with _open(LATEST) as r:
        data = json.load(r)
    new = numbers(data.get("tag_name", ""))
    if not new or new <= numbers(current):
        return None
    for a in data.get("assets", []):
        digest = a.get("digest") or ""
        if a.get("name", "").endswith("-update.zip") and digest.startswith("sha256:"):
            return dict(version=".".join(map(str, new)), url=a["browser_download_url"], sha256=digest[7:])
    return None                          # update.zip 을 아직 올리는 중이면 다음에


def download(info):
    """받아서 검사한 zip 의 경로"""
    fd, path = tempfile.mkstemp(suffix=".zip")
    try:
        sha, size = hashlib.sha256(), 0
        with os.fdopen(fd, "wb") as f, _open(info["url"]) as r:
            while block := r.read(65536):
                size += len(block)
                if size > MAX_BYTES:
                    raise ValueError("받은 파일이 너무 큽니다.")
                sha.update(block); f.write(block)
        if sha.hexdigest() != info["sha256"].lower():
            raise ValueError("받은 파일이 손상되었습니다.")
        return path
    except BaseException:
        os.remove(path)
        raise


def _files(z, version):
    """[(프로그램 폴더 기준 경로, 내용)]. 이상한 zip 이면 아무것도 바꾸기 전에 예외"""
    out = []
    for item in z.infolist():
        name = item.filename
        if item.is_dir():
            continue
        rel = name[len(TOP):]
        if not name.startswith(TOP) or "\\" in rel or ":" in rel or any(p in ("", ".", "..") for p in rel.split("/")):
            raise ValueError("업데이트 파일의 구성이 올바르지 않습니다.")
        low = rel.lower()
        if low in KEEP or low.startswith(KEEP_DIRS):
            continue
        out.append((rel, z.read(item)))
    gui = dict(out).get("app/gui.py", b"")
    found = re.search(rb'^VERSION = "([^"]+)"', gui, re.M)
    if not found or numbers(found[1].decode()) != numbers(version):      # 안 맞으면 켤 때마다 다시 묻게 됨
        raise ValueError("업데이트 파일의 버전이 릴리스 버전과 다릅니다.")
    return out


def apply(path, root, version):
    """root(bat 이 있는 폴더)에 적용. 도중에 실패하면 원래대로 되돌림"""
    with zipfile.ZipFile(path) as z:
        files = _files(z, version)
    backup, done = tempfile.mkdtemp(), []
    try:
        for rel, data in files:
            dst = os.path.join(root, *rel.split("/"))
            old = None
            if os.path.exists(dst):
                with open(dst, "rb") as f:
                    if f.read() == data:
                        continue
                old = os.path.join(backup, str(len(done)))
                shutil.copy2(dst, old)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            done.append((dst, old))
            with open(dst + ".new", "wb") as f:
                f.write(data)
            os.replace(dst + ".new", dst)
    except BaseException:
        for dst, old in reversed(done):
            try:
                if os.path.exists(dst + ".new"):
                    os.remove(dst + ".new")
                if old:
                    shutil.copy2(old, dst)
                elif os.path.exists(dst):
                    os.remove(dst)
            except OSError:
                pass
        raise
    finally:
        shutil.rmtree(backup, ignore_errors=True)
