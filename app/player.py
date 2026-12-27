"""검토 탭 재생기(윈도우 waveOut). 소리를 짧은 토막으로 넘기며 그때의 음량을 곱하므로, 재생 중에 바꿔도 바로 들림."""
import ctypes, threading
from ctypes import wintypes
import numpy as np

CHUNK_S, BUFFERS = 0.04, 4          # 미리 넘겨 두는 양 = 음량이 늦게 따라오는 시간(약 0.16초)
DONE = 1                            # WHDR_DONE
TAIL_S = 0.3                        # 마지막 토막을 넘긴 뒤 장치를 닫기까지 기다리는 시간


class WAVEFORMATEX(ctypes.Structure):
    _fields_ = [("wFormatTag", wintypes.WORD), ("nChannels", wintypes.WORD), ("nSamplesPerSec", wintypes.DWORD),
                ("nAvgBytesPerSec", wintypes.DWORD), ("nBlockAlign", wintypes.WORD),
                ("wBitsPerSample", wintypes.WORD), ("cbSize", wintypes.WORD)]


class WAVEHDR(ctypes.Structure):
    _fields_ = [("lpData", ctypes.c_void_p), ("dwBufferLength", wintypes.DWORD), ("dwBytesRecorded", wintypes.DWORD),
                ("dwUser", ctypes.c_size_t), ("dwFlags", wintypes.DWORD), ("dwLoops", wintypes.DWORD),
                ("lpNext", ctypes.c_void_p), ("reserved", ctypes.c_size_t)]


def _winmm():
    dll = ctypes.WinDLL("winmm")
    head = [wintypes.HANDLE, ctypes.POINTER(WAVEHDR), wintypes.UINT]
    dll.waveOutOpen.argtypes = [ctypes.POINTER(wintypes.HANDLE), wintypes.UINT, ctypes.POINTER(WAVEFORMATEX),
                                ctypes.c_size_t, ctypes.c_size_t, wintypes.DWORD]
    for name in ("waveOutPrepareHeader", "waveOutWrite", "waveOutUnprepareHeader"):
        getattr(dll, name).argtypes = head
    dll.waveOutReset.argtypes = dll.waveOutClose.argtypes = [wintypes.HANDLE]
    return dll


class Player:
    """data: 16비트 PCM 바이트. volume(0~1)은 재생 중에 아무 때나 바꿔도 됨"""
    def __init__(self, data, channels, rate, volume):
        self.samples = np.frombuffer(data, "<i2").reshape(-1, channels)
        self.step, self.volume = int(rate * CHUNK_S), volume
        self.dll, self.handle, self.halt = _winmm(), wintypes.HANDLE(), threading.Event()
        fmt = WAVEFORMATEX(1, channels, rate, rate * channels * 2, channels * 2, 16, 0)
        code = self.dll.waveOutOpen(ctypes.byref(self.handle), 0xFFFFFFFF, ctypes.byref(fmt), 0, 0, 0)   # 기본 출력 장치
        if code:
            raise OSError(f"소리 출력 장치를 열지 못했습니다(오류 {code})")
        self.thread = threading.Thread(target=self._feed, daemon=True)
        self.thread.start()

    def _feed(self):
        size, slots = ctypes.sizeof(WAVEHDR), [None] * BUFFERS      # (머리, 버퍼): 다 들릴 때까지 붙들고 있음
        pos, last = 0, self.volume
        try:
            while not self.halt.is_set():
                for i, slot in enumerate(slots):
                    if slot and not slot[0].dwFlags & DONE:
                        continue
                    if slot:
                        self.dll.waveOutUnprepareHeader(self.handle, ctypes.byref(slot[0]), size)
                        slots[i] = None
                    part = self.samples[pos:pos + self.step]
                    if not len(part):
                        continue
                    pos += len(part)
                    gain = self.volume                                   # 토막 안에서 서서히 바꿔 '틱' 소리를 막음
                    out = (part * np.linspace(last, gain, len(part), dtype=np.float32)[:, None]).astype("<i2").tobytes()
                    last = gain
                    buf = ctypes.create_string_buffer(out, len(out))
                    hdr = WAVEHDR(lpData=ctypes.addressof(buf), dwBufferLength=len(out))
                    if (self.dll.waveOutPrepareHeader(self.handle, ctypes.byref(hdr), size)
                            or self.dll.waveOutWrite(self.handle, ctypes.byref(hdr), size)):
                        return                                           # 장치가 빠진 경우 등
                    slots[i] = hdr, buf
                if not any(slots):
                    self.halt.wait(TAIL_S)       # '다 들음' 표시가 실제 소리보다 먼저 올 수 있어, 바로 끊으면 끝이 잘림
                    break
                self.halt.wait(0.008)
        finally:
            self.dll.waveOutReset(self.handle)
            for slot in slots:
                if slot:
                    self.dll.waveOutUnprepareHeader(self.handle, ctypes.byref(slot[0]), size)
            self.dll.waveOutClose(self.handle)

    def stop(self):
        self.halt.set()
        self.thread.join(1)
