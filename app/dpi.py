"""고해상도 화면: 윈도우가 창을 늘려서 흐려지지 않게 하고, 픽셀로 적은 크기를 화면 배율에 맞춤"""
import sys

scale = 1.0


def enable():                          # 창(Tk)을 만들기 전에 불러야 함
    if sys.platform.startswith("win"):
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (OSError, AttributeError):
            try:
                ctypes.windll.user32.SetProcessDPIAware()
            except (OSError, AttributeError):
                pass


def init(win):                         # 창을 만든 직후
    global scale
    scale = max(1.0, win.winfo_fpixels("1i") / 96)


def dp(n):                             # 배율 100% 기준 픽셀 → 지금 화면 픽셀
    return round(n * scale)


def fit_window(win, w, h, min_w, min_h):      # 배율을 곱하되 화면(작업 표시줄 제외)보다 크지 않게
    w = min(dp(w), win.winfo_screenwidth() - dp(16))
    h = min(dp(h), win.winfo_screenheight() - dp(96))
    win.geometry(f"{w}x{h}")
    win.minsize(min(dp(min_w), w), min(dp(min_h), h))
