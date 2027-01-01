import array, csv, hashlib, json, math, os, platform, re, shutil, subprocess, sys, tempfile, threading, time, traceback, wave
import tkinter as tk
from tkinter import filedialog, font as tkfont, messagebox, simpledialog, ttk
import extras, space
import dpi, ear_ranges, i18n, learn_ui, migrate, review, updater
from dpi import dp

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
    BASE = TkinterDnD.Tk
except ImportError:
    DND_FILES, BASE = None, tk.Tk

VERSION = "1.0.5"                      # 창 제목과 로그에 표시. 새로 배포할 때 올림
LOG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs")


def new_log(prefix, text):             # logs 폴더에 새 파일(최근 30개만 남김). 못 쓰면 None
    text = "".join(i18n.english(x) for x in text.splitlines(True))
    try:
        os.makedirs(LOG_DIR, exist_ok=True)
        path = os.path.join(LOG_DIR, f"{prefix}_{time.strftime('%Y%m%d-%H%M%S')}.log")
        with open(path, "a", encoding="utf-8-sig" if not os.path.exists(path) else "utf-8") as f:
            f.write(f"v{VERSION} · {platform.platform()} · Python {platform.python_version()}\n{text}")
        old = sorted((os.path.join(LOG_DIR, n) for n in os.listdir(LOG_DIR) if n.endswith(".log")), key=os.path.getmtime)
        for p in old[:-30]:
            os.remove(p)
        return path
    except OSError:
        return None


BG, BLUE, ORANGE, INK = "#F3F5F8", "#2563C9", "#D9730D", "#1F2933"
FILTERS = ["전체", "포함", "미포함", "확인할 곳", *review.NAMES]
MEDIA = [("음성·영상 파일", "*.mp4 *.m4a *.wav *.flac *.mp3 *.mkv *.webm *.aac *.ogg *.opus *.ts *.mov *.flv *.mka *.wma"), ("모든 파일", "*.*")]

# (설정 이름, 화면 이름, 기본값, 설명)
TOP = [("sample_s", "미리듣기 길이(초)", 240, ""), ("out_gain_db", "결과 음량(dB)", 0, "")]      # 탭 밖(시작 단추 줄, 결과 음량 줄)에 둠
FIELDS = {
 "남길 소리": [
  ("lick_join_s", "핥기를 이어 볼 틈(초)", 8, "같은 귀의 핥기가 이 시간 이하로 끊겼으면 한 장면으로 잇습니다. 장면이 자꾸 끊기면 늘리고, 사이에 딴 소리가 섞이면 줄이세요."),
  ("min_lick_s", "이보다 짧은 핥기는 버림(초)", 5, "실제로 핥는 시간(숨소리·1.5초 넘는 빈 곳은 뺌)이 이 값 이하인 조각은 넣지 않습니다. 0이면 모두 넣습니다. '반드시 남길 구간'은 짧아도 남깁니다."),
  ("rate_max", "핥는 빠르기: 이 이하만(초당 번)", 0, "원래 천천히 핥는 곳만 넣습니다. 3이면 1초에 3번 이하인 구간. 0이면 끕니다. 재생 속도는 바꾸지 않습니다."),
  ("rate_min", "핥는 빠르기: 이 이상만(초당 번)", 0, "빠르게 핥는 곳만 넣습니다. 0이면 끕니다."),
  ("tempo_lo", "빠르기 순위: 이 이상", 0, "이 음원 안에서 핥는 수가 적은 쪽이 0, 많은 쪽이 100입니다. 70을 넣으면 빠른 쪽 30%만 고릅니다. 0이면 끕니다."),
  ("tempo_hi", "빠르기 순위: 이 이하", 100, "40을 넣으면 느린 쪽 40%만 고릅니다. 100이면 끕니다."),
  ("sharp_lo", "또렷함 순위: 이 이상", 0, "소리가 톡톡·쪽쪽 솟는 정도입니다. 높일수록 또렷한 곳만 고릅니다. 0이면 끕니다."),
  ("sharp_hi", "또렷함 순위: 이 이하", 100, "낮출수록 부드러운 곳만 고릅니다. 100이면 끕니다."),
  ("long_lo", "이어짐 순위: 이 이상", 0, "소리가 끊기지 않고 이어지는 정도입니다. 높일수록 길게 쓸어 핥는 곳을 고릅니다. 0이면 끕니다."),
  ("long_hi", "이어짐 순위: 이 이하", 100, "낮출수록 짧게 끊어 핥는 곳을 고릅니다. 100이면 끕니다."),
  ("bright_lo", "높은 소리 순위: 이 이상", 0, "높은 소리가 섞인 비율입니다. 높일수록 선명한 곳을 고릅니다. 0이면 끕니다."),
  ("bright_hi", "높은 소리 순위: 이 이하", 100, "낮출수록 먹먹하고 낮은 소리를 고릅니다. 100이면 끕니다."),
  ("pick_min", "방식 조건을 써도 적어도 남길 분량(%)", 30, "위 순위 조건에 맞는 곳이 이보다 적으면 범위를 조금씩 넓힙니다. 크게 하면 결과가 길어지고 조건은 느슨해집니다."),
  ("keep_quiet_max_s", "남길 조용한 구간의 최대 길이(초)", 60, "'조용한 부분 그대로 틀기'에서 핥기 사이의 조용한 곳이 이보다 길면 남기지 않습니다."),
  ("flow_gap_s", "원본 템포: 남길 무음 최대 길이(초)", 5, "'원본 템포로 이어 붙이기'에서 아무 소리도 없는 곳이 이보다 길면 이 길이까지만 남깁니다."),
  ("flow_pause_s", "원본 템포: 잘린 자리에 두는 틈(초)", 1, "대화·중앙 소리 등을 지워 끊긴 자리에서는 앞 소리를 서서히 줄이고 이만큼 쉰 뒤 다음 소리를 서서히 키웁니다. 녹음에서 원래 붙어 있던 곳에는 넣지 않습니다. 음원 하나일 때만 쓰며, 0이면 틈을 두지 않습니다."),
 ],
 "지울 소리": [
  ("music_edge_min", "음악을 앞뒤 몇 분에서만 찾기", 0, "5면 처음 5분과 끝 5분에서만 음악을 찾아 지우고, 중간 부분은 음악 때문에 지우지 않습니다. 중간에 음악이 있는 작품이면 남습니다. 0이면 전체에서 찾습니다."),
  ("tag_prob", "말소리로 판단하는 기준(0~1)", 0.3, "소리가 말일 가능성이 이 값 이상이면 말로 봅니다. 낮추면 더 많이 지우고, 높이면 덜 지웁니다."),
  ("min_chars", "말로 볼 최소 글자 수", 4, "받아쓰기에 이 글자 수 이상 잡혀야 말로 보고 지웁니다. 높이면 짧은 말이 남을 수 있습니다."),
  ("pre_s", "대화 앞 여유(초)", 1.2, "대화로 표시한 곳의 앞을 이만큼 넓힙니다."),
  ("tail_s", "대화 뒤 여유(초)", 0.4, "대화로 표시한 곳의 뒤를 이만큼 넓힙니다."),
  ("speech_merge_gap_s", "대화 사이 합치기(초)", 3, "대화 사이의 틈이 이보다 짧으면 하나로 표시합니다."),
  ("min_keep_s", "대화 사이 남길 최소 길이(초)", 10, "대화 사이에 낀 이보다 짧은 조각을 표시합니다."),
  ("zone_prob", "애매하다고 표시하는 기준(0~1)", 0.1, "말일 가능성이 이 값 이상이고 위 기준보다 낮으면 '검토'에 애매로 올립니다."),
  ("zone_gap_s", "대화 구간 잇기(초)", 40, "예전 판정 방식에서 쓰던 값입니다."),
  ("zone_pad_s", "대화 구간 앞뒤 여유(초)", 10, "예전 판정 방식에서 쓰던 값입니다."),
  ("drop_center_min_s", "양쪽 똑같은 소리: 지울 최소 길이(초)", 2, "키스·뇌 핥기처럼 중앙에서 나는 소리가 이 시간 이상 이어지면 지웁니다. 1까지 낮추면 짧은 키스도 더 지웁니다."),
  ("quiet_db", "키스·숨소리로 볼 작은 소리 기준(dB)", -43, "이보다 작고 좌우가 비슷한 소리를 지웁니다. 키스가 남으면 -40으로 올리고, 핥는 소리가 지워지면 -46으로 내리세요."),
  ("quiet_min_s", "작은 소리: 지울 최소 길이(초)", 2, "작은 소리가 이 시간 이상 이어질 때만 지웁니다."),
  ("center_db", "작은 소리: 좌우 차이 허용(dB)", 20, "위 작은 소리의 좌우 크기 차이가 이보다 작아야 키스·숨소리로 봅니다."),
  ("center_min_s", "중앙으로 표시할 최소 길이(초)", 2, "검토 목록을 만들 때 쓰는 값입니다.")
 ],
 "좌우 겹치기": [
  ("pair_unit_s", "비슷한 파형끼리 맞추기: 조각 길이(초)", 0, "0이면 끕니다. 켜면 소리를 이 길이 안팎으로 나눠, 같은 때 양쪽 귀에 크기·핥는 빠르기·음색이 비슷한 것이 나오게 맞춥니다. 필요하면 좌우를 뒤집어 옮기고, 느리고 부드러운 것부터 빠르고 또렷한 것 순으로 흐릅니다."),
  ("pair_window", "순서를 바꿔 고를 수 있는 범위(개)", 3, "다음에 붙일 소리를 앞의 몇 조각 중에서 고를지 정합니다. 크게 하면 왼쪽·오른쪽의 크기와 빠르기가 더 비슷해지고, 순서는 더 섞입니다. 0이면 조각을 잘라서 길이를 맞춥니다."),
  ("pair_stay", "원래 순서를 지키려는 정도", 3, "크게 하면 순서를 덜 건너뜁니다. 작게 하면 순서보다 좌우가 비슷한 것을 우선합니다."),
  ("seam_guard_s", "좌우가 동시에 끊기지 않게(초)", 3.0, "한쪽 귀가 끊긴 뒤 이 시간 안에는 반대쪽 귀가 끊기지 않게 합니다. 귀마다 따로 쉴 때는 이 간격이 최소 장면 길이보다 먼저라서, 지킬 수 없으면 쉬지 않고 더 이어 갑니다. 0이면 신경 쓰지 않습니다."),
 ],
 "뇌 핥기": [
  ("brain_move_s", "한쪽 귀에서 반대쪽까지(초)", 5, "소리가 한쪽 귀에서 중앙을 지나 반대쪽 귀까지 가는 시간입니다. 작을수록 빠르게 움직입니다."),
  ("brain_hold_s", "귀에 머무는 시간(초)", 10, "양쪽 끝(귀)에 도착해 다음에 움직이기 전까지 머무는 시간입니다. 0이면 멈추지 않고 계속 왕복합니다."),
  ("brain_jitter_s", "시간 흔들기(±초)", 0, "가는 시간과 머무는 시간을 매번 이 범위에서 다르게 합니다. '간격 뽑기 번호'가 같으면 다시 만들어도 같습니다. 0이면 끕니다."),
  ("brain_center_s", "중앙에 머무는 시간(초)", 0, "중앙(머릿속)를 지날 때 이만큼 멈춥니다. 0이면 그대로 지나갑니다."),
  ("brain_width", "움직이는 폭(%)", 100, "100이면 반대쪽 귀까지, 50이면 중앙까지만 갔다가 돌아옵니다."),
  ("brain_count", "움직이는 횟수", 0, "0이면 끝까지 반복합니다. 숫자를 넣으면 결과 길이를 똑같이 나눈 곳에서 그 횟수만큼만 움직이고, '귀에 머무는 시간'은 쓰지 않습니다.")
 ],
 "좌우 CV·채우기": [
  ("swap_count", "좌우 바꾸는 횟수", 0, "좌우 CV를 따로 고른 항목에만 씁니다. 결과 길이를 똑같이 나눈 곳에서 왼쪽과 오른쪽 귀를 바꿉니다. 1이면 중앙에서 한 번(2구간), 2이면 33%씩 3구간입니다. 0이면 끕니다."),
  ("swap_fade_s", "바꿀 때 작아지고 커지는 시간(초)", 5, "좌우를 바꾸는 곳에서 서서히 작아진 뒤 반대쪽 귀에서 서서히 커지는 시간입니다. 중앙을 지나지 않습니다."),
  ("fill_xfade_s", "다시 쓴 곳을 겹쳐 잇는 시간(초)", 2, "모자란 쪽을 다시 쓸 때 앞 소리의 끝과 다시 붙인 소리의 시작을 이만큼 포갭니다. 0이면 '자르기·잇기' 탭의 방식대로 잇습니다.")
 ],
 "장면 사이 쉼": [
  ("ear_rest_s", "귀마다 장면 뒤에 쉬는 시간(초)", 0, "한쪽 귀의 장면이 끝나면 그 귀만 이만큼 쉬고 다음 장면으로 갑니다. 반대쪽 귀는 그대로 이어집니다. 0이면 끕니다. 미미후는 쉬는 귀에 들어갑니다."),
  ("rest_jitter_s", "쉬는 시간 흔들기(±초)", 0, "쉬는 시간을 매번 이 범위에서 다르게 합니다. 1.5초 쉼에 0.5를 넣으면 1~2초가 됩니다. '간격 뽑기 번호'가 같으면 다시 만들어도 같습니다. 0이면 끕니다."),
  ("scene_fade_s", "장면이 작아지고 커지는 시간(초)", 5, "위 기능에서 장면 끝은 서서히 작아지고 시작은 서서히 커지는 시간입니다. 짧은 장면은 길이의 3분의 1까지만 씁니다."),
  ("min_scene_s", "최소 장면(씬) 길이(초)", 0, "한쪽 귀가 쉬기 전에 적어도 이만큼은 계속 들려줍니다. 예를 들어 200이면 8초, 15초 같은 짧은 장면을 쉼 없이 이어 붙여 200초를 채운 뒤에 쉽니다. 크게 하면 덜 끊기고, 쉬는 자리에 넣는 미미후도 줄어듭니다. 0이면 장면마다 쉽니다."),
  ("min_scene_jitter_s", "최소 장면 길이 흔들기(±초)", 0, "위 길이를 매번 조금씩 다르게 합니다. 200에 100을 넣으면 100~300초 사이에서 정해집니다. 0이면 항상 같은 길이입니다."),
  ("rest_s", "양쪽이 같이 쉬는 시간(초)", 0, "0이면 끕니다. 0보다 크면 양쪽 귀가 같이 소리를 내고 같이 쉽니다. 켜면 '귀마다 쉬는 시간'은 쓰지 않습니다."),
  ("scene_s", "쉬기 전까지 들려주는 길이(초)", 25, "'양쪽이 같이 쉬는 시간'이 0보다 클 때만 씁니다.")
 ],
 "자르기·잇기": [
  ("keep_long_s", "긴 핥기는 통째로 두기(초)", 120, "이 길이 이상 이어진 핥기는 자르거나 순서를 섞지 않고 그대로 씁니다. 0이면 끕니다."),
  ("head_drop_s", "원본 맨 처음 잘라내기(초)", 0.6, "녹음을 시작할 때의 '툭' 소리를 없애려고 원본 앞부분을 이만큼 버립니다."),
  ("quiet_edge_db", "조용하다고 볼 크기 차이(dB)", 15, "핥는 소리의 보통 크기보다 이만큼 더 작으면 조용한 곳으로 봅니다. 크게 하면 아주 조용한 곳만 인정합니다."),
  ("quiet_edge_max_s", "조용한 곳을 찾는 범위(초)", 5, "핥기 조각 바깥으로는 이 시간까지만 조용한 곳을 찾습니다. 없으면 조각 안쪽에서 찾습니다."),
  ("quiet_in_max_s", "틈을 찾아 안쪽으로 자르는 한도(초)", 5, "조각 안쪽으로는 이 시간까지만 잘라냅니다. 그 안에 조용한 틈이 없으면 가장 작은 곳에서 자릅니다. 0이면 틈이 나올 때까지 자릅니다(예전 방식, 길이가 많이 줄 수 있음)."),
  ("xfade_s", "이어지는 부분 겹치기(초)", 0, "앞 소리의 끝과 뒤 소리의 시작을 이만큼 포갭니다. 0이면 포개지 않고 이어 붙입니다. -1처럼 음수면 그만큼 조용한 틈을 둡니다."),
  ("seam_fade_s", "이어 붙일 때 작아졌다 커지는 시간(초)", 1.0, "겹치기가 0 이하일 때, 앞 소리는 서서히 작아지고 뒤 소리는 서서히 커지는 시간입니다."),
  ("seam_match_db", "이어 붙인 앞뒤 음량 맞추기(최대 dB)", 6, "앞뒤 소리 크기가 다르면 티가 나지 않게 서서히 맞춥니다. 한 번에 바꾸는 최대치이며 0이면 끕니다.")
 ],
 "미미후": [
  ("blow_gap_min_s", "바람 사이 간격: 가장 짧게(초)", 7, "미미후(귀에 바람 불기) 다음 것까지의 간격을 최소~최대 사이에서 무작위로 정합니다."),
  ("blow_gap_max_s", "바람 사이 간격: 가장 길게(초)", 13, "간격의 최대값입니다."),
  ("blow_after_s", "바람 앞에 필요한 긴 핥기(초)", 120, "이 길이 이상 이어진 핥기가 있는 자리에만 바람을 넣고, 그런 자리가 없으면 뺍니다. 0이면 조건 없이 넣습니다."),
  ("blow_per_spot", "한 자리에 넣을 바람 최대 개수", 0, "0이면 있는 자리에 나눠서 모두 넣습니다. 숫자를 정하면 넘치는 것은 버립니다."),
  ("blow_first_s", "첫 바람이 나오는 시각(초)", 10, "결과에서 이 시각 뒤에 첫 바람이 나옵니다."),
  ("blow_pre_s", "핥기가 멈춘 뒤 바람까지(초)", 0, "0이면 핥기가 빠지자마자 바람이 나옵니다."),
  ("blow_resume_s", "바람이 끝난 뒤 핥기까지(초)", 3, "바람이 완전히 끝나고 이만큼 쉰 뒤 핥기가 다시 들어옵니다."),
  ("blow_lick_fade_s", "핥기가 빠지고 들어오는 시간(초)", 3, "바람 앞뒤에서 핥기가 서서히 작아지고 커지는 시간입니다."),
  ("blow_fade_s", "바람 소리 앞뒤를 부드럽게(초)", 0.5, "바람 소리의 시작과 끝이 서서히 커지고 작아지는 시간입니다."),
  ("blow_gain_db", "바람 소리 크기 조절(dB)", 0, "음수면 작게, 양수면 크게. 시작이 튀면 -3 ~ -6을 넣어 보세요."),
  ("blow_min_s", "바람으로 인정할 최소 길이(초)", 3, "이보다 짧은 바람은 따로 빼지 않고 핥기에 그대로 둡니다. 0이면 바람을 찾지 않습니다."),
  ("blow_merge_s", "끊긴 바람을 하나로 볼 틈(초)", 2, "바람 사이가 이 시간 이하면 한 번의 바람으로 합칩니다."),
  ("blow_side_db", "바람으로 볼 좌우 크기 차이(dB)", 8, "귀에 부는 바람은 한쪽이 훨씬 큽니다. 차이가 이보다 작으면(양쪽에 비슷하게 나면) 바람으로 보지 않습니다. 0이면 가리지 않습니다. '검토'에서 직접 미미후로 고른 곳에는 적용하지 않습니다."),
  ("blow_seed", "간격 뽑기 번호", 1, "같은 번호를 쓰면 다시 만들어도 같은 간격이 나옵니다. 바꾸면 다른 간격이 됩니다.")
 ],
 "시작·끝·음량": [
  ("fadein_s", "시작할 때 커지는 시간(초)", 3, "맨 처음에 소리가 서서히 커집니다. 0이면 끕니다."),
  ("end_fade_s", "전체 끝부분이 작아지는 시간(초)", 81, "'전체'로 만들 때만 적용됩니다. 결과 길이의 3분의 1을 넘지 않습니다."),
  ("tail_silence_s", "맨 끝에 붙일 무음(초)", 5, "'전체'로 만들 때만 적용됩니다."),
  ("trim_fade_s", "결과 끝이 작아지는 시간(초)", 3.6, "결과의 마지막 부분을 이 시간 동안 서서히 줄입니다."),
  ("hard_fade_s", "소리 도중에 끝날 때 작아지는 시간(초)", 7.2, "좌우 길이를 맞추느라 소리가 나는 중에 잘렸다면, 위 값 대신 이 시간 동안 줄입니다."),
  ("ceiling", "소리 크기 상한(dB)", 0.708, "이보다 큰 순간 소리는 줄입니다. 0에 가까울수록 큰 소리를 그대로 두고, -6처럼 낮추면 더 많이 줄입니다.")
 ],
 "분석·GPU": [
  ("silence_db", "소리 없음으로 볼 크기(dB)", -50, "이보다 작은 곳은 무음으로 보고 받아쓰지 않습니다."),
  ("hysteresis_db", "왼쪽·오른쪽이 바뀌었다고 볼 차이(dB)", 6, "좌우 크기 차이가 이보다 커야 소리가 반대쪽 귀로 옮겨 갔다고 봅니다."),
  ("asr_window_s", "한 번에 받아쓰는 길이(초)", 5, "말을 찾을 때 한 번에 듣는 길이입니다."),
  ("asr_step_s", "받아쓰기를 옮겨 가는 간격(초)", 2.5, "작게 하면 더 촘촘히 듣지만 오래 걸립니다."),
  ("snap_s", "자르는 위치를 다듬는 범위(초)", 0.3, "표시한 경계 근처에서 가장 조용한 곳을 찾는 범위입니다."),
  ("threads", "동시에 쓸 CPU 코어 수", 8, "PC 코어 수보다 크면 코어 수만큼만 씁니다. GPU를 쓰면 영향이 없습니다.")
 ],
}
# 평소(소리 분류 모델이 동작할 때)에는 만들어지는 소리가 달라지지 않는 값 → 접어 둠
FOLDED = {"pre_s", "tail_s", "speech_merge_gap_s", "min_keep_s", "zone_prob", "zone_gap_s", "zone_pad_s",
          "center_min_s", "snap_s", "center_remove"}
FOLD_NOTE = "만들어지는 소리에는 평소 영향이 없습니다. 일부는 '검토' 목록에만 영향을 주며, 바꾸면 다시 분석합니다."
# 탭 안의 소제목 묶음 (접어 둔 설정은 따로)
SECTIONS = {
 "남길 소리": (("원본 템포", "keep_flow flow_pause_s flow_gap_s"), ("핥는 소리 고르기", "lick_only wave_on"), ("핥기 장면", "lick_join_s min_lick_s"), ("핥는 빠르기", "rate_max rate_min"),
            ("핥는 방식 (순위 0~100)", "tempo_lo tempo_hi sharp_lo sharp_hi long_lo long_hi bright_lo bright_hi pick_min"),
            ("조용한 부분", "keep_quiet keep_quiet_max_s")),
 "지울 소리": (("노래·배경음악", "music_on music_edge_min"), ("말소리", "tag_prob min_chars"),
            ("양쪽에 똑같이 나는 소리", "drop_center drop_center_min_s"), ("키스·숨소리", "quiet_db quiet_min_s center_db")),
 "좌우 겹치기": (("원본 소리", "lick_alternate"),
              ("겹치는 순서", "keep_order pair_unit_s pair_window pair_stay seam_guard_s"),
             ("좌우 분량", "trim")),
 "뇌 핥기": (("뇌 핥기(좌우로 움직이기)", "brain_on brain_move_s brain_hold_s brain_jitter_s brain_center_s brain_width brain_count"),),
 "좌우 CV·채우기": (("좌우 바꾸기", "swap_count swap_fade_s"), ("부족한 분량 재활용", "fill_short fill_xfade_s")),
 "장면 사이 쉼": (("귀마다 따로 쉬기", "ear_rest_s rest_jitter_s scene_fade_s min_scene_s min_scene_jitter_s"), ("양쪽이 같이 쉬기", "rest_s scene_s")),
 "자르기·잇기": (("원본을 자를 때", "keep_long_s head_drop_s"), ("자르는 위치", "quiet_edges quiet_edge_db quiet_edge_max_s quiet_in_max_s"),
            ("이어 붙이는 방법", "xfade_s seam_fade_s seam_match_db")),
 "미미후": (("바람 찾기", "blow_on blow_min_s blow_merge_s blow_side_db"), ("넣는 자리", "blow_after_s blow_per_spot blow_first_s blow_left_first"),
         ("바람 사이 간격", "blow_gap_min_s blow_gap_max_s blow_seed"), ("바람 앞뒤의 핥기", "blow_pre_s blow_resume_s blow_lick_fade_s"),
         ("바람 소리", "blow_fade_s blow_gain_db")),
 "시작·끝·음량": (("결과의 시작", "fadein_s"), ("결과의 끝", "end_fade_s tail_silence_s trim_fade_s hard_fade_s"), ("음량", "ceiling")),
 "분석·GPU": (("분석에 쓸 장치", "use_gpu threads"), ("듣고 판단하는 기준", "silence_db hysteresis_db asr_window_s asr_step_s")),
}
LINE, OFF_BG, DIM, SUB = "#DDE2E9", "#EDEFF2", "#9AA3AF", "#5B6572"
FLAG_HELP = {
"keep_flow": "말·노래·중앙 소리(뇌 핥기·키스)처럼 지울 소리만 빼고, 남은 소리를 녹음 순서대로 이어 붙입니다. 녹음에서 붙어 있던 소리는 그대로 두고 잘라낸 자리에만 짧은 틈을 두며, 짧은 핥기와 핥기 사이의 숨도 살립니다. 음원 하나일 때 '최소 장면(씬) 길이'를 넣으면 그보다 짧은 반대쪽 전환은 좌우를 뒤집어 옆 장면에 합칩니다.",
 "lick_alternate": "음원 하나일 때만 씁니다. 좌우를 겹치지 않고, 남긴 구간을 원본 소리 그대로(반대쪽 귀 포함) 씁니다. '원래 순서 그대로 겹치기'가 켜져 있으면 원본 순서에서 지울 장면만 빼고 미미후는 원래 자리에 둡니다. 끄면 왼쪽 장면과 오른쪽 장면을 번갈아 붙입니다. '한쪽이 많으면 반대쪽 귀로 옮기기'를 켜면 적은 쪽과 파형이 비슷한 장면의 좌우를 뒤집어 분량을 맞춥니다.",
 "brain_on": "뇌 핥기(脳舐め): 소리가 한쪽 귀에서 중앙을 지나 반대쪽 귀로 움직이게 만듭니다. 좌우 겹치기, 좌우 CV, 원본 번갈아 어디에서나 쓸 수 있습니다. 녹음에 원래 있던 중앙 소리를 지우는 설정과는 별개입니다.",
 "fill_short": "한쪽 분량이 모자라면 그쪽 소리를 잘 이어지는 곳부터 다시 붙여 긴 쪽 길이에 맞춥니다. 켜면 반대쪽 귀로 옮기지 않습니다.",
 "lick_only": "귀 핥는 소리가 나는 부분만 결과에 넣고, 손 만지는 소리·숨소리·말은 뺍니다. 좌우 CV를 따로 고른 항목에도 파일마다 적용됩니다.",
 "music_on": "노래나 배경음악(아주 작은 것 포함)이 들리는 곳은 핥는 소리가 있어도 버립니다. 잘못 지운 곳은 '검토'에서 포함으로 바꾸면 됩니다.",
 "wave_on": "앱의 '학습' 창에서 직접 듣고 답해 학습시킨 자료로, 미미나메인지와 어느 귀에서 나는지를 판단합니다. 학습으로 답을 반영할수록 판단이 달라집니다. 끄면 소리 크기와 톡톡거림 규칙만 씁니다.",
 "keep_order": "좌우가 비슷한 것끼리 고르지 않고, 각 귀를 녹음에 나온 순서대로 붙입니다.",
 "trim": "한쪽 귀 분량이 훨씬 많을 때 일부를 좌우를 뒤집어 반대쪽에 넣습니다. 해제하면 옮기지 않아서 긴 쪽 끝이 잘립니다.",
 "keep_quiet": "핥기 사이의 조용한 부분을 줄이거나 빼지 않고 그대로 틉니다. 말소리를 지운 곳은 살리지 않습니다.",
 "quiet_edges": "소리가 나는 도중이 아니라 잠깐 잦아드는 곳에서 자릅니다. 핥는 빠르기·쉼·미미후·끝 길이 맞춤에서 자를 때도 같습니다. 틈이 없을 때는 '틈을 찾아 안쪽으로 자르는 한도'를 따릅니다.",
 "drop_center": "키스·뇌 핥기처럼 머리 중앙에서 들리는 소리를 뺍니다. 좌우에서 서로 다른 소리가 동시에 나는 부분은 남깁니다.",
 "center_remove": "대화 구간 밖의 중앙 소리도 '지움'으로 표시합니다.",
 "blow_on": "해제하면 바람 부는 부분은 결과에서 아예 빠집니다.",
 "blow_left_first": "해제하면 오른쪽 귀에서 시작합니다.",
 "use_gpu": "NVIDIA(지포스) 그래픽카드만 지원합니다. AMD·Intel 그래픽카드는 CPU로 분석합니다. NVIDIA는 Install_GPU.bat 을 한 번 실행해야 합니다. 바꾸면 다시 분석합니다.",
}
SPECS = TOP + [f for group in FIELDS.values() for f in group]
NOTES = {"지울 소리": "말 인식은 일본어·한국어·영어·중국어를 따로 설정하지 않아도 받아씁니다. '말소리', '키스·숨소리'와 맨 아래 접어 둔 값은 바꾸면 다시 분석합니다(오래 걸림).",
         "분석·GPU": "잘 모르면 그대로 두세요. 좌우가 바뀌었다고 볼 차이와 CPU 코어 수 말고는 바꾸면 다시 분석합니다."}
# 기본 제공 프리셋(삭제·이름 변경 불가, 첫 번째가 목록 맨 위). 추가·변경한 결과는 presets.json 에 저장
EDGES = dict(fadein_s="5", end_fade_s="5", tail_silence_s="2")     # 시작과 끝: 모든 프리셋 같음
# v1.4.2: 모든 프리셋이 같이 쓰는 값(핥기 장면·양쪽 똑같은 소리·동시에 끊김·긴 핥기·이어 붙이기)
SHARED = dict(lick_join_s="65", min_lick_s="5", drop_center_min_s="1", seam_guard_s="15", keep_long_s="30",
              xfade_s="0.3", seam_fade_s="1")
PRESET_COMMON = dict(**EDGES, **SHARED,     # 예전에 만든 프리셋에도 채워 넣음
                     ceiling="-3.0", out_gain_db="0",
                     blow_on=True, blow_gap_min_s="7", blow_gap_max_s="13", blow_after_s="120", blow_gain_db="0",
                     rate_min="0", rate_max="0", rest_s="0", scene_s="25",
                     tempo_lo="0", tempo_hi="100", sharp_lo="0", sharp_hi="100", long_lo="0", long_hi="100",
                     bright_lo="0", bright_hi="100", pick_min="30",
                     ear_rest_s="0", scene_fade_s="5", min_scene_s="200", min_scene_jitter_s="100", pair_unit_s="0", rest_jitter_s="0", keep_quiet=False,
                     lick_alternate=False, brain_on=False, brain_move_s="5", brain_hold_s="10",
                     brain_jitter_s="0", brain_center_s="0", brain_width="100", brain_count="0",
                     keep_flow=False, flow_gap_s="5", flow_pause_s="1")
PRESET_BUILTIN = dict(quiet_edges=True, lick_only=True)      # 기본 제공 셋에만
_BASE = dict(keep_order=False, pair_window="3", pair_stay="3", **{**PRESET_COMMON, "ear_rest_s": "1.5", "keep_quiet": True},
             **PRESET_BUILTIN)
PRESETS = {n: {**_BASE, **v} for n, v in (
    ("자연스럽게", {}),
    ("원래 순서 그대로", dict(keep_order=True)),
    ("좌우 균형 우선", dict(pair_window="4", pair_stay="0", ear_rest_s="0", xfade_s="2", pair_unit_s="15", blow_after_s="0")),
    ("원본 템포", dict(keep_order=True, lick_alternate=True, keep_flow=True, quiet_edges=False, keep_quiet=False,
                     min_lick_s="10", ear_rest_s="0", blow_after_s="0", min_scene_s="0", min_scene_jitter_s="0")),
    ("수면", dict(keep_order=True, ceiling="-8.0",
                         out_gain_db="-3",
                         blow_gap_min_s="20", blow_gap_max_s="35", blow_gain_db="-6",
                         tempo_hi="60", sharp_hi="65", long_lo="55", ear_rest_s="1.7", blow_after_s="0")),
    ("깊은 수면", dict(keep_order=True, ceiling="-12.0",
                           out_gain_db="-6", blow_on=False,
                           tempo_hi="40", sharp_hi="45", bright_hi="35", pick_min="25", ear_rest_s="5", scene_fade_s="6")),
    ("일정하게", dict(ceiling="-6.0", blow_on=False,
                        tempo_lo="30", tempo_hi="70", sharp_lo="25", sharp_hi="75")),
    ("자극 강하게", dict(pair_window="6", pair_stay="1", ceiling="-1.5", out_gain_db="2",
                          blow_on=False, tempo_lo="55", sharp_lo="60", bright_lo="55", pick_min="25")),
    ("미미후 많이", dict(blow_gap_min_s="4", blow_gap_max_s="8", blow_after_s="0",
                       min_scene_s="0", min_scene_jitter_s="0")),
    ("단일 음성 잡음 제거", dict(keep_order=True, lick_alternate=True, lick_only=False)),
    ("뇌 핥기", dict(keep_order=True, lick_alternate=True, lick_only=True, brain_on=True, brain_hold_s="0", ear_rest_s="0")))}
DEFAULT_PRESET = next(iter(PRESETS))      # 처음 켤 때 고르는 프리셋
SOLO_PRESET = "단일 음성 잡음 제거"        # 음원 하나 전용: 좌우 CV 항목에는 못 씀
RENAMED = {"자연스럽게 (기본)": "자연스럽게", "잠자기 (포근하게)": "수면", "깊은 잠 (아주 조용히)": "깊은 수면",
           "작업용 (일정하게)": "일정하게", "또렷하게 (자극 강하게)": "자극 강하게", "미미후 듬뿍": "미미후 많이",
           "원본 좌우 번갈아": "단일 음성 잡음 제거"}
# 프리셋에서 '좌우 CV·채우기' 탭의 설정으로 옮긴 것 → 그 프리셋을 쓰던 항목의 새 바탕(값은 항목에 그대로 남음)
MOVED = {"좌우 CV 바꾸기": "자연스럽게", "짧은 쪽 채우기": "원래 순서 그대로"}
PRESET_NOTES = {"원본 템포": "말·노래·중앙 소리(뇌 핥기·키스)만 지우고 미미나메와 바람을 녹음 순서대로 이어 붙입니다. 음원 하나와 좌우 CV 모두 됩니다.",
                "단일 음성 잡음 제거": "녹음된 좌우 소리를 그대로 두고, 말·노래·중앙 소리(뇌 핥기·키스)·무음 구간만 지워 원래 순서로 잇습니다. 음원이 하나인 항목에만 쓸 수 있습니다. 한쪽만 소리 나게 만드는 기능은 아니며, 한쪽이 많으면 일부 장면의 좌우를 뒤집어 맞춥니다. 손·숨소리까지 지우려면 '미미나메(귀 핥기)만 남기기'를 켜세요.",
                "뇌 핥기": "음원 하나를 원본 순서로 이어 붙이고, 소리가 양쪽 귀를 계속 왕복합니다(5초). 좌우 CV 항목에서는 두 음원을 겹친 결과가 왕복합니다.",
                "미미후 많이": "바람이 들어갈 자리를 많이 만들려고 최소 장면 길이를 0초로 둡니다. 늘리면 미미후가 줄어듭니다.",
                "좌우 균형 우선": "같은 때 양쪽 귀에 크기·빠르기·음색이 비슷한 파형이 나오게 맞춥니다. 느리고 부드러운 것부터 흐르며, 귀마다 따로 쉬지 않습니다."}
PRESET_KEYS = ("keep_order", "trim", "pair_window", "pair_stay", "pair_unit_s", *PRESET_COMMON, *PRESET_BUILTIN)
PRESET_BOOLS = ("keep_order", "trim", "quiet_edges", "blow_on", "keep_quiet", "lick_alternate", "brain_on", "lick_only", "keep_flow")

def clean_presets(data):               # 파일에서 읽은 것 중 쓸 수 있는 값만
    out = {}
    for name, values in data.items():
        if name in MOVED and ("swap_count" in values or "fill_short" in values):
            continue                   # 예전 버전이 적어 둔 기본 프리셋: 이제는 탭의 설정
        good = {}
        for k, v in values.items():
            if k in PRESET_BOOLS and isinstance(v, bool):
                good[k] = v
            elif k in PRESET_KEYS and k not in PRESET_BOOLS:
                try:
                    n = float(v)                                      # 겹치기와 dB 값은 음수도 됨
                    if abs(n) < float("inf") and (n >= 0 or k in ("xfade_s", "ceiling", "out_gain_db", "blow_gain_db")):
                        good[k] = str(v).strip()
                except (TypeError, ValueError):
                    pass
        if str(name).strip() and good:
            out[str(name).strip()] = good
    return out


def merge_presets(*sources):           # 기본 제공 셋이 항상 먼저, 그 뒤에 직접 만든 것
    out = {n: dict(v) for n, v in PRESETS.items()}
    for data in sources:
        for name, values in data.items():
            name = RENAMED.get(name, name)
            if name in PRESETS and "ear_rest_s" not in values:   # 예전 버전이 presets.json 에 적어 둔 기본 셋은 새 값을 씀
                continue
            out[name] = {**PRESET_COMMON, **out.get(name, {}), **values}
    return out


FLAGS = [("blow_on", "미미후(귀에 바람 불기) 넣기", True),
         ("lick_alternate", "겹치지 않고 원본 좌우 소리 그대로", False),
         ("brain_on", "뇌 핥기(좌우로 움직이기) 적용", False),
         ("keep_flow", "원본 템포로 이어 붙이기", False),
         ("fill_short", "부족한 분량 재활용", False),
         ("blow_left_first", "첫 바람을 왼쪽 귀에서 시작", True),
         ("keep_order", "원래 순서 그대로 겹치기", False), ("trim", "한쪽이 많으면 반대쪽 귀로 옮기기", False),
         ("match_level", "좌우 CV 평균 음량 맞추기 (좌우 CV를 따로 골랐을 때)", True),
         ("split", "전체를 약 20분씩 나눠 저장", False),
         ("center_remove", "중앙 소리를 어디서든 지움으로 표시", False),
         ("drop_center", "양쪽 귀에 똑같이 나는 소리 지우기", True),
         ("lick_only", "미미나메(귀 핥기)만 남기기", True),
         ("music_on", "노래·배경음악이 들리는 곳 지우기", True),
         ("wave_on", "학습한 자료를 바탕으로 판단하기", True),
         ("quiet_edges", "조용한 틈에서 자르고 잇기", True),
         ("keep_quiet", "조용한 부분 그대로 틀기", False),
         ("use_gpu", "GPU로 분석하기 (NVIDIA만)", True)]
# (설정 이름, 화면 이름, {화면에 보이는 값: build.py 에 넘기는 값})
CONCAT_HELP = ("빠른 이어 붙이기: 다시 압축하지 않고 그대로 붙입니다. 훨씬 빠르고 음질이 그대로지만, 앞뒤 무음 자르기와 이음새 페이드는 하지 않고 "
               "저장 형식도 원본을 따릅니다(영상은 소리만). 파일의 확장자·코덱·샘플레이트·채널이 서로 같아야 합니다.\n\n"
               "일반 이어 붙이기: 무음 자르기와 페이드를 적용해 고른 저장 형식으로 다시 압축합니다. 형식이 서로 달라도 됩니다.")
LEVEL_HELP = "음량 맞춰 이어 붙이기: 파일마다 음량을 재서 비슷하게 맞춘 뒤 일반 방식으로 붙입니다. 파일당 최대 12dB까지만 바꿉니다."
LEVEL_BUTTON = ("음량 맞춰 이어 붙이기", "level")
CONCAT_MIXED = "빠른 이어 붙이기는 확장자가 같은 파일끼리만 됩니다. 고른 파일은 확장자가 서로 달라 일반 방식으로만 붙일 수 있습니다."
CHOICES = [("format", "저장 형식", {"ogg": "ogg", "m4a": "m4a", "mp3": "mp3", "aac": "aac", "opus": "opus", "wav": "wav", "flac": "flac"}),
           ("kbps", "비트레이트 (ogg·m4a)", {"원본과 같게": "source", "320kbps": "320", "256kbps": "256", "192kbps": "192"})]
SEG_KEYS = [("keep_segments", "반드시 남길 구간"), ("remove_segments", "원본에서 지울 구간"),
            ("blow_exclude", "넣지 않을 미미후 구간"), ("blow_segments", "미미후 구간(자동 외 직접 지정)"),
            ("keep_segments_left", "왼쪽 CV에서 남길 구간"), ("keep_segments_right", "오른쪽 CV에서 남길 구간"),
            ("remove_segments_left", "왼쪽 CV에서 지울 구간"), ("remove_segments_right", "오른쪽 CV에서 지울 구간"),
            ("ear_segments", "귀 직접 지정: 이 시간대는 어느 쪽이 미미나메인지")]

EXT = {e[1:] for e in MEDIA[0][1].split()}    # 대기열에 넣을 수 있는 확장자

# 음원(대기열 항목)마다 따로 갖는 설정. PC에 딸린 값(CPU·GPU)과 미리듣기 길이·저장 방식은 모두가 같이 씀
JOB_VALUES = tuple(k for k, *_ in SPECS if k not in ("threads", "sample_s"))
JOB_FLAGS = tuple(k for k, *_ in FLAGS if k not in ("use_gpu", "split"))
TOP_FLAGS = ("center_remove", "drop_center", "blow_on", "blow_left_first", "lick_only", "quiet_edges", "wave_on",
             "music_on", "keep_quiet", "lick_alternate", "brain_on", "fill_short", "keep_flow")           # params.json 맨 위에 적는 켜고 끄기


def same_value(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return bool(a) == bool(b)
    try:
        return abs(float(a) - float(b)) < 1e-6
    except (TypeError, ValueError):
        return a == b


def show(key, v):
    return f"{20 * math.log10(v):.1f}" if key == "ceiling" else f"{v:g}"


def seconds(t):                        # "74:29.4" 처럼 적힌 시각 → 초
    total = 0.0
    for part in t.split(":"):
        total = total * 60 + float(part)
    return total


def natural(p):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", os.path.basename(p))]


def no_focus(layout):                  # 누를 때 생기는 점선 테두리를 ttk 배치에서 뺌
    out = []
    for name, opts in layout:
        kids = no_focus(opts.get("children", []))
        if name.endswith(".focus"):
            out += [(n, dict(o, side=opts.get("side", o.get("side", "top")))) for n, o in kids]
        else:
            out.append((name, dict(opts, children=kids) if kids else opts))
    return out


def write_json(path, data, indent=2):   # 다 쓴 뒤에 바꿔치기: 쓰다가 꺼져도 예전 파일이 남음
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=indent)
    os.replace(path + ".tmp", path)


def wrap2(text, width, font):       # 칸보다 길면 두 줄로(띄어쓰기 우선), 둘째 줄도 넘치면 중앙을 줄임
    text = i18n.tr(text)
    if font.measure(text) <= width:
        return [text]
    cut = len(text)
    while cut > 1 and font.measure(text[:cut]) > width:
        cut -= 1
    space = text.rfind(" ", 0, cut + 1)
    if space > 0 and font.measure(text[space + 1:]) <= width:
        cut = space
    return [text[:cut].strip(), fit(text[cut:].strip(), width, font)]


def centered(lines, font):          # 표의 여러 줄 글은 왼쪽으로 붙으므로 앞을 띄워 줄마다 중앙에 맞춤
    widest, space = max(map(font.measure, lines)), max(1, font.measure(" "))
    return "\n".join(" " * round((widest - font.measure(v)) / 2 / space) + v for v in lines)


def fit(text, width, font):            # 칸보다 긴 이름은 중앙을 줄여 앞뒤(번호·확장자)가 보이게
    text = i18n.tr(text)
    if font.measure(text) <= width:
        return text
    keep = len(text)
    while keep > 4:
        keep -= 1
        short = text[:keep - keep // 2] + "…" + text[len(text) - keep // 2:]
        if font.measure(short) <= width:
            break
    return short


def own_taskbar_icon():                # 윈도우: pythonw 와 따로 묶이게 프로그램 고유 이름을 붙임
    if sys.platform.startswith("win"):
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("AsmrBothEars.Editor")
        except (OSError, AttributeError):
            pass


def flash_taskbar(win):                # 윈도우: 창이 뒤에 있거나 최소화되어 있으면 작업 표시줄 단추에 불을 켬
    if not sys.platform.startswith("win"):
        return
    import ctypes
    from ctypes import wintypes
    class Info(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.UINT), ("hwnd", wintypes.HWND), ("dwFlags", wintypes.DWORD),
                    ("uCount", wintypes.UINT), ("dwTimeout", wintypes.DWORD)]
    try:
        user = ctypes.WinDLL("user32")
        user.GetForegroundWindow.restype = wintypes.HWND
        user.FlashWindowEx.argtypes = [ctypes.POINTER(Info)]
        hwnd = int(win.wm_frame(), 16)
        if user.GetForegroundWindow() != hwnd:       # 2: 작업 표시줄, 12: 창을 볼 때까지
            user.FlashWindowEx(ctypes.byref(Info(ctypes.sizeof(Info), hwnd, 2 | 12, 0, 0)))
    except (OSError, ValueError, AttributeError, tk.TclError):
        pass


def set_window_icon(win):
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icon.ico")
    if sys.platform.startswith("win") and os.path.exists(path):
        try:
            win.iconbitmap(default=path)   # 알림 창 등 다른 창에도 같이 적용
        except tk.TclError:
            pass


APP_TITLE = "ASMR Binaural Editor"
CUSTOM = "커스텀"                       # 프리셋 값을 하나라도 고쳤을 때의 이름


def already_running():
    """이미 켜져 있으면 True(그 창을 앞으로 가져옴). 처음이면 켜져 있는 동안 표시를 쥐고 False"""
    global _single
    if sys.platform.startswith("win"):
        import ctypes
        from ctypes import wintypes
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.CreateMutexW.restype = wintypes.HANDLE
        kernel.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
        _single = kernel.CreateMutexW(None, False, "AsmrBothEars.Editor.single")
        if ctypes.get_last_error() != 183:                 # ERROR_ALREADY_EXISTS
            return False
        user = ctypes.WinDLL("user32")
        found = []
        proc_t = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        user.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        user.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        def look(hwnd, _):
            title, kind = ctypes.create_unicode_buffer(128), ctypes.create_unicode_buffer(64)
            user.GetWindowTextW(hwnd, title, 128); user.GetClassNameW(hwnd, kind, 64)
            if title.value.startswith(i18n.every(APP_TITLE)) and kind.value == "TkTopLevel":
                found.append(hwnd)
            return True
        user.EnumWindows(proc_t(look), 0)
        for hwnd in found[:1]:
            user.IsIconic.argtypes = user.SetForegroundWindow.argtypes = [wintypes.HWND]
            user.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
            if user.IsIconic(hwnd):
                user.ShowWindow(hwnd, 9)                   # SW_RESTORE
            user.SetForegroundWindow(hwnd)
        return True
    import fcntl
    _single = open(os.path.join(tempfile.gettempdir(), f"asmr_both_ears_{os.getuid()}.lock"), "w")
    try:
        fcntl.flock(_single, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return True
    return False


def tell_running():
    dpi.enable()
    root = tk.Tk(); root.withdraw()
    set_window_icon(root)
    messagebox.showinfo(APP_TITLE, "프로그램이 이미 켜져 있습니다. 작업 표시줄에서 확인해 주세요.", parent=root)
    root.destroy()


def start_again(root):                 # bat 으로 다시 켜야 새 버전에 필요한 패키지도 설치됨
    if sys.platform.startswith("win"):
        import ctypes
        from ctypes import wintypes
        ctypes.windll.kernel32.CloseHandle(wintypes.HANDLE(_single))     # 안 풀면 '이미 켜져 있음'이 됨
        os.startfile(os.path.join(root, "ASMR Binaural Editor.bat"))


def suspend_tree(proc, on):
    import signal             # 편집 프로세스와 그 아래 ffmpeg 를 멈추거나 다시 움직임
    if not sys.platform.startswith("win"):
        os.killpg(proc.pid, signal.SIGSTOP if on else signal.SIGCONT)
        return
    import ctypes
    from ctypes import wintypes as w
    k, nt = ctypes.WinDLL("kernel32"), ctypes.WinDLL("ntdll")
    class Entry(ctypes.Structure):
        _fields_ = [("size", w.DWORD), ("usage", w.DWORD), ("pid", w.DWORD), ("heap", ctypes.c_size_t), ("module", w.DWORD),
                    ("threads", w.DWORD), ("parent", w.DWORD), ("pri", w.LONG), ("flags", w.DWORD), ("exe", ctypes.c_char * 260)]
    k.CreateToolhelp32Snapshot.restype = k.OpenProcess.restype = w.HANDLE
    k.Process32First.argtypes = k.Process32Next.argtypes = [w.HANDLE, ctypes.POINTER(Entry)]
    k.CloseHandle.argtypes = nt.NtSuspendProcess.argtypes = nt.NtResumeProcess.argtypes = [w.HANDLE]
    snap, e, kids = k.CreateToolhelp32Snapshot(2, 0), Entry(), {}
    e.size = ctypes.sizeof(Entry)
    ok = k.Process32First(snap, ctypes.byref(e))
    while ok:
        kids.setdefault(e.parent, []).append(e.pid)
        ok = k.Process32Next(snap, ctypes.byref(e))
    k.CloseHandle(snap)
    todo = [proc.pid]
    for pid in todo:
        todo += [c for c in kids.get(pid, []) if c not in todo]
        h = k.OpenProcess(0x0800, False, pid)
        if h:
            (nt.NtSuspendProcess if on else nt.NtResumeProcess)(h)
            k.CloseHandle(h)


def kill_tree(proc):                   # 편집 프로세스와 그 아래 ffmpeg 까지 끝냄
    if proc.poll() is not None:
        return
    try:
        if sys.platform.startswith("win"):
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True,
                           creationflags=subprocess.CREATE_NO_WINDOW)
        else:
            os.killpg(proc.pid, 15)
    except OSError:
        pass
    if proc.poll() is None:
        try:
            proc.terminate()
        except OSError:
            pass


def sharp_icon(win):
    """윈도우: 작업 표시줄이 작은 그림을 늘려 흐려지지 않게, 화면 배율보다 큰 그림을 직접 넘김"""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icon.ico")
    if not sys.platform.startswith("win") or not os.path.exists(path):
        return
    try:
        import ctypes
        from ctypes import wintypes
        user = ctypes.WinDLL("user32")
        user.LoadImageW.restype = wintypes.HANDLE
        user.LoadImageW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT, ctypes.c_int, ctypes.c_int, wintypes.UINT]
        user.GetParent.restype = wintypes.HWND; user.GetParent.argtypes = [wintypes.HWND]
        user.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        win.update_idletasks()
        hwnd = user.GetParent(win.winfo_id())
        for kind, size in ((1, 64), (0, 32)):              # 큰 아이콘(작업 표시줄), 작은 아이콘(창 제목)
            icon = user.LoadImageW(None, path, 1, size, size, 0x10)     # IMAGE_ICON, LR_LOADFROMFILE
            if icon:
                user.SendMessageW(hwnd, 0x80, kind, icon)  # WM_SETICON
    except (OSError, AttributeError):
        pass


class App(BASE):
    def __init__(self):
        own_taskbar_icon()                 # 창을 만들기 전에 해야 작업 표시줄에 파이썬 대신 우리 아이콘이 나옴
        dpi.enable()
        super().__init__()
        dpi.init(self)
        self.title(f"{APP_TITLE}  v{VERSION}")
        set_window_icon(self)
        self.log_path, self.error_open = None, False
        dpi.fit_window(self, 1360, 820, 1200, 720)
        self.base = os.path.dirname(os.path.abspath(__file__))
        S = tk.StringVar
        self.params = S(value=os.path.join(self.base, "params.json"))
        self.left, self.right = S(), S()
        self.out = S(value=os.path.join(os.path.dirname(self.base), "out"))
        self.mode = S(value="sample")
        self.vals = {k: S(value=show(k, d)) for k, _, d, _ in SPECS}
        self.flags = {k: tk.BooleanVar(value=d) for k, _, d in FLAGS}
        self.choices = {k: S(value=next(iter(o))) for k, _, o in CHOICES}
        self.loaded, self.proc, self.photo, self.segs = {}, None, None, {}
        self.saved = self.last_file = ""
        self.updating, self.restart = False, False
        self.play_vol, self.playing, self.player = tk.DoubleVar(value=100), False, None
        self.jobs, self.keys, self.view = [], {}, None        # 대기열, 항목별 구간 이름, 보고 있는 항목
        self.pending, self.running, self.stopped, self.dirty = [], None, False, False
        self.presets = self.load_presets()
        self.base_preset = DEFAULT_PRESET      # 지금 화면 값의 바탕이 된 프리셋
        self.ready, self.filling, self.apply_wait = False, False, False
        self.states_wait, self.shown_reason, self.save_wait = False, {}, None
        self.painting = False
        self.refresh_wait = None
        self._build()
        self.started, self.stage = 0, ""
        self.load(silent=True)
        if self.preset_name.get() not in (*self.presets, CUSTOM):      # 진짜 처음: 기본 프리셋
            self.base_preset = DEFAULT_PRESET
            self.preset_name.set(DEFAULT_PRESET); self.preset(DEFAULT_PRESET)
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        learn_ui.restore()                  # 끊긴 학습이 있으면 되돌림
        self.mode.set("full")              # 켤 때는 항상 전체 만들기
        out = self.loaded.get("gui", {}).get("paths", {}).get("out")
        if out:
            self.out.set(out)
        self.unify_edges()
        self.unify_shared()
        self.unify_shape()
        self.unify_scene()
        self.unify_roles()
        self.interrupted, self.run_mode = [], "full"
        self.load_queue()
        self.after(800, self.offer_resume)
        if self.view is None:
            self.preset_name.set(self.label_for(self.base_preset, self.screen_values()))
        for key in (*JOB_VALUES, *JOB_FLAGS):      # 여기서부터 고친 값은 고른 음원에 저장
            (self.flags if key in self.flags else self.vals)[key].trace_add(
                "write", lambda *_, k=key: self.on_setting(k))
        self.ready = True
        if DND_FILES:
            self.drop_on(self, None)
        self.after(200, lambda: sharp_icon(self))

    def _style(self):
        st = ttk.Style(self); st.theme_use("clam")
        if sys.platform.startswith("win"):
            for n in ("TkDefaultFont", "TkTextFont", "TkHeadingFont", "TkMenuFont"):
                tkfont.nametofont(n).configure(family=i18n.font, size=10)
        self.configure(bg=BG)
        st.configure(".", background=BG, foreground=INK)
        st.configure("TEntry", fieldbackground="white", padding=dp(4))
        st.configure("TButton", padding=(dp(10), dp(5)), background="white")
        st.configure("Go.TButton", background=BLUE, foreground="white", padding=(dp(34), dp(8)))
        st.map("Go.TButton", background=[("disabled", "#A9B4C2"), ("active", "#1D4FA3")])
        st.layout("Bare.TNotebook.Tab", [])      # 탭 줄은 _flow_tabs 가 직접 그림
        st.configure("Treeview", rowheight=max(dp(26), tkfont.nametofont("TkDefaultFont").metrics("linespace") + dp(6)), fieldbackground="white", background="white")
        line_h = tkfont.nametofont("TkDefaultFont").metrics("linespace")
        st.configure("Queue.Treeview", rowheight=line_h * 2 + dp(10))     # 좌우 CV 조합을 두 줄로
        for n in ("TButton", "Go.TButton", "TCheckbutton", "TRadiobutton"):
            base = n if n != "Go.TButton" else "TButton"
            st.layout(n, no_focus(st.layout(base)))
        st.map("TCheckbutton", background=[("disabled", BG)])
        # clam 의 체크 표시는 X 라 '끔'처럼 보여서 ✓ 그림으로 바꿈
        self.ticks = self._tick(False), self._tick(True), self._tick(True, "#A9B1BD")
        st.element_create("Tick.indicator", "image", self.ticks[0],
                          ("disabled", "selected", self.ticks[2]), ("selected", self.ticks[1]), sticky="w")
        def swap(layout):
            return [("Tick.indicator" if n == "Checkbutton.indicator" else n,
                     dict(o, children=swap(o["children"])) if "children" in o else o) for n, o in layout]
        st.layout("TCheckbutton", swap(st.layout("TCheckbutton")))
        base = tkfont.nametofont("TkDefaultFont").actual()
        size = abs(base["size"])
        self.f_name = tkfont.Font(family=base["family"], size=size, weight="bold")
        self.f_desc = tkfont.Font(family=base["family"], size=max(8, size - 1))
        self.f_sec = tkfont.Font(family=base["family"], size=size + 1, weight="bold")
        for n, bg in (("Row.TCheckbutton", "white"), ("Off.TCheckbutton", OFF_BG)):
            st.configure(n, background=bg)
            st.map(n, background=[("disabled", bg), ("active", bg)])
        st.configure("Treeview.Heading", relief="flat", background="#E6EAF0", padding=(dp(6), dp(5)))
        st.map("Treeview.Heading", background=[("active", "#D5DEEB")])
        st.map("Treeview", background=[("selected", "#CFE0FC")], foreground=[("selected", INK)])
        st.configure("Horizontal.TProgressbar", background=BLUE, troughcolor="#E2E7EF", bordercolor="#E2E7EF",
                     lightcolor=BLUE, darkcolor=BLUE, thickness=dp(8))
        st.configure("TScrollbar", arrowsize=dp(13))
        st.configure("TCombobox", arrowsize=dp(13), padding=dp(1))
        # clam 은 고른 뒤 포커스가 남은 칸을 진한 선택색으로 칠함 → 고르기 전과 같은 색을 유지
        grey = "#dcdad5"
        st.map("TCombobox", fieldbackground=[("readonly", grey), ("disabled", grey)],
               selectbackground=[("readonly", grey), ("!focus", grey)],
               foreground=[("disabled", "#999999"), ("readonly", INK)],
               selectforeground=[("disabled", "#999999"), ("readonly", INK), ("!focus", INK)])
        st.configure("TRadiobutton", indicatorsize=dp(10))

    def _tick(self, on, color=BLUE):                   # 체크 상자 그림(오른쪽 6픽셀은 글자와의 간격)
        img = tk.PhotoImage(master=self, width=dp(22), height=dp(16))
        def box(c, x0, y0, x1, y1):
            img.put(c, to=(dp(x0), dp(y0), dp(x1), dp(y1)))
        box(color if on else "#8A94A3", 0, 0, 16, 16)
        box(color if on else "white", 1, 1, 15, 15)
        if on:
            for x, y in ((3, 6), (4, 7), (5, 8), (6, 9), (7, 8), (8, 7), (9, 6), (10, 5), (11, 4), (12, 3)):
                box("white", x, y, x + 1, y + 3)
        return img

    def after_resize(self, key, job):      # 창 크기를 끄는 동안에는 미루고, 멈추면 한 번만 함
        waiting = self.__dict__.setdefault("resize_waiting", {})
        if key in waiting:
            self.after_cancel(waiting[key])
        waiting[key] = self.after(150, lambda: (waiting.pop(key, None), job()))

    def hold_size(self, e):                # 끄는 동안에는 내용을 그대로 두고, 멈추면 한 번만 새 크기에 맞춤
        if e.widget is not self or (e.width, e.height) == self.window_size:     # 창 이동은 무시
            return
        first, self.window_size = self.window_size is None, (e.width, e.height)
        w, h = self.page.winfo_width(), self.page.winfo_height()
        if first or w <= 1:
            return
        if self.page.place_info().get("relwidth") != "0":
            self.page.place_configure(relwidth=0, relheight=0, width=w, height=h)
        self.after_resize("page", lambda: self.page.place_configure(relwidth=1, relheight=1, width="", height=""))

    def add_tip(self, widget, text_at):    # 마우스를 올리면 잘린 이름 전체를 보여 줌
        state = dict(win=None, after=None, text=None)
        def hide(*_):
            if state["after"]:
                widget.after_cancel(state["after"])
            if state["win"]:
                state["win"].destroy()
            state.update(win=None, after=None, text=None)
        def pop(text, x, y):
            state["after"], state["win"] = None, tk.Toplevel(widget)
            state["win"].wm_overrideredirect(True)
            state["win"].wm_geometry(f"+{x + dp(14)}+{y + dp(18)}")
            tk.Label(state["win"], text=text, justify="left", bg="#FFFFE8", fg=INK, relief="solid", bd=1,
                     padx=8, pady=4, wraplength=dp(520)).pack()
        def move(e):
            text = text_at(e)
            if text != state["text"]:
                hide()
                if text:
                    state.update(text=text, after=widget.after(500, pop, text, e.x_root, e.y_root))
        widget.bind("<Motion>", move, add="+")
        for event in ("<Leave>", "<ButtonPress>", "<MouseWheel>"):
            widget.bind(event, hide, add="+")

    def queue_tip(self, e):
        job = self.job(self.qtree.identify_row(e.y))
        if not job:
            return None
        base = job.get("base")
        note = f"\n프리셋: {CUSTOM} ({base} 에서 고침)" if job.get("preset") == CUSTOM and base else ""
        return "\n".join(os.path.basename(p) for p in job["paths"]) + note

    def review_tip(self, e):
        row = self.tree.identify_row(e.y)
        column = self.tree.identify_column(e.x)
        if row and column == "#6":
            return self.source_name(self.items[int(row)]["who"])
        if row and column == "#5":
            return self.tree.set(row, "n") or None

    def language_menu(self, parent):
        menu, self.language = tk.Menu(parent, tearoff=False), tk.StringVar(value=i18n.saved())
        for code, name in [("auto", "Auto (System)"), *i18n.available()]:
            menu.add_radiobutton(label=name, value=code, variable=self.language, command=self.set_language)
        return menu

    # ---- 업데이트
    def update_off(self):                  # 이 파일이 있으면 켤 때 확인하지 않음
        return os.path.join(self.base, "update_off.txt")

    def set_auto_update(self):
        try:
            if self.auto_update.get():
                if os.path.exists(self.update_off()):
                    os.remove(self.update_off())
            else:
                open(self.update_off(), "w").close()
        except OSError as e:
            messagebox.showerror("오류", f"설정을 저장하지 못했습니다: {e}")

    def in_background(self, work, done):   # 인터넷을 쓰는 일은 화면이 멈추지 않게 따로. done(결과, 오류)
        box = []

        def run():
            try:
                box.append((work(), None))
            except Exception as e:
                box.append((None, e))

        def poll():
            if box:
                done(*box[0])
            else:
                self.after(200, poll)
        threading.Thread(target=run, daemon=True).start()
        self.after(200, poll)

    def check_update(self, manual=False):
        if self.updating:
            return

        def done(info, error):
            self.updating = False
            if error:
                if manual:
                    messagebox.showwarning("알림", f"업데이트를 확인하지 못했습니다: {error}")
            elif info:
                self.offer_update(info)
            elif manual:
                messagebox.showinfo("알림", f"최신 버전입니다. (v{VERSION})")
        self.updating = True
        self.in_background(lambda: updater.check(VERSION), done)

    def busy(self):                        # 작업 중이거나 다른 창이 떠 있으면 방해하지 않음
        return self.proc is not None or bool(self.tk.call("grab", "current"))     # grab_current() 는 드롭다운이 열린 동안 예외

    def offer_update(self, info):
        if self.busy():
            return self.after(5000, self.offer_update, info)
        if self.updating or not messagebox.askyesno(
                "업데이트", f"새 버전 v{info['version']} 이 나왔습니다. (지금 v{VERSION})\n"
                "지금 업데이트할까요? 프로그램이 다시 켜집니다."):
            return

        def done(path, error):
            if error:
                self.updating = False
                return messagebox.showerror("오류", f"업데이트하지 못했습니다: {error}")
            self.install_update(path, info["version"])
        self.updating = True
        self.in_background(lambda: updater.download(info), done)

    def install_update(self, path, version):
        if self.busy():                    # 받는 동안 작업을 시작했으면 끝난 뒤에
            return self.after(5000, self.install_update, path, version)
        try:
            updater.apply(path, os.path.dirname(self.base), version)
        except Exception as e:
            self.updating = False
            new_log("error", traceback.format_exc())
            return messagebox.showerror("오류", f"업데이트하지 못했습니다: {e}")
        finally:
            try:
                os.remove(path)
            except OSError:
                pass
        self.restart = True
        self.on_close()

    def set_language(self):
        try:
            i18n.save(self.language.get())
        except OSError as e:
            messagebox.showerror("오류", f"언어 설정을 저장하지 못했습니다: {e}")
            return
        if i18n.resolve(self.language.get()) == i18n.code:     # 화면 언어가 그대로면 끄지 않음
            return
        messagebox.showinfo("언어", "확인을 누르면 프로그램이 종료됩니다. 다시 켜면 선택한 언어로 바뀝니다.")
        self.on_close()

    def _build(self):
        self._style()
        menu = tk.Menu(self)
        for title, items in (("파일", (("나뉘어진 파일 추가", self.pick_parts), ("파일 이어 붙이기", self.run_concat), ("저장 폴더 열기", self.open_out),
                                      ("음성 폴더 열기", self.open_audio), ("로그 폴더 열기", self.open_logs),
                                      ("저장 공간 정리", self.clean_storage), ("오류 보고 묶음 만들기", self.make_report))),
                             ("설정", (("설정 저장", self.save_clicked), ("설정 불러오기", self.open_preset),
                                      ("다른 이름으로 저장", self.save_as), ("기본값으로", self.reset),
                                      ("램·저장 공간", self.storage_dialog))),
                             ("학습", (("검토 전 학습", lambda: learn_ui.before_review(self)),
                                      ("검토 후 학습", lambda: learn_ui.after_review(self)),
                                      ("마지막 학습 되돌리기", lambda: learn_ui.undo(self)))),
                             ("도움말", (("업데이트 확인", lambda: self.check_update(manual=True)),
                                       ("사용 안내", lambda: self.open_doc("README.txt")),
                                       ("라이선스 안내", lambda: self.open_doc(os.path.join("docs", "THIRD_PARTY_NOTICES.txt")))))):
            sub = tk.Menu(menu, tearoff=False); menu.add_cascade(label=title, menu=sub)
            for t, cmd in items:
                sub.add_command(label=t, command=cmd)
            if title == "설정":
                sub.add_separator()
                sub.add_cascade(label="언어 / Language", menu=self.language_menu(sub))
                self.auto_update = tk.BooleanVar(value=not os.path.exists(self.update_off()))
                sub.add_checkbutton(label="켤 때 업데이트 확인", variable=self.auto_update, command=self.set_auto_update)
        self.config(menu=menu)

        page = self.page = ttk.Frame(self)      # 화면 전체를 담는 틀(창 크기를 끄는 동안 고정, hold_size)
        page.place(x=0, y=0, relwidth=1, relheight=1)
        self.window_size = None
        self.bind("<Configure>", self.hold_size, add="+")
        side = ttk.Frame(page); side.pack(side="left", fill="y", padx=(14, 0), pady=10)
        main = ttk.Frame(page); main.pack(side="left", fill="both", expand=True)

        # ---- 왼쪽: 대기열
        ttk.Label(side, text="대기열 (위에서부터 하나씩 만듦)").pack(anchor="w")
        r = ttk.Frame(side); r.pack(fill="x", pady=(4, 4))
        ttk.Button(r, text="파일 추가", command=self.pick_files).pack(side="left", fill="x", expand=True)
        ttk.Button(side, text="검토 전 학습", command=lambda: learn_ui.before_review(self)).pack(
            side="bottom", fill="x", pady=(8, 0))
        duo_box = ttk.Frame(side); duo_box.pack(side="bottom", fill="x")
        r = ttk.Frame(side); r.pack(side="bottom", fill="x", pady=(4, 8))
        for t, cmd in (("다시 하기", self.redo_jobs), ("빼기", self.remove_jobs), ("비우기", self.clear_jobs)):
            ttk.Button(r, text=t, command=cmd).pack(side="left", fill="x", expand=True, padx=(0, 0 if t == "비우기" else 4))
        box = ttk.Frame(side); box.pack(fill="both", expand=True)
        self.qtree = ttk.Treeview(box, columns=("name", "preset", "state"), show="headings", selectmode="extended", height=8,
                                  style="Queue.Treeview")
        for c, t, wd in (("name", "항목", dp(158)), ("preset", "프리셋", dp(112)), ("state", "상태", dp(62))):
            self.qtree.heading(c, text=t, command=lambda c=c: self.sort_jobs(c))
            self.qtree.column(c, width=wd, stretch=c == "name")
        self.qtree.column("state", anchor="center"); self.qtree.column("preset", anchor="center")
        self.qtree.tag_configure("odd", background="#F1F4F9")
        self.divider = tk.Frame(self.qtree, width=1, bg="#9AA5B4")     # 항목 | 프리셋 경계선
        self.divider2 = tk.Frame(self.qtree, width=1, bg="#9AA5B4")    # 프리셋 | 상태 경계선
        self.drop_line = tk.Frame(self.qtree, height=max(3, dp(3)), bg=BLUE)   # 끌어 옮길 때 들어갈 자리
        self.ghost = tk.Label(self.qtree, bg="#FFFFE8", fg=INK, relief="solid", bd=1, padx=6, pady=2)   # 끄는 항목 이름
        self.band_lines = [tk.Frame(self.qtree, bg=BLUE) for _ in range(4)]     # 범위 선택 사각형(위·아래·왼쪽·오른쪽)
        self.qtree.tag_configure("cut", foreground="#9AA5B4")          # 잘라낸 항목
        scroll = ttk.Scrollbar(box, command=self.qtree.yview); self.qtree.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y"); self.qtree.pack(side="left", fill="both", expand=True)
        for event in ("<B1-Motion>", "<ButtonRelease-1>"):
            self.qtree.bind(event, lambda e: self.after_idle(self.queue_layout), add="+")
        self.qtree.bind("<Configure>", lambda e: self.after_resize("queue", self.queue_layout), add="+")
        self.drag, self.anchor, self.cut, self.undo_order, self.sorted_by = None, None, [], [], None
        for event in ("<ButtonPress-1>", "<B1-Motion>", "<Motion>"):   # 칸 경계는 고정(끌면 '상태' 칸이 밀려남). 먼저 걸어야 함
            self.qtree.bind(event, lambda e: "break" if self.qtree.identify_region(e.x, e.y) == "separator" else None, add="+")
        self.qtree.bind("<ButtonPress-1>", self.drag_start, add="+")
        self.qtree.bind("<B1-Motion>", self.drag_move, add="+")
        self.qtree.bind("<ButtonRelease-1>", self.drag_end, add="+")
        self.qtree.bind("<<TreeviewSelect>>", self.on_job)
        self.add_tip(self.qtree, self.queue_tip)
        self.bind_queue_keys()
        self.qtree.bind("<Double-Button-1>", self.double_click)

        ttk.Label(side, text="설정은 음원마다 저장 · Ctrl·Shift 다중 선택 · 오른쪽 클릭", foreground=SUB).pack(
            side="bottom", anchor="w", pady=(2, 10), before=box)
        pick = ttk.Frame(side); pick.pack(side="bottom", fill="x", pady=(6, 0), before=box)   # 고른 항목의 프리셋
        ttk.Label(pick, text="고른 항목 프리셋").pack(side="left")
        self.job_preset = tk.StringVar()
        self.job_preset_box = i18n.Combobox(pick, textvariable=self.job_preset, state="readonly", width=16, justify="center")
        self.job_preset_box.pack(side="left", fill="x", expand=True, padx=(6, 0))
        self.job_preset_box.configure(postcommand=lambda: self.job_preset_box.configure(values=list(self.presets)))
        self.job_preset_box.bind("<<ComboboxSelected>>", lambda e: (self.assign_preset(self.job_preset.get()),
                                                                    self.job_preset_box.selection_clear()))
        if DND_FILES:
            self.drop_on(self.qtree, None)

        # ---- 왼쪽 아래: 좌우 CV 조합 (칸마다 파일 하나, 조합을 대기열에 쌓음)
        duo = ttk.Frame(duo_box); duo.pack(fill="x")
        ttk.Label(duo, text="좌우 CV를 따로 고르기").pack(anchor="w")
        for label, var in (("왼쪽 CV", self.left), ("오른쪽 CV", self.right)):
            name = ttk.Label(duo, text=label); name.pack(anchor="w", pady=(4, 0))
            r = ttk.Frame(duo); r.pack(fill="x")
            entry = ttk.Entry(r, textvariable=var, width=24); entry.pack(side="left", fill="x", expand=True)
            ttk.Button(r, text="파일", command=lambda v=var: self.pick(v, "f")).pack(side="left", padx=(4, 0))
            if DND_FILES:
                for w in (name, entry):
                    self.drop_on(w, var)
            var.trace_add("write", lambda *_, e=entry: e.after_idle(e.xview_moveto, 1))
        ttk.Checkbutton(duo, text="좌우 CV 평균 음량 맞추기", variable=self.flags["match_level"]).pack(anchor="w", pady=(6, 0))
        ttk.Button(duo, text="이 조합을 대기열에 넣기", command=self.add_duo).pack(fill="x", pady=(6, 0))

        # ---- 오른쪽: 저장 위치, 실행, 탭
        head = self.head = ttk.Frame(main); head.pack(fill="x")     # [목록 크게] 때 접는 설정 줄
        top = ttk.Frame(head); top.pack(fill="x", padx=14, pady=(10, 4))
        name = ttk.Label(top, text="저장할 폴더", width=-13); name.pack(side="left")
        entry = ttk.Entry(top, textvariable=self.out); entry.pack(side="left", fill="x", expand=True, padx=4)
        if DND_FILES:
            for w in (name, entry):
                self.drop_on(w, self.out)
        ttk.Button(top, text="폴더", command=lambda: self.pick(self.out, "d")).pack(side="left", padx=2)
        ttk.Button(top, text="결과 듣기", command=self.play_result).pack(side="left", padx=2)

        save = ttk.Frame(head); save.pack(fill="x", padx=14, pady=4)
        boxes = {}
        for key, label, options in CHOICES:
            ttk.Label(save, text=label.split(" (")[0], width=-13 if key == "format" else 0).pack(side="left")
            boxes[key] = i18n.Combobox(save, textvariable=self.choices[key], values=list(options), state="readonly",
                                      width=7 if key == "format" else 11)
            boxes[key].pack(side="left", padx=(4, 18))
        ttk.Checkbutton(save, text="약 20분씩 나눠 저장", variable=self.flags["split"]).pack(side="left")
        ttk.Button(save, text="음성 폴더 열기", command=self.open_audio).pack(side="right")
        def lossless(*_):                  # wav·flac 은 무손실이라 비트레이트를 고르지 않음
            boxes["kbps"].state(["disabled" if self.choices["format"].get() in ("wav", "flac") else "!disabled"])
        self.choices["format"].trace_add("write", lossless); lossless()

        row = ttk.Frame(head); row.pack(fill="x", padx=14, pady=4)
        ttk.Label(row, text="결과 음량", width=-13).pack(side="left")
        gain, shown = tk.DoubleVar(), tk.StringVar()
        ttk.Scale(row, from_=-12, to=12, variable=gain, length=dp(240),
                  command=lambda v: self.vals["out_gain_db"].set(f"{round(float(v)):d}")).pack(side="left", padx=(4, 8))
        ttk.Label(row, textvariable=shown, width=-8).pack(side="left")
        ttk.Button(row, text="원래대로", command=lambda: self.vals["out_gain_db"].set("0")).pack(side="left", padx=2)
        ttk.Label(row, text="+ 크게 · − 작게").pack(side="left", padx=8)
        def gain_text(*_):
            try:
                v = float(self.vals["out_gain_db"].get())
            except ValueError:
                return
            gain.set(v); shown.set(f"{v:+g} dB" if v else "0 dB")
        self.vals["out_gain_db"].trace_add("write", gain_text); gain_text()

        row = ttk.Frame(head); row.pack(fill="x", padx=14, pady=4)
        ttk.Label(row, text="프리셋", width=-13).pack(side="left")
        self.preset_name = tk.StringVar()
        self.preset_box = i18n.Combobox(row, textvariable=self.preset_name, values=list(self.presets),
                                       state="readonly", width=24, justify="center")
        self.preset_box.pack(side="left", padx=(4, 8))
        for box in (self.preset_box, self.job_preset_box):        # 펼친 목록도 중앙 정렬
            popdown = self.tk.eval(f"ttk::combobox::PopdownWindow {box}")
            self.tk.call(f"{popdown}.f.l", "configure", "-justify", "center")
        self.preset_box.bind("<<ComboboxSelected>>", lambda e: (self.assign_preset(self.preset_name.get()),
                                                                self.preset_box.selection_clear(), self.remember()))
        for t, cmd in (("추가", self.preset_add), ("이름 변경", self.preset_rename), ("삭제", self.preset_delete),
                       ("내보내기", self.preset_export), ("가져오기", self.preset_import)):
            ttk.Button(row, text=t, width=0, command=cmd).pack(side="left", padx=2)
        preset_note = ttk.Label(head, width=1, justify="left", foreground="#555555")
        preset_note.bind("<Configure>", lambda e: preset_note.configure(wraplength=max(1, e.width - 4)))   # 창 너비를 따라 줄바꿈
        preset_row = row                     # note_text 가 읽는 이름은 아래(note)에서 다시 쓰지 않는 것으로
        def note_text(*_):                   # 설명이 있는 프리셋을 골랐을 때만 프리셋 줄 아래에 보임
            text = PRESET_NOTES.get(self.preset_name.get(), "")
            preset_note.configure(text=text)
            if text: preset_note.pack(fill="x", padx=14, after=preset_row)
            else: preset_note.pack_forget()
        self.preset_name.trace_add("write", note_text)

        bar = self.run_bar = ttk.Frame(main); bar.pack(fill="x", padx=14, pady=4)
        self.run_btn = ttk.Button(bar, text="시작", style="Go.TButton", command=self.run_build)
        self.run_btn.pack(side="left")
        self.stop_btn = ttk.Button(bar, text="중단", command=self.stop); self.stop_btn.pack(side="left", padx=6)
        self.stop_btn.state(["disabled"])
        self.paused = False
        self.pause_btn = ttk.Button(bar, text="일시정지", command=self.toggle_pause); self.pause_btn.pack(side="left")
        self.pause_btn.state(["disabled"])
        self.cat_btn = ttk.Button(bar, text="파일 이어 붙이기", command=self.run_concat)
        for m, t in (("full", "전체"), ("sample", "미리듣기"), ("blow", "미미후 부분만"), ("analyze", "지워질 부분 확인")):
            ttk.Radiobutton(bar, text=t, variable=self.mode, value=m).pack(side="left", padx=8)
            if m == "sample":
                ttk.Entry(bar, textvariable=self.vals["sample_s"], width=5).pack(side="left", padx=(0, 2))
                ttk.Label(bar, text="초").pack(side="left", padx=(0, 8))

        prog = ttk.Frame(main); prog.pack(fill="x", padx=14)
        self.status = i18n.Var(value="파일을 대기열에 넣고 시작을 누르세요." + (
            " 탐색기에서 여러 개를 끌어다 놓아도 됩니다." if DND_FILES else " 끌어다 놓기를 쓰려면 'ASMR Binaural Editor.bat' 으로 실행해 주세요."))
        self.bar = ttk.Progressbar(prog, maximum=100); self.bar.pack(fill="x", pady=2)
        line = ttk.Label(prog, textvariable=self.status, width=1, justify="left")   # width=1: 긴 글이 창을 밀지 않고 칸 폭을 따름
        line.pack(fill="x")
        line.bind("<Configure>", lambda e: line.configure(wraplength=max(1, e.width - 4)))   # 넘치면 다음 줄로

        strip = self.strip = tk.Frame(main, bg=BG, height=30); strip.pack(fill="x", padx=14, pady=(8, 0))
        nb = self.nb = ttk.Notebook(main, style="Bare.TNotebook"); nb.pack(fill="both", expand=True, padx=14, pady=(2, 8))
        self.tabs, self.tab_group, self.last_tab, self.shown_group = [], {}, {}, None
        self.groups = {}              # 묶음 단추: 누르면 그 묶음의 탭만 보임
        for g in ("분석", "설정"):
            b = self.groups[g] = tk.Label(strip, text=g, padx=12, pady=4, cursor="hand2", highlightthickness=1)
            b.bind("<Button-1>", lambda e, g=g: self.open_group(g))
        def tab(name, group="설정"):
            f = ttk.Frame(nb, padding=10); nb.add(f, text=name)
            t = tk.Label(strip, text=name, padx=7, pady=4, cursor="hand2", highlightthickness=1)
            t.bind("<Button-1>", lambda e, f=f: self.open_tab(f))
            self.tabs.append((t, f)); self.tab_group[str(f)] = group; return f
        strip.bind("<Configure>", lambda e: self._flow_tabs(e.width))
        nb.bind("<<NotebookTabChanged>>", lambda e: self._mark_tab())

        self.log_tab = f = tab("진행 상황", "분석")
        self.log = tk.Text(f, relief="flat"); self.log.pack(fill="both", expand=True)

        f = self.review_tab = tab("검토", "분석")
        note = ttk.Label(f, justify="left", text="행을 누르면 재생 · 더블클릭이나 Enter: 포함/미포함 바꾸기 · Delete: 미포함 · "
                         "Shift/Ctrl 로 여러 행 고르기 · 오른쪽 클릭: 판정 바꾸기 · 바꾼 내용은 [시작]을 눌러야 결과에 반영됩니다.")
        note.pack(fill="x")
        note.bind("<Configure>", lambda e: note.configure(wraplength=e.width))
        top = ttk.Frame(f); top.pack(fill="x", pady=(6, 0))
        ttk.Button(top, text="학습", command=lambda: learn_ui.after_review(self)).pack(side="right")
        big_btn = ttk.Button(top, text="목록 크게"); big_btn.pack(side="right", padx=(0, 6))
        def toggle_big():                  # 위쪽 설정 줄과 안내를 접고 파형을 낮춰 목록을 넓힘
            big = self.big = not getattr(self, "big", False)
            if big:
                note.pack_forget()
            else:
                note.pack(fill="x", before=top)
            fold()
            self.wave.configure(height=dp(60 if big else 110))
            big_btn.configure(text="원래 크기" if big else "목록 크게")
        big_btn.configure(command=toggle_big)
        def fold(*_):                      # 위쪽 설정 줄은 '크게' 상태의 검토 탭에서만 접음
            if getattr(self, "big", False) and self.nb.select() == str(self.review_tab):
                self.head.pack_forget()
            elif not self.head.winfo_manager():
                self.head.pack(fill="x", before=self.run_bar)
        self.nb.bind("<<NotebookTabChanged>>", fold, add="+")
        ttk.Label(top, text="보기").pack(side="left", padx=(0, 4))
        self.show_only = tk.StringVar(value=FILTERS[0])
        box = i18n.Combobox(top, textvariable=self.show_only, values=FILTERS, state="readonly", width=16)
        box.pack(side="left", padx=(0, 12))
        box.bind("<<ComboboxSelected>>", lambda e: (self.fill(), self.tree.focus_set()))
        self.review_info = i18n.Var()
        self.review_info_label = ttk.Label(top, textvariable=self.review_info)
        self.review_info_label.pack(side="left")
        self.items, self.sort = [], None        # sort = (열, 거꾸로) 또는 원래 순서
        self.sources, self.sound = {}, None     # 검토 목록의 원본 파일, 마지막으로 읽은 행의 소리
        table = ttk.Frame(f)
        self.tree = ttk.Treeview(table, columns=("on", "k", "s", "d", "n", "w"), show="headings", height=9, selectmode="extended")
        self.heads = {"on": "반영", "k": "판정", "s": "원본 시각", "d": "길이", "n": "비고", "w": "음원"}
        for c, wd in (("on", 70), ("k", 125), ("s", 140), ("d", 60), ("n", 220), ("w", 160)):   # 비고·음원 칸이 늘어남
            self.tree.heading(c, text=self.heads[c], command=lambda c=c: self.sort_by(c))
            self.tree.column(c, width=dp(wd), minwidth=dp(50), anchor="center", stretch=c in ("n", "w"))
        self.tree.tag_configure("odd", background="#F5F7FA")
        self.tree.tag_configure("warn", background="#FFF3DF")
        self.tree.tag_configure("off", foreground="#8A94A3")
        scroll = ttk.Scrollbar(table, command=self.tree.yview); self.tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y"); self.tree.pack(side="left", fill="both", expand=True)
        self.empty = tk.Label(self.tree, bg="white", fg="#8A94A3")
        for event in ("<Configure>", "<ButtonRelease-1>"):      # 칸 폭이 바뀌면 긴 이름을 다시 줄임
            self.tree.bind(event, lambda e: self.after_resize("names", self.fit_names), add="+")
        self.tree.bind("<Double-1>", lambda e: self.tree.identify_region(e.x, e.y) == "cell" and self.toggle())
        self.add_tip(self.tree, self.review_tip)
        self.wave = tk.Canvas(f, height=dp(110), bg="white", highlightthickness=1, highlightbackground="#CBD2DC")
        self.tree.bind("<<TreeviewSelect>>", self.on_pick)
        self.tree.bind("<Return>", lambda e: self.toggle())
        self.tree.bind("<Delete>", lambda e: self.set_included(False))
        self.tree.bind("<Control-a>", lambda e: self.tree.selection_set(self.tree.get_children()))
        self.kind_menu = tk.Menu(self, tearoff=False)
        for name, keep in review.CATEGORIES:
            if name == review.SKIP:
                continue
            how = "바람 불기" if name == "미미후" else "살림" if keep else "지움"
            self.kind_menu.add_command(label=f"{i18n.tr(review.shown(name))}  →  {i18n.tr(how)}", command=lambda n=name: self.set_kind(n))
        self.row_menu = tk.Menu(self, tearoff=False)
        self.row_menu.add_command(label="포함", command=lambda: self.set_included(True))
        self.row_menu.add_command(label="미포함", command=lambda: self.set_included(False))
        self.row_menu.add_separator()
        self.row_menu.add_cascade(label="판정 바꾸기", menu=self.kind_menu)
        for event in (("<Button-2>", "<Control-Button-1>") if sys.platform == "darwin" else ("<Button-3>",)):
            self.tree.bind(event, self.on_menu)
        self.bind_all("<space>", self.on_space)
        learn_ui.space_key(self)
        self.wave.bind("<Configure>", lambda e: self.after_resize("wave", self.draw))
        self.wave.bind("<Button-1>", lambda e: (self.wave.focus_set(), self.play(e.x / max(1, self.wave.winfo_width()))))
        r = ttk.Frame(f); r.pack(side="bottom", fill="x", pady=(6, 0))
        self.play_btn = ttk.Button(r, text="▶ 재생", width=-10, command=self.play_pause)
        self.play_btn.pack(side="left", padx=(0, 6))
        for t, cmd in (("■ 정지", self.silence), ("✓ 포함", lambda: self.set_included(True)),
                       ("✕ 미포함", lambda: self.set_included(False))):
            ttk.Button(r, text=t, width=-8, command=cmd).pack(side="left", padx=(0, 6))
        ttk.Menubutton(r, text="판정 바꾸기", width=-10, menu=self.kind_menu).pack(side="left", padx=(0, 6))
        ttk.Label(r, text="재생 음량").pack(side="left", padx=(8, 4))
        vol_text = tk.StringVar()
        vol = ttk.Scale(r, from_=0, to=100, variable=self.play_vol, length=dp(90)); vol.pack(side="left")
        ttk.Label(r, textvariable=vol_text, width=-5).pack(side="left", padx=(4, 0))
        def vol_changed(*_):               # 슬라이더를 움직이는 동안 재생 중인 소리에 바로 반영
            vol_text.set(f"{round(self.play_vol.get())}%")
            if self.player and sys.platform.startswith("win"):
                self.player.volume = self.play_vol.get() / 100
        self.play_vol.trace_add("write", vol_changed)
        def keep_volume():                 # 창을 X 로 닫지 않아도 남도록 params.json 의 음량만 바로 고침
            self.vol_wait = None
            try:
                path = os.path.join(self.base, "params.json")
                with open(path, encoding="utf-8") as f:
                    data = json.load(f)
                data.setdefault("gui", {})["play_vol"] = round(self.play_vol.get())
                write_json(path, data)
                self.loaded.setdefault("gui", {})["play_vol"] = data["gui"]["play_vol"]
            except (OSError, ValueError, AttributeError):
                pass
        def save_volume(*_):
            if not self.ready:
                return
            if getattr(self, "vol_wait", None):
                self.after_cancel(self.vol_wait)
            self.vol_wait = self.after(500, keep_volume)
        self.play_vol.trace_add("write", save_volume)
        vol_text.set("100%")
        ttk.Label(f, text="스페이스바: 재생/일시정지. 파형을 누르면 그 위치부터. 위: 왼쪽, 아래: 오른쪽. 노란 칸이 고른 행(앞뒤 2초 포함)").pack(side="bottom", anchor="w", pady=(4, 0))
        self.wave.pack(side="bottom", fill="x")
        table.pack(fill="both", expand=True, pady=6)

        f = tab("길이 내역", "분석")
        self.wrap_note = ttk.Label(f, justify="left", text="마지막으로 만들 때 어느 단계에서 얼마나 빠졌는지입니다. 대기열에서 고른 항목의 것을 보여 줍니다.")
        self.wrap_note.pack(anchor="w")
        box = ttk.Frame(f); box.pack(fill="both", expand=True, pady=6)
        self.len_tree = ttk.Treeview(box, columns=("a", "b", "c", "d"), show="headings", height=14, selectmode="none")
        for c, head, wd in (("a", "단계", 230), ("b", "시간", 80), ("c", "남은 시간", 90), ("d", "줄이려면 / 설명", 420)):
            self.len_tree.heading(c, text=head)
            self.len_tree.column(c, width=dp(wd), minwidth=dp(60), anchor="center", stretch=c == "d")
        self.len_tree.tag_configure("odd", background="#F5F7FA")
        self.len_tree.tag_configure("sum", background="#E3ECFB")
        bar = ttk.Scrollbar(box, command=self.len_tree.yview); self.len_tree.configure(yscrollcommand=bar.set)
        xbar = ttk.Scrollbar(box, orient="horizontal", command=self.len_tree.xview)
        self.len_tree.configure(xscrollcommand=xbar.set); xbar.pack(side="bottom", fill="x")
        bar.pack(side="right", fill="y"); self.len_tree.pack(side="left", fill="both", expand=True)

        f = tab("장면 지도", "분석")
        ttk.Label(f, text="파랑: 왼쪽 귀 / 주황: 오른쪽 귀 / 회색: 지운 부분").pack(anchor="w")
        self.map = tk.Canvas(f, bg=BG, highlightthickness=0); self.map.pack(fill="both", expand=True, pady=(8, 0))
        self.shots = []
        self.map.bind("<Configure>", lambda e: self.after_resize("map", self.draw_map))

        self.rows, self.scrollers = {}, []     # 설정 이름 → (입력 칸, 이름 글자, 설명 글자, 원래 설명)
        self.settings_tabs, self.built = {}, {}     # 설정 탭 → (이름, 항목, 내용 틀). 보고 있는 탭만 만듦
        for name, fields in FIELDS.items():
            frame = tab(name)
            self.settings_tabs[str(frame)] = (name, fields, self.scroll_tab(frame))
        nb.bind("<<NotebookTabChanged>>", lambda e: self.show_settings(), add="+")
        for var in (*self.flags.values(), self.vals["blow_after_s"], self.vals["pair_stay"], self.vals["rest_s"],
                    self.vals["swap_count"], self.vals["brain_count"]):
            var.trace_add("write", lambda *_: self.states_later())
        for event in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.bind_all(event, self.on_wheel, add="+")
        self.update_states()

        f = tab("구간 직접 지정")
        self.seg_title = i18n.Var()
        head = ttk.Frame(f); head.pack(fill="x")     # 제목과 예시를 한 줄에 (낮은 화면에서 아래 칸이 사라지지 않게)
        ttk.Label(head, text="예: 1:02-1:05, 4:14.2-4:15.7 (쉼표로 여러 개)").pack(side="right")
        ttk.Label(head, textvariable=self.seg_title, foreground=BLUE).pack(side="left")
        ttk.Label(f, text="귀 직접 지정: 이 시간대는 어느 쪽이 미미나메인지", foreground=BLUE).pack(anchor="w", pady=(4, 0))
        ttk.Label(f, text="한 줄에 하나씩. 예: 0:00-2:35 R · 2분 35초 ~ 5분 왼쪽 · 13:31 ~ 끝까지 오른쪽 · 5:00-5:20 둘 다 (원본 그대로)").pack(anchor="w")
        self.segs["ear_segments"] = tk.Text(f, height=2, relief="solid", bd=1); self.segs["ear_segments"].pack(fill="both", expand=True, padx=4)   # 창이 낮으면 이 칸부터 줄임
        for i, (key, label) in enumerate(k for k in SEG_KEYS if k[0] != "ear_segments"):
            if i % 2 == 0:
                pair = ttk.Frame(f); pair.pack(fill="x", pady=(4, 0))
            col = ttk.Frame(pair); col.pack(side="left", fill="x", expand=True, padx=4)
            ttk.Label(col, text=label).pack(anchor="w")
            self.segs[key] = tk.Text(col, height=2, width=30, relief="solid", bd=1); self.segs[key].pack(fill="x")
        last = self.tabs.pop(-2); self.tabs.append(last); nb.insert("end", last[1])   # 분석·GPU 탭은 맨 뒤로



    def show_settings(self):               # 설정 표는 열린 탭 것만 둠(창 요소가 많으면 창 이동이 느려짐)
        current = self.nb.select()
        self.build_settings(current)
        for tab in [t for t in self.built if t != current]:
            for w in self.settings_tabs[tab][2].winfo_children():
                w.destroy()
            for key in self.built.pop(tab):
                self.rows.pop(key, None); self.shown_reason.pop(key, None)

    def rewrap(self, widget):              # 설명 글의 줄바꿈 폭과 스크롤 안쪽 폭을 지금 크기에 맞춤
        if widget in self.scrollers and widget.winfo_width() > 1:
            widget.itemconfigure("all", width=widget.winfo_width())
        if hasattr(widget, "rewrap") and widget.winfo_width() > 1:
            widget.rewrap(widget.winfo_width())
        for child in widget.winfo_children():
            self.rewrap(child)

    def settle(self, work):                # 설정 영역의 그리기를 멈춘 채 만들고 배치까지 끝낸 뒤 한 번에 보여 줌
        if self.painting:
            return work()
        release = self.hold_paint()
        try:
            work()
            for _ in range(3):             # 폭 → 줄바꿈 → 높이 순서로 자리가 잡힘
                self.update_idletasks()
                if self.nb.select():
                    self.rewrap(self.nametowidget(self.nb.select()))
        finally:
            release()

    def hold_paint(self):                  # 윈도우 전용. 창 전체가 아니라 설정 영역만
        if not sys.platform.startswith("win") or not self.nb.winfo_ismapped():
            return lambda: None
        import ctypes
        user32, hwnd = ctypes.windll.user32, self.nb.winfo_id()
        self.painting = True
        user32.SendMessageW(hwnd, 0x000B, 0, 0)                    # WM_SETREDRAW 끔

        def release():
            self.painting = False
            user32.SendMessageW(hwnd, 0x000B, 1, 0)
            user32.RedrawWindow(hwnd, None, None, 0x0001 | 0x0080 | 0x0100)   # 배경은 지우지 않고 다시 그림
        return release

    def open_tab(self, tab):               # 내용을 안 보이는 상태에서 먼저 만들고 보여 준 뒤, 앞 탭 것을 지움(깜빡임 줄이기)
        def work():
            self.build_settings(str(tab))
            self.nb.select(tab); tab.focus_set()
            self.update_idletasks()
            self.show_settings()
        self.settle(work)

    def build_settings(self, current):
        if current not in self.settings_tabs or current in self.built:
            return
        name, fields, body = self.settings_tabs[current]
        before = set(self.rows)
        if name in NOTES:
            self.wrap_label(body, NOTES[name], INK, bg="#E3ECFB", padx=10, pady=6).pack(fill="x", padx=(0, 8))
        info = {k: (label, help_) for k, label, _, help_ in fields}
        info.update({k: (label, None) for k, label, _ in FLAGS})
        used = []
        for title, keys in SECTIONS[name]:
            self.add_table(body, title, [(k, *info[k]) for k in keys.split()])
            used += keys.split()
        folded = [(k, *info[k]) for k in ("center_remove", *(f[0] for f in fields))
                  if k in FOLDED and (k != "center_remove" or name == "지울 소리")]
        assert {f[0] for f in fields} <= set(used) | {i[0] for i in folded}, name
        if folded:
            self.add_fold(body, folded)
        self.built[current] = set(self.rows) - before
        body.master.yview_moveto(0)
        self.shown_reason.clear()
        self.update_states()

    def scroll_tab(self, frame):            # 넘치는 탭은 세로로 스크롤
        canvas = tk.Canvas(frame, bg=BG, highlightthickness=0)
        bar = ttk.Scrollbar(frame, command=canvas.yview); canvas.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y"); canvas.pack(side="left", fill="both", expand=True)
        body = ttk.Frame(canvas)
        win = canvas.create_window(0, 0, window=body, anchor="nw")
        body.bind("<Configure>", lambda e: canvas.configure(scrollregion=(0, 0, e.width, e.height)))
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(win, width=e.width))
        self.scrollers.append(canvas)
        return body

    def on_wheel(self, e):
        w = e.widget
        while w is not None and not isinstance(w, str):
            if w in self.scrollers:
                if w.yview() != (0.0, 1.0):
                    w.yview_scroll(-1 if e.num == 4 or e.delta > 0 else 1, "units")
                return
            w = w.master

    def wrap_label(self, parent, text, color=SUB, **kw):
        label = tk.Label(parent, text=text, fg=color, justify="left", anchor="w", font=self.f_desc, width=1,
                         **dict(dict(bg=BG), **kw))
        label.rewrap = lambda width: label.configure(wraplength=max(dp(150), width - dp(24)))
        label.bind("<Configure>", lambda e: label.rewrap(e.width))
        return label

    def add_table(self, parent, title, items):     # 소제목 + 이름 | 값 | 설명 표
        if title:
            tk.Label(parent, text=title, font=self.f_sec, fg=BLUE, bg=BG).pack(anchor="w", pady=(14, 4))
        table = tk.Frame(parent, bg=LINE, padx=1); table.pack(fill="x", padx=(0, 8))
        tk.Frame(table, bg=LINE, height=1).pack(fill="x")
        for item in items:
            self.add_row(table, *item)

    def add_row(self, table, key, label, help_):   # help_ 가 None 이면 켜고 끄는 설정
        flag = help_ is None
        help_ = FLAG_HELP.get(key, "") if flag else help_
        unit = re.search(r" ?\((초|dB|개|0~1|최대 dB)\)$", label)
        if unit:
            label, unit = label[:unit.start()], unit[1]
        row = tk.Frame(table, bg="white"); row.pack(fill="x", pady=(0, 1))
        row.columnconfigure(0, minsize=dp(270)); row.columnconfigure(1, minsize=dp(104)); row.columnconfigure(2, weight=1)
        left = tk.Frame(row, bg="white"); left.grid(row=0, column=0, sticky="nw", padx=(12, 8), pady=8)
        name = tk.Label(left, text=label, font=self.f_name, bg="white", fg=INK, justify="left", wraplength=dp(245))
        name.pack(anchor="w")
        badge = tk.Label(left, text="지금은 효과 없음", font=self.f_desc, bg="#C9CFD8", fg=INK, padx=6)
        mid = tk.Frame(row, bg="white"); mid.grid(row=0, column=1, sticky="nw", pady=7)
        suffix = None
        if flag:
            # 'trim'은 "옮기지 않기" 값이라, 화면에서는 뒤집어 체크 = 옮기기
            widget = ttk.Checkbutton(mid, text="적용", variable=self.flags[key], style="Row.TCheckbutton",
                                     onvalue=key != "trim", offvalue=key == "trim")
            widget.pack(side="left")
        else:
            widget = ttk.Entry(mid, textvariable=self.vals[key], width=5, justify="right"); widget.pack(side="left")
            suffix = tk.Label(mid, text=unit or "", bg="white", fg=SUB); suffix.pack(side="left", padx=(4, 0))
        right = tk.Frame(row, bg="white"); right.grid(row=0, column=2, sticky="new", padx=(8, 10), pady=8)
        why = self.wrap_label(right, "", "#4D3800", bg="#FFF1C2", padx=8, pady=4)
        note = self.wrap_label(right, help_, bg="white"); note.pack(fill="x")
        self.rows[key] = (widget, name, note, why, badge, suffix, [row, left, mid, right, name, note, suffix])

    def add_fold(self, parent, items):
        box = ttk.Frame(parent); inner = ttk.Frame(box)
        title = f"평소에는 결과에 영향 없는 설정 {len(items)}개"
        def flip():
            if inner.winfo_manager():
                inner.pack_forget(); button.configure(text="▶ " + title)
            else:
                inner.pack(fill="x"); button.configure(text="▼ " + title)
        box.pack(fill="x", pady=(16, 8))
        button = ttk.Button(box, text="▶ " + title, command=lambda: self.settle(flip)); button.pack(anchor="w", pady=(0, 6))
        self.wrap_label(inner, FOLD_NOTE, INK).pack(fill="x")
        self.add_table(inner, "", items)

    def why_off(self, key):                 # 지금 바꿔도 달라지지 않는 설정이면 (원인, 해결), 아니면 None
        on = {k: v.get() for k, v in self.flags.items()}
        def number(k):
            try:
                return float(self.vals[k].get())
            except ValueError:
                return None
        lick, quiet = "'미미나메(귀 핥기)만 남기기'", "'조용한 틈에서 자르고 잇기'"
        lick_at, quiet_at = f"'남길 소리' 탭의 {lick}", f"'자르기·잇기' 탭의 {quiet}"
        apart = (number("ear_rest_s") or 0) > 0 and number("rest_s") == 0      # 귀마다 따로 쉬는 배치
        job = self.job(self.view) if self.view else None
        orig = (on["lick_alternate"] or on["keep_flow"]) and not (job and job["kind"] == "duo")      # 원본 좌우 번갈아(음원 하나)
        if key in ("flow_gap_s", "flow_pause_s") and not on["keep_flow"]:
            return ("'원본 템포로 이어 붙이기'가 해제돼 있습니다.", "그 항목을 적용하세요.")
        if key == "min_scene_s" and on["keep_flow"] and not (on["brain_on"] or on["fill_short"] or (job and job["kind"] == "duo")):
            return None
        if on["keep_flow"] and key in ("keep_order", "trim", "pair_window", "pair_stay", "pair_unit_s", "seam_guard_s",
                "ear_rest_s", "rest_jitter_s", "rest_s", "scene_s", "scene_fade_s", "min_scene_s", "min_scene_jitter_s",
                "keep_quiet", "keep_quiet_max_s", "keep_long_s", "quiet_in_max_s", "quiet_edge_max_s"):
            return ("원본 템포는 녹음 순서와 간격을 그대로 씁니다.", "'원본 템포로 이어 붙이기'를 해제하면 쓰입니다.")
        if on["keep_flow"] and on["blow_on"] and key.startswith("blow_") and key not in ("blow_on", "blow_min_s", "blow_merge_s", "blow_side_db"):
            return ("원본 템포는 바람을 원래 자리에 그대로 둡니다.", "'원본 템포로 이어 붙이기'를 해제하면 쓰입니다.")
        if orig and key == "seam_guard_s":
            return ("원본 소리 모드는 겹치지 않아 좌우가 동시에 끊기는 일이 없습니다.", "'겹치지 않고 원본 좌우 소리 그대로'를 해제하면 쓰입니다.")
        if key.startswith("brain_") and key != "brain_on" and not on["brain_on"]:
            return ("'뇌 핥기'가 해제돼 있습니다.", "그 항목을 적용하세요.")
        if key == "brain_hold_s" and (number("brain_count") or 0) > 0:
            return ("'움직이는 횟수'를 정하면 결과를 똑같이 나눈 곳에서 움직입니다.", "횟수를 0으로 바꾸면 쓰입니다.")
        if key == "trim" and orig and on["brain_on"]:
            return ("원본 소리 모드에서 뇌 핥기를 켜면 좌우를 옮기지 않습니다.", "'뇌 핥기(좌우로 움직이기) 적용'을 해제하면 쓰입니다.")
        if key == "trim" and on["fill_short"]:
            return ("'부족한 분량 재활용'가 적용돼 있어 옮기지 않습니다.", "그 항목을 해제하면 쓰입니다.")
        if key == "lick_alternate" and job and job["kind"] == "duo":
            return ("좌우 CV 항목이라 쓰지 않습니다.", "음원이 하나인 항목에서 쓰입니다.")
        if key in ("swap_count", "swap_fade_s") and job and job["kind"] != "duo":
            return ("음원이 하나인 항목이라 쓰지 않습니다.", "좌우 CV를 따로 고른 항목에서 쓰입니다.")
        if key == "swap_fade_s" and not (number("swap_count") or 0) > 0:
            return ("'좌우 바꾸는 횟수'가 0이라 바꾸지 않습니다.", "횟수를 1 이상으로 바꾸면 쓰입니다.")
        if key == "fill_xfade_s" and not on["fill_short"]:
            return ("'부족한 분량 재활용'가 해제돼 있습니다.", "그 항목을 적용하세요.")
        if orig and on["keep_order"] and not on["fill_short"] and key in ("min_scene_s", "min_scene_jitter_s", "ear_rest_s", "rest_jitter_s",
                "blow_first_s", "blow_left_first", "blow_per_spot", "blow_pre_s", "blow_resume_s", "blow_lick_fade_s", "blow_after_s",
                "blow_gap_min_s", "blow_gap_max_s"):
            return ("원래 순서 그대로라 장면과 미미후를 원본 자리에 둡니다.", "'원래 순서 그대로 겹치기'를 해제하면 쓰입니다.")
        if orig:          # 원본 번갈아: 겹치기 전용 조건은 따지지 않음
            if key in ("ear_rest_s",) and (number("rest_s") or 0) > 0:
                return ("'양쪽이 같이 쉬는 시간'이 켜져 있어 이 값은 쓰지 않습니다.", "그 값을 0으로 바꾸세요.")
            if key in ("pair_window", "pair_stay", "pair_unit_s") and on["keep_order"]:
                return ("'원래 순서 그대로 겹치기'가 적용돼 있어 순서를 고르지 않습니다.", "그 항목을 해제하세요.")
            if key in ("min_scene_s", "min_scene_jitter_s", "scene_fade_s", "rest_jitter_s", "blow_first_s", "blow_left_first",
                       "blow_per_spot", "blow_pre_s", "blow_resume_s", "blow_lick_fade_s", "pair_window", "pair_stay", "pair_unit_s", "trim"):
                if key.startswith("blow_") and not on["blow_on"]:
                    return ("'미미후(귀에 바람 불기) 넣기'가 해제돼 있어 바람을 넣지 않습니다.", "그 항목을 적용하세요.")
                if key == "blow_first_s" and number("blow_after_s"):
                    return ("'바람 앞에 필요한 긴 핥기'가 0보다 크면 쓰지 않습니다.", "그 값을 0으로 바꾸면 쓰입니다.")
                return None
        if key == "pair_unit_s" and on["fill_short"]:
            return ("'부족한 분량 재활용'가 적용돼 있어 파형끼리 맞추지 않습니다.", "그 항목을 해제하면 쓰입니다.")
        if key in ("pair_window", "pair_stay") and apart:
            return ("귀마다 따로 쉴 때는 좌우 소리를 서로 맞춰 고르지 않습니다.", "'귀마다 장면 뒤에 쉬는 시간'을 0으로 바꾸세요.")
        if key in ("pair_window", "pair_stay") and (number("pair_unit_s") or 0) > 0 and not on["keep_order"]:
            return ("'비슷한 파형끼리 맞추기'가 켜져 있으면 남은 조각 전체에서 고릅니다.", "그 값을 0으로 바꾸면 쓰입니다.")
        if key == "pair_unit_s" and (apart or (number("rest_s") or 0) > 0 or on["keep_order"]):
            return ("쉬는 시간이 있거나 '원래 순서 그대로 겹치기'가 적용돼 있으면 쓰지 않습니다.", "쉬는 시간을 0으로 하고 그 항목을 해제하세요.")
        if key == "scene_fade_s" and number("ear_rest_s") == 0 and number("rest_s") == 0:
            return ("쉬는 시간이 모두 0이라 장면이 작아지고 커지지 않습니다.", "쉬는 시간을 0보다 크게 바꾸면 쓰입니다.")
        if key == "keep_long_s" and apart and on["keep_quiet"]:
            return ("'조용한 부분 그대로 틀기'가 적용돼 있어 긴 핥기도 다른 핥기와 똑같이 둡니다.", "그 항목을 해제하면 쓰입니다.")
        if key in ("blow_first_s", "blow_per_spot", "blow_pre_s", "blow_resume_s", "blow_lick_fade_s") and (number("rest_s") or 0) > 0:
            return ("'양쪽이 같이 쉬는 시간'이 켜져 있으면 이 값은 쓰지 않습니다.", "그 값을 0으로 바꾸세요.")
        if key == "drop_center" and on["lick_only"]:
            return (f"{lick_at}가 적용돼 있어, 이런 소리는 이 칸과 상관없이 이미 지워집니다.",
                    f"직접 정하려면 {lick}를 해제하세요.")
        if key == "drop_center_min_s" and not (on["lick_only"] or on["drop_center"]):
            return ("'양쪽 귀에 똑같이 나는 소리 지우기'가 해제돼 있어 지우지 않습니다.", "그 항목을 적용하세요.")
        if key == "wave_on" and not on["lick_only"]:
            return (f"{lick}가 해제돼 있어 핥기를 판정하지 않습니다.", f"{lick}를 적용하세요.")
        if key in ("quiet_edge_max_s", "quiet_in_max_s") and not (on["lick_only"] and on["quiet_edges"]):
            off = " · ".join(t for t, k in ((lick_at, "lick_only"), (quiet, "quiet_edges")) if not on[k])
            return (f"해제돼 있는 항목이 있습니다: {off}", "위 항목을 적용하세요.")
        if key == "quiet_edge_db" and not on["quiet_edges"]:
            return (f"{quiet_at}가 해제돼 있습니다.", "그 항목을 적용하세요.")
        if key in ("ear_rest_s", "scene_fade_s") and (number("rest_s") or 0) > 0:
            return ("'양쪽이 같이 쉬는 시간'이 켜져 있어 이 값은 쓰지 않습니다.", "그 값을 0으로 바꾸세요.")
        if key in ("min_scene_s", "min_scene_jitter_s") and number("rest_s") == 0 and number("ear_rest_s") == 0:
            return ("쉬는 시간이 모두 0이라 장면은 원래 바로 이어집니다.", "쉬는 시간을 0보다 크게 바꾸면 쓰입니다.")
        if key == "rest_jitter_s" and number("rest_s") == 0 and number("ear_rest_s") == 0:
            return ("쉬는 시간이 모두 0입니다.", "쉬는 시간을 0보다 크게 바꾸면 쓰입니다.")
        if key == "music_edge_min" and not on["music_on"]:
            return ("'노래·배경음악이 들리는 곳 지우기'가 해제돼 있습니다.", "그 항목을 적용하세요.")
        if key == "keep_quiet_max_s" and not on["keep_quiet"]:
            return ("'조용한 부분 그대로 틀기'가 해제돼 있습니다.", "그 항목을 적용하세요.")
        if key == "scene_s" and number("rest_s") == 0:
            return ("'양쪽이 같이 쉬는 시간'이 0입니다.", "그 값을 0보다 크게 바꾸면 쓰입니다.")
        if key == "hysteresis_db" and on["lick_only"]:
            return (f"{lick_at}가 적용돼 있어, 좌우를 핥는 소리가 나는 귀로 정합니다.",
                    f"{lick}를 해제하면 쓰입니다.")
        if key in ("pair_window", "pair_stay", "seam_guard_s") and on["keep_order"] and not (key == "seam_guard_s" and (number("ear_rest_s") or 0) > 0):
            return ("'원래 순서 그대로 겹치기'가 적용돼 있어 순서를 고르지 않습니다.", "그 항목을 해제하세요.")
        if key == "seam_guard_s" and number("pair_stay") == 0 and number("ear_rest_s") == 0:
            return ("'원래 순서를 지키려는 정도'가 0이라 이 기능도 함께 꺼집니다.", "그 값을 1 이상으로 바꾸세요.")
        if key.startswith("blow_") and key not in ("blow_on", "blow_min_s", "blow_merge_s", "blow_side_db"):
            after = number("blow_after_s")
            if not on["blow_on"]:
                return ("'미미후(귀에 바람 불기) 넣기'가 해제돼 있어 바람을 넣지 않습니다.", "그 항목을 적용하세요.")
            if key in ("blow_first_s", "blow_left_first") and after:
                return (f"'바람 앞에 필요한 긴 핥기'가 {after:g}초라서, 바람 자리를 긴 핥기 기준으로 정합니다.",
                        "그 값을 0으로 바꾸면 쓰입니다.")
            if key == "blow_per_spot" and after == 0:
                return ("'바람 앞에 필요한 긴 핥기'가 0이라, 긴 핥기 뒤의 '자리'를 따로 정하지 않습니다.",
                        "그 값을 1 이상으로 바꾸세요.")
        return None

    def states_later(self):
        if not self.states_wait:
            self.states_wait = True
            self.after_idle(self.update_states)

    def update_states(self):
        changed = sum(k not in self.shown_reason or self.shown_reason[k] != self.why_off(k) for k in getattr(self, "rows", {}))
        if changed > 2:
            return self.settle(self.draw_states)
        self.draw_states()

    def draw_states(self):
        self.states_wait = False
        for key, (widget, name, note, why, badge, suffix, cells) in getattr(self, "rows", {}).items():
            reason = self.why_off(key)
            if key in self.shown_reason and self.shown_reason[key] == reason:     # 달라진 줄만 다시 그림
                continue
            self.shown_reason[key] = reason
            bg = OFF_BG if reason else "white"
            for w in cells:
                if w is not None:
                    w.configure(bg=bg)
            widget.state(["disabled" if reason else "!disabled"])
            name.configure(fg=DIM if reason else INK)
            note.configure(fg=DIM if reason else SUB)
            if suffix is None:                       # 켜고 끄는 설정
                widget.configure(style="Off.TCheckbutton" if reason else "Row.TCheckbutton")
            if reason:
                why.configure(text=f"원인: {reason[0]}\n해결: {reason[1]}"); why.pack(fill="x", before=note, pady=(0, 4))
                badge.pack(anchor="w", pady=(4, 0))
            else:
                why.pack_forget(); badge.pack_forget()

    def open_group(self, group):       # 그 묶음에서 마지막으로 본 탭(처음이면 첫 탭)
        f = self.last_tab.get(group) or next(str(f) for _, f in self.tabs if self.tab_group[str(f)] == group)
        self.open_tab(self.nametowidget(f))

    def _mark_tab(self):
        sel = self.nb.select(); group = self.tab_group.get(sel)
        if group:
            self.last_tab[group] = sel
            if group != self.shown_group and self.strip.winfo_width() > 1:
                return self._flow_tabs(self.strip.winfo_width())      # 다른 묶음: 다시 놓고 표시
        for g, b in self.groups.items():
            on = g == group
            b.configure(bg=BLUE if on else "#E6EAF0", fg="white" if on else INK,
                        highlightbackground=BLUE if on else "#B8C0CC", highlightcolor=BLUE if on else "#B8C0CC")
        for t, f in self.tabs:
            on = self.nb.select() == str(f)
            line = BLUE if on else "#B8C0CC"
            t.configure(bg="white" if on else "#E6EAF0", fg=BLUE if on else INK,
                        highlightbackground=line, highlightcolor=line)

    def _flow_tabs(self, width):
        group = self.shown_group = self.tab_group.get(self.nb.select(), "분석")
        x = y = h = 0
        for b in self.groups.values():
            b.place(x=x, y=0); x += b.winfo_reqwidth()
        x = start = x + dp(12)          # 줄이 넘치면 묶음 단추 오른쪽에 맞춰 이어짐
        for t, f in self.tabs:
            if self.tab_group[str(f)] != group:
                t.place_forget(); continue
            w, h = t.winfo_reqwidth(), t.winfo_reqheight()
            if x > start and x + w > width:
                x, y = start, y + h + 3
            t.place(x=x, y=y); x += w + 3
        self.strip.configure(height=y + h)
        self._mark_tab()

    # ---- 끌어다 놓기
    def drop_on(self, widget, var):
        widget.drop_target_register(DND_FILES)
        widget.dnd_bind("<<Drop>>", lambda e: self.dropped(var, self.tk.splitlist(e.data)))

    def dropped(self, var, paths):
        if not paths:
            return
        p = paths[0]
        if var is None:                   # 창이나 대기열에 놓은 것
            if len(paths) == 1 and p.lower().endswith(".json"):
                self.params.set(p)
                return self.load()
            return self.add_paths(paths)
        if len(paths) > 1:
            return messagebox.showwarning("알림", "이 칸에는 하나만 놓아 주세요. 여러 파일은 대기열에 놓으면 됩니다.")
        if var is self.out and not os.path.isdir(p):
            return messagebox.showwarning("알림", "저장할 곳은 폴더를 놓아 주세요.")
        if var is not self.out and not os.path.isfile(p):
            return messagebox.showwarning("알림", "CV 칸에는 파일 하나를 놓아 주세요.")
        self.choose(var, p)

    # ---- 파일 고르기
    def start_dir(self, path=""):
        if not path and self.jobs:
            path = self.jobs[-1]["paths"][0]
        return os.path.dirname(path) if path else self.base

    def pick(self, var, kind):
        start = self.start_dir(var.get())
        p = (filedialog.askdirectory(initialdir=start) if kind == "d"
             else filedialog.askopenfilename(initialdir=start, filetypes=MEDIA))
        if p:
            self.choose(var, p)

    def choose(self, var, p):
        var.set(p)
        if var is self.out:
            self.refresh()

    def pick_files(self):
        files = filedialog.askopenfilenames(initialdir=self.start_dir(), filetypes=MEDIA,
                                            title="대기열에 넣을 파일 고르기 (여러 개 가능)")
        if files:
            self.add_paths(self.tk.splitlist(files))

    def pick_parts(self):
        p = filedialog.askdirectory(initialdir=self.start_dir(), title="나뉘어진 파일이 들어 있는 폴더")
        if p:
            self.add_job("parts", [p])

    # ---- 대기열
    def add_paths(self, paths):
        skipped = []
        for p in sorted(paths, key=natural):
            if os.path.isdir(p):
                self.add_job("parts", [p])
            elif os.path.splitext(p)[1].lower() in EXT:
                self.add_job("source", [p])
            else:
                skipped.append(os.path.basename(p))
        if skipped:
            messagebox.showwarning("알림", "음성·영상 파일이 아니라서 뺐습니다:\n" + "\n".join(skipped[:10]))

    def add_duo(self):
        left, right = self.left.get().strip(), self.right.get().strip()
        if not (os.path.isfile(left) and os.path.isfile(right)):
            messagebox.showwarning("알림", "왼쪽 CV와 오른쪽 CV 파일을 둘 다 골라 주세요.")
            return False
        if self.base_preset == SOLO_PRESET and not messagebox.askyesno("알림", "'단일 음성 잡음 제거' 프리셋은 좌우 CV 항목에 쓸 수 없습니다. 이 조합을 '자연스럽게' 프리셋으로 넣을까요?"):
            return False
        self.add_job("duo", [left, right])
        self.left.set(""); self.right.set("")      # 다음 조합을 고를 수 있게 비움
        return True

    def add_job(self, kind, paths, state="대기"):
        paths = [os.path.abspath(p) for p in paths]
        same = [kind, [os.path.normcase(p) for p in paths]]
        make = lambda v: hashlib.md5(json.dumps(v).encode()).hexdigest()[:10]
        first = jid = make(same)
        copy = 1
        while self.job(jid):               # 같은 음원을 또 넣으면 항목을 하나 더(프리셋을 따로 정함)
            copy += 1
            jid = make(same + [copy])
        key = self.keys.get(jid)
        if not key and copy > 1:
            key = self.keys[jid] = f"{self.keys[first]} ({copy})"
        if not key:                        # 구간은 파일 이름으로 보관, 이름이 같은 다른 파일은 폴더 이름까지
            key = " + ".join(os.path.basename(p) for p in paths)
            if key in self.keys.values():
                key = " + ".join(os.path.join(os.path.basename(os.path.dirname(p)), os.path.basename(p)) for p in paths)
            if key in self.keys.values():
                key = f"{key} ({jid})"
            self.keys[jid] = key
        values, base = self.screen_values(), self.base_preset          # 새 음원은 지금 화면 설정으로 시작
        if kind == "duo" and base == SOLO_PRESET:
            base = self.drop_solo(values)
        self.jobs.append(dict(id=jid, kind=kind, paths=paths, key=key, copy=copy, state=state, set=values, base=base,
                              preset=self.label_for(base, values)))
        if self.running:
            self.pending.append(jid)
        self.queue_sync()
        if self.view is None:
            self.select_job(jid)

    def drop_solo(self, values):           # 좌우 CV 항목: 음원 하나 전용 프리셋 대신 기본 프리셋 값으로
        values.update({k: v for k, v in self.presets[DEFAULT_PRESET].items() if k in values})
        return DEFAULT_PRESET

    def job(self, jid):
        return next((j for j in self.jobs if j["id"] == jid), None)

    def job_name(self, job):
        return f"[폴더] {job['key']}" if job["kind"] == "parts" else job["key"]   # 이름이 같으면 폴더까지 보임

    def queue_sync(self):                  # 화면 목록을 대기열에 맞춤(선택은 그대로)
        ids = [j["id"] for j in self.jobs]
        for iid in self.qtree.get_children():
            if iid not in ids:
                self.qtree.delete(iid)
        for j in self.jobs:
            if not self.qtree.exists(j["id"]):
                self.qtree.insert("", "end", iid=j["id"])
        self.queue_layout()
        self.save_queue()
        self.update_states()

    def queue_layout(self):                # 행 내용과 경계선 위치를 지금 칸 너비에 맞춤
        font = tkfont.nametofont("TkDefaultFont")
        preset_width = self.qtree.column("preset", "width")
        if self.qtree.winfo_width() > 1:       # 항목 칸은 '프리셋'·'상태' 칸을 뺀 나머지
            self.qtree.column("name", width=max(60, self.qtree.winfo_width() - self.qtree.column("state", "width")
                                                - preset_width - 4))
        width = self.qtree.column("name", "width")
        pad = dp(18)                            # 칸 안쪽 여백(화면 배율에 맞춤)
        for i, j in enumerate(self.jobs):
            if not self.qtree.exists(j["id"]):
                continue
            names = [os.path.basename(p) for p in j["paths"]]
            if j["kind"] == "duo":
                text = centered([f"{side}  " + fit(n, width - pad - font.measure(f"{side}  "), font)
                                 for side, n in zip(("L", "R"), names)], font)
            else:
                text = centered(wrap2(self.job_name(j), width - pad, font), font)
            tags = ("odd",) if i % 2 else ()
            if j["id"] in self.cut:
                tags += ("cut",)
            preset = centered(wrap2(j.get("preset", CUSTOM), preset_width - pad, font), font)
            state = j["state"]
            if state in ("완료", "다시") and j.get("length"):       # 마지막으로 만든 결과의 길이
                state = centered([i18n.tr(state), j["length"]], font)
            self.qtree.item(j["id"], values=(text, preset, state), tags=tags)
        self.divider.place(x=width, y=0, relheight=1)
        self.divider2.place(x=width + preset_width, y=0, relheight=1)

    def row_index(self, y):                # 마우스 높이의 항목 번호. 마지막 항목 아래는 len(jobs)
        row = self.qtree.identify_row(y)
        if row:
            return self.qtree.index(row)
        top = self.qtree.get_children()
        if top and y < 40:
            return max(0, int(self.qtree.yview()[0] * len(top)))
        return len(top)

    def range_ids(self, a, b):             # a 번째부터 b 번째까지(방향 상관없음)
        lo, hi = sorted((a, b))
        return [j["id"] for j in self.jobs[lo:hi + 1]]

    def anchor_index(self):
        for jid in (self.anchor, self.qtree.focus()):
            if jid and self.qtree.exists(jid):
                return self.qtree.index(jid)
        return 0

    def drag_start(self, e):
        self.drag = None
        if self.qtree.identify_region(e.x, e.y) in ("heading", "separator"):
            return
        self.qtree.event_generate("<Leave>")          # 떠 있는 이름 설명은 닫음
        self.qtree.focus_set()
        row, ctrl, shift = self.qtree.identify_row(e.y), e.state & 0x4, e.state & 0x1
        sel = list(self.qtree.selection())
        d = dict(id=row, x=e.x, y=e.y, start=self.row_index(e.y), moved=False, band=not row or bool(ctrl or shift),
                 base=sel if ctrl else [], collapse=False, at=None)
        if not row:                                   # 빈 곳: 선택 풀기(끌면 범위 선택)
            if not ctrl:
                self.qtree.selection_set([])
        elif shift:
            ids = self.range_ids(self.anchor_index(), d["start"])
            self.qtree.selection_set(sel + ids if ctrl else ids)
            self.qtree.focus(row)
        elif ctrl:
            self.qtree.selection_toggle(row)
            self.qtree.focus(row); self.anchor = row
        else:
            self.qtree.focus(row); self.anchor = row
            if row in sel:                            # 여러 개를 끌 수 있게, 떼기 전에는 선택을 유지
                d["collapse"] = True
                if row != self.view:
                    self.show_job(row)
            else:
                self.qtree.selection_set(row)
        self.drag = d
        return "break"

    def drag_move(self, e):
        d = self.drag
        if not d or (not d["moved"] and abs(e.y - d["y"]) < 6 and abs(e.x - d["x"]) < 6):   # 살짝 흔들린 클릭은 무시
            return "break"
        d["moved"] = True
        if e.y < 40:
            self.qtree.yview_scroll(-1, "units")
        elif e.y > self.qtree.winfo_height() - 15:
            self.qtree.yview_scroll(1, "units")
        here = self.row_index(e.y)
        if d["band"]:                                 # 범위 선택
            self.show_band(d["x"], d["y"], e.x, e.y)
            if min(d["start"], here) < len(self.jobs):
                self.qtree.selection_set(d["base"] + self.range_ids(d["start"], here))
            else:
                self.qtree.selection_set(d["base"])
            return "break"
        row = self.qtree.identify_row(e.y)
        if row:
            x, y, w, h = self.qtree.bbox(row)
            below = e.y > y + h // 2
            d["at"], line = here + below, y + h * below
        else:
            last = self.qtree.get_children()[-1]
            box = self.qtree.bbox(last)
            d["at"], line = here, (box[1] + box[3] if box else e.y)
        self.qtree.configure(cursor="sb_v_double_arrow")
        self.drop_line.place(x=0, y=line - 1, relwidth=1); self.drop_line.lift()
        self.show_ghost(e.x, e.y)
        return "break"

    def show_ghost(self, x, y):            # 끄는 항목(여러 개면 개수)을 마우스 옆에 보임
        ids = self.qtree.selection()
        job = self.job(ids[0]) if ids else None
        if not job:
            return
        font = tkfont.nametofont("TkDefaultFont")
        text = fit(os.path.basename(job["paths"][0]), dp(180), font)
        if len(ids) > 1:
            text = f"{text}  외 {len(ids) - 1}개"
        self.ghost.configure(text=text)
        width, height = self.ghost.winfo_reqwidth(), self.ghost.winfo_reqheight()
        left = max(0, min(x + dp(14), self.qtree.winfo_width() - width))
        top = y + dp(14)
        if top + height > self.qtree.winfo_height():
            top = y - height - dp(8)
        self.ghost.place(x=left, y=max(0, top)); self.ghost.lift()

    def show_band(self, x0, y0, x1, y1):   # 끌어서 범위를 고를 때의 사각형
        w, h, t = self.qtree.winfo_width(), self.qtree.winfo_height(), max(1, dp(1))
        left, right = sorted((max(0, min(x0, w - t)), max(0, min(x1, w - t))))
        top, bottom = sorted((max(0, min(y0, h - t)), max(0, min(y1, h - t))))
        for line, (x, y, width, height) in zip(self.band_lines, (
                (left, top, right - left + t, t), (left, bottom, right - left + t, t),
                (left, top, t, bottom - top + t), (right, top, t, bottom - top + t))):
            line.place(x=x, y=y, width=width, height=height); line.lift()

    def hide_drag(self):
        for w in (self.drop_line, self.ghost, *self.band_lines):
            w.place_forget()
        self.qtree.configure(cursor="")

    def double_click(self, e):             # 완료 항목을 두 번 누르면 '다시 하기'
        job = self.job(self.qtree.identify_row(e.y))
        plain = not e.state & 0x5 and self.qtree.identify_region(e.x, e.y) == "cell"
        if not (plain and job and job["state"] == "완료"):
            return self.drag_start(e)      # 그 밖에는 보통 누르기와 같게(Ctrl 연타, 바로 끌기)
        self.drag = None
        self.anchor = job["id"]
        self.qtree.focus(job["id"]); self.qtree.selection_set(job["id"])
        self.redo_jobs()
        return "break"

    def drag_end(self, e):
        d, self.drag = self.drag, None
        self.hide_drag()
        if not d:
            return
        if d["moved"] and not d["band"] and d["at"] is not None:
            if 0 <= e.x <= self.qtree.winfo_width() and 0 <= e.y <= self.qtree.winfo_height():   # 밖에서 놓으면 취소
                self.move_jobs(self.qtree.selection(), d["at"])
        elif d["collapse"] and not d["moved"]:
            self.qtree.selection_set(d["id"])
        return "break"

    def drag_cancel(self):
        self.drag = None
        self.hide_drag()

    def apply_order(self, jobs, undo=True):
        old = [j["id"] for j in self.jobs]
        if [j["id"] for j in jobs] == old:
            return
        if undo:
            self.undo_order = (self.undo_order + [old])[-30:]
        self.jobs = jobs
        for i, j in enumerate(jobs):
            self.qtree.move(j["id"], "", i)
        self.queue_layout()
        self.save_queue()
        if self.qtree.focus():
            self.qtree.see(self.qtree.focus())

    def move_jobs(self, ids, at):          # 고른 항목들을 at 번째 자리 앞으로(고른 것끼리의 순서는 유지)
        ids = set(ids)
        block = [j for j in self.jobs if j["id"] in ids]
        rest = [j for j in self.jobs if j["id"] not in ids]
        at = sum(j["id"] not in ids for j in self.jobs[:at])
        self.apply_order(rest[:at] + block + rest[at:])

    def step_jobs(self, how):              # 위로·아래로·맨 위·맨 아래
        ids = set(self.qtree.selection())
        if not ids:
            return "break"
        if how in ("top", "bottom"):
            self.move_jobs(ids, 0 if how == "top" else len(self.jobs))
            return "break"
        jobs = list(self.jobs)
        step = -1 if how == "up" else 1
        for i in (range(len(jobs)) if step < 0 else range(len(jobs) - 1, -1, -1)):
            k = i + step
            if jobs[i]["id"] in ids and 0 <= k < len(jobs) and jobs[k]["id"] not in ids:
                jobs[i], jobs[k] = jobs[k], jobs[i]
        self.apply_order(jobs)
        return "break"

    def undo_move(self):
        if self.undo_order:
            old = self.undo_order.pop()
            self.apply_order(sorted(self.jobs, key=lambda j: old.index(j["id"]) if j["id"] in old else len(old)), undo=False)
        return "break"

    def sort_jobs(self, column):           # 머리글 누르기: 오름차순 ↔ 내림차순 (Ctrl+Z 로 되돌림)
        key = dict(name=self.job_name, preset=lambda j: j.get("preset", CUSTOM), state=lambda j: j["state"])[column]
        reverse = self.sorted_by == (column, False)
        self.sorted_by = (column, reverse)
        self.apply_order(sorted(self.jobs, key=lambda j: natural(key(j)), reverse=reverse))

    def cut_jobs(self):
        self.cut = list(self.qtree.selection())
        self.queue_layout()
        return "break"

    def paste_jobs(self):                  # 커서 항목 자리에 끼워 넣음
        ids, row = [i for i in self.cut if self.qtree.exists(i)], self.qtree.focus()
        self.cut = []
        if ids and row and row not in ids:
            at = self.qtree.index(row)
            if at > min(self.qtree.index(i) for i in ids):    # 아래로 옮길 때는 그 항목 뒤
                at += 1
            self.qtree.selection_set(ids)
            self.move_jobs(ids, at)
        self.queue_layout()
        return "break"

    def key_move(self, e, to):             # 방향키·Home·End·PageUp/Down: Shift=범위, Ctrl=커서만
        if not self.jobs:
            return "break"
        now = self.qtree.index(self.qtree.focus()) if self.qtree.exists(self.qtree.focus()) else 0
        page = max(1, int(self.qtree.cget("height")) - 1)
        i = dict(Up=now - 1, Down=now + 1, Home=0, End=len(self.jobs) - 1, Prior=now - page, Next=now + page)[to]
        i = min(max(i, 0), len(self.jobs) - 1)
        jid = self.jobs[i]["id"]
        anchor = self.anchor_index()
        self.qtree.focus(jid); self.qtree.see(jid)
        if e.state & 0x1:
            ids = self.range_ids(anchor, i)
            self.qtree.selection_set(list(self.qtree.selection()) + ids if e.state & 0x4 else ids)
        elif not e.state & 0x4:
            self.anchor = jid
            self.qtree.selection_set(jid)
        return "break"

    def select_all(self):
        self.qtree.selection_set(self.qtree.get_children())
        return "break"

    def toggle_focused(self):
        if self.qtree.focus():
            self.qtree.selection_toggle(self.qtree.focus()); self.anchor = self.qtree.focus()
        return "break"

    def escape_queue(self):
        if self.drag:
            self.drag_cancel()
        elif self.cut:
            self.cut = []; self.queue_layout()
        else:
            self.qtree.selection_set([])
        return "break"

    def bind_queue_keys(self):
        q = self.qtree
        for key in ("Up", "Down", "Home", "End", "Prior", "Next"):
            q.bind(f"<{key}>", lambda e, k=key: self.key_move(e, k))
        for keys, job in ((("<Control-a>", "<Control-A>"), self.select_all),
                          (("<Control-x>", "<Control-X>"), self.cut_jobs),
                          (("<Control-v>", "<Control-V>"), self.paste_jobs),
                          (("<Control-z>", "<Control-Z>"), self.undo_move),
                          (("<Control-space>",), self.toggle_focused),
                          (("<Escape>",), self.escape_queue),
                          (("<Alt-Up>",), lambda: self.step_jobs("up")),
                          (("<Alt-Down>",), lambda: self.step_jobs("down")),
                          (("<Alt-Home>",), lambda: self.step_jobs("top")),
                          (("<Alt-End>",), lambda: self.step_jobs("bottom"))):
            for key in keys:
                q.bind(key, lambda e, job=job: job())
        q.bind("<Delete>", lambda e: self.remove_jobs())
        for event in (("<Button-2>", "<Control-Button-1>") if sys.platform == "darwin" else ("<Button-3>",)):
            q.bind(event, self.queue_menu)
        for event in ("<App>", "<Shift-F10>"):
            try:
                q.bind(event, self.queue_menu_key)
            except tk.TclError:          # 메뉴 키가 없는 환경
                pass

    def build_queue_menu(self):
        menu = tk.Menu(self, tearoff=False)
        any_sel = "normal" if self.qtree.selection() else "disabled"
        presets = tk.Menu(menu, tearoff=False)
        for name in self.presets:
            presets.add_command(label=name, command=lambda n=name: self.assign_preset(n))
        menu.add_cascade(label="프리셋 지정", menu=presets, state=any_sel)
        menu.add_separator()
        for label, how, key in (("맨 위로", "top", "Alt+Home"), ("위로", "up", "Alt+↑"),
                                ("아래로", "down", "Alt+↓"), ("맨 아래로", "bottom", "Alt+End")):
            menu.add_command(label=label, accelerator=key, state=any_sel, command=lambda h=how: self.step_jobs(h))
        menu.add_command(label="잘라내기", accelerator="Ctrl+X", state=any_sel, command=self.cut_jobs)
        menu.add_command(label="붙여넣기", accelerator="Ctrl+V", state="normal" if self.cut else "disabled",
                         command=self.paste_jobs)
        menu.add_command(label="순서 되돌리기", accelerator="Ctrl+Z", state="normal" if self.undo_order else "disabled",
                         command=self.undo_move)
        menu.add_separator()
        menu.add_command(label="모두 선택", accelerator="Ctrl+A", command=self.select_all)
        menu.add_command(label="다시 하기", state=any_sel, command=self.redo_jobs)
        menu.add_command(label="빼기", accelerator="Delete", state=any_sel, command=self.remove_jobs)
        return menu

    def queue_menu(self, e):
        self.qtree.focus_set()
        row = self.qtree.identify_row(e.y)
        if row:
            self.qtree.focus(row)
            if row not in self.qtree.selection():
                self.anchor = row
                self.qtree.selection_set(row)
        else:
            self.qtree.selection_set([])
        self.popup(self.build_queue_menu(), e.x_root, e.y_root)
        return "break"

    def queue_menu_key(self, _):
        box = self.qtree.bbox(self.qtree.focus()) if self.qtree.focus() else None
        y = box[1] + box[3] if box else dp(30)
        self.popup(self.build_queue_menu(), self.qtree.winfo_rootx() + dp(20), self.qtree.winfo_rooty() + y)
        return "break"

    def popup(self, menu, x, y):
        try:
            menu.tk_popup(x, y)
        finally:
            menu.grab_release()

    # ---- 음원마다 설정
    def screen_values(self):
        data = {k: self.vals[k].get().strip() for k in JOB_VALUES}
        data.update({k: bool(self.flags[k].get()) for k in JOB_FLAGS})
        return data

    def set_screen(self, values):          # 화면만 바꿈(대기열에 다시 저장하지 않음). 값이 다른 칸만 건드림
        was, self.filling = self.filling, True
        try:
            for key, value in values.items():
                var = self.flags[key] if key in JOB_FLAGS else self.vals[key] if key in JOB_VALUES else None
                if var is not None and var.get() != value:
                    var.set(value)
        finally:
            self.filling = was

    def label_for(self, base, values):     # 바탕 프리셋의 값 그대로면 그 이름, 하나라도 다르면 '커스텀'
        preset = self.presets.get(base)
        if preset and all(same_value(values[k], v) for k, v in preset.items() if k in values):
            return base
        return CUSTOM

    def targets(self):                     # 설정을 고치면 적용될 항목: 고른 것 모두, 없으면 보고 있는 것
        ids = self.qtree.selection() or ([self.view] if self.view else [])
        return [j for j in (self.job(i) for i in ids) if j and j["id"] != self.running]

    def locked(self):                      # 고른 것이 만드는 중인 항목뿐이면 설정을 바꾸지 않음
        ids = self.qtree.selection() or ([self.view] if self.view else [])
        return bool(self.running) and self.running in ids and not self.targets()

    def keep_running(self):                # 화면을 그 항목의 값으로 되돌림
        job = self.job(self.running)
        if not job or not self.locked():
            return
        was, self.filling = self.filling, True
        try:
            self.base_preset = job.get("base")
            self.set_screen(job["set"])
            self.preset_name.set(job.get("preset", CUSTOM))
        finally:
            self.filling = was
        self.show_preset_pick()

    def update_job(self, job, values, base=None):
        changed = any(not same_value(job["set"].get(k), v) for k, v in values.items())
        job["set"].update(values)
        if base is not None:
            job["base"] = base
        job["preset"] = self.label_for(job.get("base"), job["set"])
        if not changed:
            return
        if job["id"] == self.running:      # 만드는 중에 고치면 끝난 뒤 '다시'
            self.dirty = True
        elif job["state"] == "완료":
            job["state"] = "대기"
            if self.running and job["id"] not in self.pending:
                self.pending.append(job["id"])

    def on_setting(self, key):             # 설정 칸을 직접 고침
        if not self.ready or self.filling:
            return
        if self.locked():
            return self.after_idle(self.keep_running)
        value = bool(self.flags[key].get()) if key in JOB_FLAGS else self.vals[key].get().strip()
        for job in self.targets():
            self.update_job(job, {key: value})
        self.preset_name.set(self.label_for(self.base_preset, self.screen_values()))
        self.apply_later()

    def apply_later(self):                 # 여러 값이 한꺼번에 바뀌어도 대기열은 한 번만 갱신
        if not self.apply_wait:
            self.apply_wait = True
            self.after_idle(self.apply_now)

    def apply_now(self):
        self.apply_wait = False
        self.queue_layout()
        self.show_preset_pick()
        self.save_later()

    def save_later(self):                  # 슬라이더·타자 중에는 쓰지 않고 멈춘 뒤 한 번만 저장
        if self.save_wait:
            self.after_cancel(self.save_wait)
        self.save_wait = self.after(500, self.save_queue)

    def assign_preset(self, name):         # 고른 항목(들)과 화면에 프리셋을 적용
        if name not in self.presets:
            return
        if self.locked():
            return self.keep_running()
        jobs = self.targets()
        if name == SOLO_PRESET and any(j["kind"] == "duo" for j in jobs):
            messagebox.showwarning("알림", "'단일 음성 잡음 제거' 프리셋은 좌우 CV 항목에 쓸 수 없습니다. 좌우 CV 항목의 프리셋은 그대로 둡니다.")
            jobs = [j for j in jobs if j["kind"] != "duo"]
            if not jobs:                   # 고른 것이 모두 좌우 CV: 표시를 되돌리고 끝
                self.preset_name.set(self.label_for(self.base_preset, self.screen_values()))
                return self.show_preset_pick()
        was, self.filling = self.filling, True
        try:
            self.preset(name)
        finally:
            self.filling = was
        self.base_preset = name
        screen = self.screen_values()
        self.preset_name.set(self.label_for(name, screen))
        values = {k: screen[k] for k in self.presets[name] if k in screen}
        for job in jobs:
            self.update_job(job, values, base=name)
        if name == SOLO_PRESET and (self.job(self.view) or {}).get("kind") == "duo":
            self.show_job(self.view)       # 보고 있는 좌우 CV 항목은 화면도 원래 값으로
        self.apply_now()

    def rebase(self, base):                # 설정 불러오기·기본값: 고른 항목의 바탕 프리셋도 바꿈
        if self.locked():
            return self.keep_running()
        self.base_preset = base
        for job in self.targets():
            self.update_job(job, {}, base=base)
        self.preset_name.set(self.label_for(base, self.screen_values()))
        self.apply_later()

    def show_preset_pick(self):            # 고른 항목들의 프리셋이 같으면 그 이름, 섞여 있으면 빈 칸
        names = {self.job(i).get("preset", CUSTOM) for i in self.qtree.selection() if self.job(i)}
        self.job_preset.set(names.pop() if len(names) == 1 else "")
        self.job_preset_box.state(["!disabled" if self.qtree.selection() and not self.locked() else "disabled"])

    def set_state(self, job, state):
        job["state"] = state
        self.queue_sync()

    def select_job(self, jid):
        self.qtree.selection_set(jid); self.qtree.focus(jid); self.qtree.see(jid)
        self.show_job(jid)

    def on_job(self, _):
        sel = self.qtree.selection()
        self.show_preset_pick()
        if sel:
            jid = self.qtree.focus() if self.qtree.focus() in sel else sel[0]
            if jid != self.view:
                self.show_job(jid)

    def show_job(self, jid):
        self.view = jid
        job = self.job(jid)
        if job:
            self.switch_owner(job["key"])
            self.base_preset = job.get("base")
            self.set_screen(job["set"])
            self.preset_name.set(job.get("preset", CUSTOM))
        self.seg_title.set(f"대기열에서 고른 항목의 구간: {self.job_name(job)}" if job else "대기열이 비어 있습니다.")
        self.refresh_later()
        self.states_later()      # 음원 하나/좌우 CV 에 따라 효과 없는 설정 표시가 다름

    def refresh_later(self):
        if self.refresh_wait:
            self.after_cancel(self.refresh_wait)
        self.silence()                      # 앞 음원의 목록은 바로 비워 잘못 고치지 않게
        self.shown, self.items = None, []
        self.tree.delete(*self.tree.get_children())
        self.refresh_wait = self.after(150, self.refresh)

    def remove_jobs(self, ids=None):
        ids = [i for i in (ids or self.qtree.selection()) if i != self.running]
        first = min((self.qtree.index(i) for i in ids if self.qtree.exists(i)), default=0)
        self.cut = [i for i in self.cut if i not in ids]
        for jid in ids:
            shutil.rmtree(self.clip_dir(jid), ignore_errors=True)      # 듣기 조각(다시 만들 수 있는 것)만 지움
        self.jobs = [j for j in self.jobs if j["id"] not in ids]
        self.pending = [i for i in self.pending if i not in ids]
        self.queue_sync()
        if self.view in ids:
            self.view = None
            if self.jobs:                       # 탐색기처럼 빠진 자리의 다음 항목을 고름
                self.anchor = self.jobs[min(first, len(self.jobs) - 1)]["id"]
                self.select_job(self.anchor)
            else:
                self.show_job(None)

    def clear_jobs(self):
        if self.jobs and messagebox.askyesno("대기열 비우기", "대기열을 비울까요? 만든 음성 파일은 지우지 않습니다."):
            self.remove_jobs([j["id"] for j in self.jobs])

    def redo_jobs(self):
        for jid in self.qtree.selection():
            job = self.job(jid)
            if job and jid != self.running:
                job["state"] = "대기"
                if self.running and jid not in self.pending:
                    self.pending.append(jid)
        self.queue_sync()

    def save_queue(self):
        if self.save_wait:
            self.after_cancel(self.save_wait); self.save_wait = None
        try:
            write_json(os.path.join(self.base, "queue.json"), dict(jobs=self.jobs, keys=self.keys, mode=getattr(self, "run_mode", "full"), run=getattr(self, "left_run",
                       [i for i in [getattr(self, "running", None), *getattr(self, "pending", [])] if i]
                       or getattr(self, "interrupted", []))), 1)          # 묻기에 답하기 전에 꺼져도 남김
        except OSError:
            pass

    def load_queue(self):
        path = os.path.join(self.base, "queue.json")
        if os.path.exists(path):
            try:
                with open(path, encoding="utf-8") as f:
                    data = json.load(f)
                self.keys = data["keys"]
                self.interrupted = data.get("run", [])
                self.run_mode = data.get("mode", "full")
                self.jobs = [dict(j, state="중단" if j["state"] == "진행 중" else j["state"])
                             for j in data["jobs"] if all(os.path.exists(p) for p in j["paths"])]
                screen = self.screen_values()
                for j in self.jobs:          # 예전 대기열이나 새로 생긴 설정은 지금 화면 값으로 채움
                    j["base"] = j.get("base", self.base_preset)
                    j["set"] = {**screen, **j.get("set", {})}
                    j["base"] = RENAMED.get(j["base"], j["base"])
                    if j["base"] not in self.presets:
                        j["base"] = MOVED.get(j["base"], j["base"])
                    if j["kind"] == "duo" and j["base"] == SOLO_PRESET:      # 예전에 저장한 대기열
                        j["base"] = self.drop_solo(j["set"])
                    j["preset"] = self.label_for(j["base"], j["set"])
            except (OSError, ValueError, KeyError, TypeError):
                self.jobs, self.keys = [], {}
            self.queue_sync()
        else:                              # 예전 버전에서 마지막으로 고른 것을 대기열로
            old = self.loaded.get("gui", {}).get("paths", {})
            left, right = old.get("left", ""), old.get("right", "")
            if os.path.isfile(left) and os.path.isfile(right):
                if getattr(self, "owner", None) == os.path.basename(left):
                    self.owner = f"{os.path.basename(left)} + {os.path.basename(right)}"
                self.add_job("duo", [left, right])
            elif os.path.isfile(old.get("source", "")):
                self.add_job("source", [old["source"]])
            elif os.path.isdir(old.get("parts", "")):
                self.add_job("parts", [old["parts"]])
        if self.jobs and self.view is None:
            self.select_job(self.jobs[0]["id"])
        elif not self.jobs:
            self.show_job(None)

    # ---- 설정
    def preset_value(self, key):
        return self.flags[key].get() if key in self.flags else self.vals[key].get().strip()

    def preset(self, name):
        for key, value in self.presets.get(name, {}).items():
            (self.flags if key in self.flags else self.vals)[key].set(value)

    def load_presets(self):
        try:
            with open(os.path.join(self.base, "presets.json"), encoding="utf-8-sig") as f:
                return merge_presets(clean_presets(json.load(f)))
        except (OSError, ValueError, AttributeError):
            return merge_presets()

    def unify_edges(self):
        """v1.2.2: 저장해 둔 프리셋과 지금 값의 '시작과 끝'을 처음 한 번만 통일(이후에 직접 바꾼 값은 유지)"""
        mark = os.path.join(self.base, "edges_v122.done")
        if os.path.exists(mark):
            return
        for values in self.presets.values():
            values.update(EDGES)
        for key, value in EDGES.items():
            self.vals[key].set(value)
        self.save_presets(self.preset_name.get())
        self.remember()
        try:
            open(mark, "w").close()
        except OSError:
            pass

    def unify_shared(self):
        """v1.4.2: 저장해 둔 프리셋과 지금 값의 SHARED 항목을 처음 한 번만 통일(이후에 직접 바꾼 값은 유지)"""
        mark = os.path.join(self.base, "shared_v142.done")
        if os.path.exists(mark):
            return
        for values in self.presets.values():
            values.update(SHARED)
        for key, value in SHARED.items():
            self.vals[key].set(value)
        self.save_presets(self.preset_name.get())
        self.remember()
        try:
            open(mark, "w").close()
        except OSError:
            pass

    def unify_scene(self):
        """v1.6.1: 모든 프리셋(직접 만든 것 포함)과 지금 값의 최소 장면 길이를 처음 한 번만 200초 ±100초로"""
        mark = os.path.join(self.base, "scene_v161.done")
        if os.path.exists(mark):
            return
        new = {k: PRESET_COMMON[k] for k in ("min_scene_s", "min_scene_jitter_s")}
        for values in self.presets.values():
            values.update(new)
        for key, value in new.items():
            self.vals[key].set(value)
        self.save_presets(self.preset_name.get())
        self.remember()
        try:
            open(mark, "w").close()
        except OSError:
            pass

    def unify_roles(self):
        """v1.7.0: 저장돼 있던 '미미후 많이'와 '좌우 균형 우선'의 값을 처음 한 번만 제 역할에 맞게 바꿈"""
        mark = os.path.join(self.base, "roles_v172.done")
        if os.path.exists(mark):
            return
        for name, keys in (("미미후 많이", ("min_scene_s", "min_scene_jitter_s")), ("좌우 균형 우선", ("ear_rest_s", "xfade_s", "pair_unit_s", "blow_after_s"))):
            new = {k: PRESETS[name][k] for k in keys}
            if name in self.presets:
                self.presets[name].update(new)
            if self.preset_name.get() == name:
                for key, value in new.items():
                    self.vals[key].set(value)
        for values in self.presets.values():     # 귀마다 따로 쉬는 프리셋은 지금까지 0.3초로 이어 붙였으므로 그 값으로
            if float(values.get("ear_rest_s") or 0) > 0:
                values["xfade_s"] = "0.3"
        if float(self.vals["ear_rest_s"].get() or 0) > 0:
            self.vals["xfade_s"].set("0.3")
        self.save_presets(self.preset_name.get())
        self.remember()
        try:
            open(mark, "w").close()
        except OSError:
            pass

    def unify_shape(self):
        """v1.5.0: 저장돼 있던 기본 제공 프리셋을 처음 한 번만 새 값(핥는 방식)으로 바꿈. 직접 만든 프리셋은 그대로"""
        mark = os.path.join(self.base, "shape_v150.done")
        if os.path.exists(mark):
            return
        for name, values in PRESETS.items():
            self.presets[name] = dict(values)
        name = self.preset_name.get()
        if name in PRESETS:
            self.preset(name)
        self.save_presets(name)
        self.remember()
        try:
            open(mark, "w").close()
        except OSError:
            pass

    def preset_export(self):
        path = filedialog.asksaveasfilename(initialdir=self.base, initialfile="presets.json", title="프리셋 내보내기",
                                            defaultextension=".json", filetypes=[("프리셋 파일", "*.json")])
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(self.presets, f, ensure_ascii=False, indent=2)
        except OSError as e:
            return messagebox.showerror("오류", f"프리셋을 내보내지 못했습니다: {e}")
        messagebox.showinfo("프리셋 내보내기", f"프리셋 {len(self.presets)}개를 저장했습니다.")

    def preset_import(self):
        path = filedialog.askopenfilename(initialdir=self.base, title="프리셋 가져오기", filetypes=[("프리셋 파일", "*.json")])
        if not path:
            return
        try:
            with open(path, encoding="utf-8-sig") as f:
                new = clean_presets(json.load(f))
        except (OSError, ValueError, AttributeError):
            new = {}
        new.pop(CUSTOM, None)
        if not new:
            return messagebox.showwarning("알림", "프리셋이 들어 있는 파일이 아닙니다.")
        same = [n for n, v in new.items() if n in self.presets
                and {**PRESET_COMMON, **self.presets[n], **v} != self.presets[n]]
        if same and not messagebox.askyesno("프리셋 가져오기", "이름이 같고 값이 다른 프리셋이 있습니다. 덮어쓸까요?\n"
                                            "(아니요: 새 이름의 프리셋만 넣음)\n\n" + "\n".join(same[:10])):
            new = {n: v for n, v in new.items() if n not in same}
        self.presets = merge_presets(self.presets, new)
        self.save_presets(self.preset_name.get())
        messagebox.showinfo("프리셋 가져오기", f"프리셋 {len(new)}개를 가져왔습니다.")

    def save_presets(self, select):
        self.preset_box.configure(values=list(self.presets))
        self.preset_name.set(select)
        if select in self.presets:
            self.base_preset = select
        for j in self.jobs:
            j["preset"] = self.label_for(j.get("base"), j["set"])
        if self.jobs:
            self.apply_later()
        try:
            write_json(os.path.join(self.base, "presets.json"), self.presets)
        except OSError as e:
            messagebox.showerror("오류", f"프리셋을 저장하지 못했습니다: {e}")

    def ask_name(self, title, initial=""):
        return (simpledialog.askstring(title, "프리셋 이름", initialvalue=initial, parent=self) or "").strip()

    def preset_add(self):
        try:
            for key in PRESET_KEYS:
                if key in self.vals:
                    float(self.vals[key].get())
        except ValueError:
            return messagebox.showwarning("알림", "설정 탭의 숫자 칸에 빈 곳이나 잘못된 값이 있습니다. 고친 뒤 추가해 주세요.")
        name = self.ask_name("프리셋 추가")
        if name == CUSTOM:
            return messagebox.showwarning("알림", f"'{CUSTOM}'은 프리셋 이름으로 쓸 수 없습니다.")
        if not name or (name in self.presets and not messagebox.askyesno(
                "프리셋 추가", f"'{name}' 프리셋이 이미 있습니다. 지금 값으로 덮어쓸까요?")):
            return
        self.presets[name] = {k: self.preset_value(k) for k in PRESET_KEYS}
        self.save_presets(name); self.remember()
        for j in self.jobs:          # 방금 저장한 값과 같은 '커스텀' 항목은 새 이름으로
            if j["preset"] == CUSTOM and self.label_for(name, j["set"]) == name:
                j["base"], j["preset"] = name, name

    def preset_rename(self):
        old = self.preset_name.get()
        if old in PRESETS:
            return messagebox.showwarning("알림", "기본 제공 프리셋은 이름을 바꿀 수 없습니다.")
        if old not in self.presets:
            return messagebox.showwarning("알림", "이름을 바꿀 프리셋을 먼저 골라 주세요.")
        new = self.ask_name("이름 변경", old)
        if not new or new == old:
            return
        if new == CUSTOM:
            return messagebox.showwarning("알림", f"'{CUSTOM}'은 프리셋 이름으로 쓸 수 없습니다.")
        if new in self.presets:
            return messagebox.showwarning("알림", "같은 이름의 프리셋이 이미 있습니다.")
        self.presets = {new if n == old else n: v for n, v in self.presets.items()}
        self.save_presets(new); self.remember()
        self.repoint_jobs(old, new)

    def preset_delete(self):
        name = self.preset_name.get()
        if name in PRESETS:
            return messagebox.showwarning("알림", "기본 제공 프리셋은 삭제할 수 없습니다.")
        if name not in self.presets:
            return messagebox.showwarning("알림", "삭제할 프리셋을 먼저 골라 주세요.")
        if messagebox.askyesno("프리셋 삭제", f"'{name}' 프리셋을 삭제할까요?"):
            del self.presets[name]
            if self.jobs:            # 음원에 적힌 값은 그대로 두고 이름만 '커스텀'
                self.save_presets(CUSTOM)
            else:
                self.save_presets(DEFAULT_PRESET); self.preset(DEFAULT_PRESET)
            self.repoint_jobs(name, "")
            self.remember()

    def repoint_jobs(self, old, new):      # 프리셋 이름을 바꾸거나 지웠을 때 대기열도 따라감
        if self.base_preset == old:
            self.base_preset = new
        for j in self.jobs:
            if j.get("base") == old:
                j["base"] = new
            j["preset"] = self.label_for(j.get("base"), j["set"])
        self.queue_sync()
        self.show_preset_pick()

    def load(self, silent=False):
        try:
            with open(self.params.get(), encoding="utf-8-sig") as f:
                data = json.load(f)
            self.loaded = data
            self.owner = data.get("seg_owner")
            if data.get("fadein_s") == 0.9 and not data.get("v20"):
                data["fadein_s"] = 3
            if not data.get("v41") and RENAMED.get(n := data.get("gui", {}).get("preset", DEFAULT_PRESET), n) in PRESETS:
                data.update(xfade_s=0, quiet_edges=True)          # 예전 설정도 한 번만 새 기본값으로
            for key, _, default, _ in SPECS:
                self.vals[key].set(show(key, data.get(key, default)))
            saved = dict(data.get("gui", {}), center_remove=data.get("center_remove", False),
                         use_gpu=data.get("use_gpu", True), drop_center=data.get("drop_center", True),
                         lick_only=data.get("lick_only", True),
                         music_on=data.get("music_on", True),
                         quiet_edges=data.get("quiet_edges", True),
                         wave_on=data.get("wave_on", True),
                         blow_on=data.get("blow_on", True), blow_left_first=data.get("blow_left_first", True),
                         lick_alternate=data.get("lick_alternate", False),
                         brain_on=data.get("brain_on", False), fill_short=data.get("fill_short", False),
                         keep_flow=data.get("keep_flow", False))
            for key, _, default in FLAGS:
                self.flags[key].set(saved.get(key, default))
            self.mode.set(saved.get("mode", "sample"))
            self.play_vol.set(saved.get("play_vol", 100))
            saved["preset"] = RENAMED.get(saved.get("preset"), saved.get("preset"))
            base = saved.get("preset_base") or saved.get("preset")
            base = RENAMED.get(base, base)
            if base not in self.presets:
                base = MOVED.get(base, base)
            if saved.get("preset") in (*self.presets, CUSTOM):
                self.preset_name.set(saved["preset"])
            for key, _, options in CHOICES:
                value = saved.get(key)
                self.choices[key].set(next((n for n, v in options.items() if v == value), next(iter(options))))
            for key, _ in SEG_KEYS:
                self.segs[key].delete("1.0", "end")
                self.segs[key].insert("1.0", ("\n" if key == "ear_segments" else ", ").join(data.get(key, [])))
            self.base_preset = base if base in self.presets else self.base_preset
            if self.ready:
                self.rebase(self.base_preset)
            if self.view:
                self.show_job(self.view)
        except Exception as e:
            if not silent:
                messagebox.showerror("오류", f"설정 파일을 읽지 못했습니다: {e}")
            elif os.path.isfile(self.params.get()):     # 켤 때 깨진 설정: 덮어쓰기 전에 남겨 둠
                try:
                    shutil.copy2(self.params.get(), self.params.get() + ".bak")
                except OSError:
                    return
                self.after(300, messagebox.showwarning, "알림",
                           "설정 파일이 깨져 기본값으로 켰습니다.\n예전 파일은 params.json.bak 으로 남겼습니다.")

    def read_segs(self):
        return {k: [s.strip() for s in w.get("1.0", "end").replace("\n", ",").split(",") if s.strip()]
                for k, w in self.segs.items()}

    def write_segs(self, data):
        for k, w in self.segs.items():
            w.delete("1.0", "end"); w.insert("1.0", ("\n" if k == "ear_segments" else ", ").join(data.get(k, [])))

    def switch_owner(self, name):          # 구간 칸을 다른 항목의 것으로 바꿈
        owner = getattr(self, "owner", None)
        if name == owner:
            return
        store, now = self.loaded.setdefault("per_file", {}), self.read_segs()
        if owner:
            store[owner] = now
        new = store.get(name, {})
        if not owner and name not in store and any(now.values()) and messagebox.askyesno(
                "구간 설정", f"지금 적힌 구간을 '{name}'에 그대로 쓸까요?\n(아니요: 비웁니다)"):
            new = now
        self.owner = name
        self.write_segs(new)

    def clip_dir(self, jid=None):
        out = self.out.get() or os.path.join(os.path.dirname(self.base), "out")
        return os.path.join(out, "_preview", jid or self.view or "_")

    def source_name(self, who):            # 검토 표의 음원 칸에 보일 실제 파일 이름(폴더 항목은 폴더 이름)
        job = self.job(self.view)
        if not job:
            return who
        if job["kind"] == "duo":
            return f"{who} · {os.path.basename(job['paths'][who == '오른쪽'])}"
        return os.path.basename(job["paths"][0])

    def labels(self):                      # 직접 고른 판정(음원마다 따로, params.json 에 저장)
        return self.loaded.get("labels", {}).get(getattr(self, "owner", None) or "", [])

    def sort_by(self, col):                # 머리글: 오름차순 → 내림차순 → 원래 순서
        if not self.sort or self.sort[0] != col:
            self.sort = (col, False)
        else:
            self.sort = None if self.sort[1] else (col, True)
        for c, title in self.heads.items():
            mark = (" ▼" if self.sort[1] else " ▲") if self.sort and self.sort[0] == c else ""
            self.tree.heading(c, text=title + mark)
        self.fill()

    def read_list(self):
        try:
            with open(os.path.join(self.clip_dir(), "list.json"), encoding="utf-8") as f:
                data = json.load(f)
            self.items, self.sources = data["rows"], data["src"]
            self.old_list = False
            for row in self.items:          # 1.9.4 까지의 목록: 분류하지 못한 행
                if row["k"] == "모르겠음":
                    row["k"] = review.SKIP
        except (OSError, ValueError, KeyError, TypeError) as e:
            self.items, self.sources = [], {}
            self.old_list = isinstance(e, TypeError)      # 예전 버전이 만든 목록

    def fill(self):
        self.read_list()
        chosen, focus = self.tree.selection(), self.tree.focus()
        top = self.tree.yview()[0]           # 다시 채운 뒤에도 보던 위치 그대로
        self.tree.delete(*self.tree.get_children())
        segs, labels, only = self.read_segs(), self.labels(), self.show_only.get()
        rows, self.counts = [], [0, 0.0, 0, 0.0, 0]          # 포함 개수·초, 미포함 개수·초, 확인할 곳
        for i, it in enumerate(self.items):
            on, kind, note = review.included(segs, it), review.label_of(labels, it), it["note"]
            warn = "애매" in note
            if on != it["on"]:
                note = "바꿈" + (" · " + note if note else "")
            elif kind != it["k"]:
                note = "판정 직접 고름" + (" · " + note if note else "")
            length = it["b"] - it["a"]
            self.counts[0 if on else 2] += 1; self.counts[1 if on else 3] += length; self.counts[4] += warn
            if not (only == "전체" or (only == "포함" and on) or (only == "미포함" and not on)
                    or (only == "확인할 곳" and warn) or only == kind):
                continue
            rows.append((i, on, kind, it["a"], length, note, self.source_name(it["who"]), warn))
        if self.sort:
            col, reverse = self.sort
            if col != "s":
                rows.sort(key=lambda r: r[3])          # 값이 같으면 시각 순
            rows.sort(key={"on": lambda r: not r[1], "k": lambda r: r[2], "s": lambda r: r[3],
                           "d": lambda r: r[4], "n": lambda r: r[5], "w": lambda r: natural(r[6])}[col], reverse=reverse)
        for n, (i, on, kind, start, length, note, _, warn) in enumerate(rows):
            tags = (() if on else ("off",)) + (("warn",) if warn else ("odd",) if n % 2 else ())
            span = f"{review.clock(start)}-{review.clock(start + length)}"
            self.tree.insert("", "end", iid=str(i), tags=tags,
                             values=("포함" if on else "미포함", review.shown(kind), span, f"{length:.1f}초", note, ""))
        self.review_names()
        chosen = [r for r in chosen if self.tree.exists(r)]
        if chosen:
            self.tree.selection_set(chosen)
            self.tree.focus(focus if focus in chosen else chosen[0])
        self.review_summary()
        self.tree.update_idletasks()
        self.tree.yview_moveto(top)

    def fit_names(self):                   # 음원 칸 폭이 바뀐 때만 이름을 다시 줄임
        if self.tree.column("w", "width") != getattr(self, "name_width", None):
            self.review_names()

    def review_names(self):                # 음원 칸: 긴 이름은 중앙을 줄여 번호·확장자가 보이게
        self.name_width = self.tree.column("w", "width")
        font, width = tkfont.nametofont("TkDefaultFont"), self.name_width - 16
        short = {}                         # 같은 이름은 한 번만 계산(행이 수천 개, 이름은 한두 개)
        for row in self.tree.get_children():
            who = self.items[int(row)]["who"]
            if who not in short:
                short[who] = fit(self.source_name(who), width, font)
            self.tree.set(row, "w", short[who])

    def review_summary(self):
        if self.tree.get_children():
            self.empty.place_forget()
        else:
            self.empty.configure(text="이 조건에 맞는 행이 없습니다." if self.items else
                                 "예전 버전에서 만든 목록입니다. [시작]으로 다시 만들면 나옵니다." if getattr(self, "old_list", False) else
                                 "아직 목록이 없습니다. 대기열의 항목을 만들면 여기에 나옵니다.")
            self.empty.place(relx=0.5, rely=0.5, anchor="center")
        on_n, on_s, off_n, off_s, warn = getattr(self, "counts", [0, 0, 0, 0, 0])
        mmss = lambda v: f"{int(v//60)}:{int(v % 60):02d}"
        text = f"포함 {on_n}개 {mmss(on_s)}  ·  미포함 {off_n}개 {mmss(off_s)}  ·  확인할 곳 {warn}"
        job = self.job(self.view)
        changed = bool(job) and (job["state"] == "다시" or (job["id"] == self.running and self.dirty))
        if changed:
            text = i18n.tr(text) + i18n.tr("     ● [시작]을 눌러야 반영")     # 따로 옮겨야 앞 문장의 틀에 섞이지 않음
        self.review_info.set(text if self.items or changed else "")
        self.review_info_label.configure(foreground=ORANGE if changed else "#66707E")

    def current(self):
        sel = self.tree.selection()
        if not sel:
            return None
        focus = self.tree.focus()
        return self.items[int(focus if focus in sel else sel[0])]

    def picked(self):
        return [self.items[int(r)] for r in self.tree.selection()]

    def edit_rows(self, change):           # 고른 행들에 change(구간 칸, 판정 기록, 행) 을 적용
        rows = self.picked()
        if not rows:
            return
        segs, labels = self.read_segs(), self.labels()
        for row in rows:
            segs, labels = change(segs, labels, row)
        self.write_segs(segs)
        self.loaded.setdefault("labels", {})[getattr(self, "owner", None) or ""] = labels
        job = self.job(self.view)
        if job and job["id"] == self.running:
            self.dirty = True
        elif job and job["state"] == "완료":
            self.set_state(job, "다시")
        self.fill()

    def set_included(self, on):
        def change(segs, labels, row):
            if review.included(segs, row) == on:
                return segs, labels
            kind = review.label_of(labels, row)
            if on and kind == "미미후" and row["who"] != "원본":
                kind = "손+미미나메"
            # 다시 만든 뒤에도 같은 판정으로 보이게 함께 기록
            return review.choose(segs, row, on, kind), review.relabel(labels, row, kind)
        self.edit_rows(change)
        return "break"

    def toggle(self):
        it = self.current()
        if it:
            self.set_included(not review.included(self.read_segs(), it))
        return "break"

    def set_kind(self, kind):              # 판정을 바꾸면 그 판정의 규칙(살림/지움/바람)대로 포함·미포함도 바뀜
        if kind == "미미후" and any(r["who"] != "원본" for r in self.picked()):
            return messagebox.showinfo("미미후", "좌우 CV를 따로 고른 작업에는 미미후를 따로 넣을 수 없습니다.")
        def change(segs, labels, row):
            return review.choose(segs, row, review.RULE[kind], kind), review.relabel(labels, row, kind)
        self.edit_rows(change)

    def on_menu(self, e):
        row = self.tree.identify_row(e.y)
        if not row:
            return
        if row not in self.tree.selection():
            self.tree.selection_set(row)
        self.tree.focus(row)
        self.row_menu.tk_popup(e.x_root, e.y_root)

    def on_pick(self, _):
        sel = self.tree.selection()
        if len(sel) != 1 or sel[0] == getattr(self, "shown", None):
            return                          # 여러 행을 고를 때는 저절로 재생하지 않음
        self.shown = sel[0]
        self.silence(); self.draw(); self.play(0)

    def clip(self, row):
        """행의 앞뒤 2초를 원본에서 바로 읽음 → (16비트 스테레오 48kHz 바이트, 시작초, 행 시작, 행 끝). 최대 60초"""
        key = (self.view, row["who"], row["a"], row["b"])
        if self.sound and self.sound[0] == key:
            return self.sound[1]
        lo = max(0.0, row["a"] - 2)
        hi = min(row["b"] + 2, lo + 60)
        kw = {"creationflags": subprocess.CREATE_NO_WINDOW} if sys.platform.startswith("win") else {}
        data = b""
        for path, start, length in self.sources.get(row["who"], []):
            a, b = max(lo, start), min(hi, start + length)
            if b - a <= 0.01:
                continue
            r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{a - start:.3f}", "-t", f"{b - a:.3f}", "-i", path, "-vn",
                                "-f", "s16le", "-ac", "2", "-ar", "48000", "-"], capture_output=True, timeout=30, **kw)
            if r.returncode:
                raise OSError(r.stderr.decode("utf-8", "replace").strip()[-200:])
            data += r.stdout[:len(r.stdout)//4*4]
        if not data:
            raise OSError("원본 파일을 읽지 못했습니다")
        out = data, lo, row["a"] - lo, row["b"] - lo
        self.sound = key, out
        return out

    def draw(self):
        it, c = self.current(), self.wave
        k = max(1, c.winfo_height()) / dp(112) if c.winfo_height() > 1 else 1
        c.delete("all")
        self.length = 1.0
        if not it:
            c.create_text(c.winfo_width() / 2, dp(55) * k, text="행을 선택하면 파형이 여기에 표시됩니다", fill="#8A94A3")
            return
        try:
            raw, _, a, b = self.clip(it)
        except (OSError, subprocess.TimeoutExpired) as e:
            c.create_text(c.winfo_width() / 2, dp(55) * k, text=f"소리를 읽지 못했습니다: {e}", fill="#8A94A3")
            return
        data = array.array("h", raw); self.length = len(data) / 2 / 48000
        W = max(200, c.winfo_width())
        c.create_rectangle(W*a/self.length, 0, W*b/self.length, dp(112) * k, fill="#FFF1C2", outline="")
        step = len(data) // 2 / W
        for ch, mid, color in ((0, dp(30) * k, BLUE), (1, dp(82) * k, ORANGE)):
            for px in range(W):
                part = data[int(px*step)*2 + ch:int((px+1)*step)*2:16]
                h = max(map(abs, part), default=0) / 32768 * dp(26) * k
                c.create_line(px, mid - h, px, mid + h + 1, fill=color)
        if not self.playing and self.pos:
            self.playhead(self.pos)

    def on_space(self, e):
        kind = e.widget.winfo_class() if hasattr(e.widget, "winfo_class") else ""
        if (self.nb.select() == str(self.review_tab) and e.widget.__class__ is not str and e.widget.winfo_toplevel() is self
                and kind not in ("Entry", "TEntry", "Text", "TCombobox", "TButton", "TCheckbutton", "TRadiobutton")):
            self.play_pause()
            return "break"

    def play_pause(self):
        if not self.playing:
            return self.play(self.pos)
        at = min(0.999, (time.time() - self.play_start) / self.length)
        self.silence()
        self.pos = at
        self.playhead(at)

    def playhead(self, frac):
        x = self.wave.winfo_width() * frac
        self.wave.delete("head")
        self.wave.create_line(x, 0, x, self.wave.winfo_height(), fill=INK, width=dp(2), tags="head")

    def silence(self):                     # 정지: 다음 재생은 처음부터
        self.play_id = getattr(self, "play_id", 0) + 1
        self.playing, self.pos = False, 0
        self.play_btn.configure(text="▶ 재생")
        self.wave.delete("head")
        if self.player:
            (self.player.stop if sys.platform.startswith("win") else self.player.terminate)()
            self.player = None

    def play(self, frac):
        it = self.current()
        if not it:
            return
        self.silence()
        try:
            vol = self.play_vol.get() / 100
            windows = sys.platform.startswith("win")
            data = self.clip(it)[0]
            self.length = len(data) / 4 / 48000
            rest = data[int(len(data) // 4 * frac) * 4:]      # 누른 위치부터
            if windows:
                import player
                self.player = player.Player(rest, 2, 48000, vol)
            else:                                  # 윈도우가 아니면 임시 파일로(음량은 다시 재생할 때 반영)
                if vol < 0.995:
                    import numpy as np
                    rest = (np.frombuffer(rest, "<i2") * vol).astype("<i2").tobytes()
                path = os.path.join(tempfile.gettempdir(), f"asmr_play_{self.play_id % 4}.wav")
                with wave.open(path, "wb") as w:
                    w.setnchannels(2); w.setsampwidth(2); w.setframerate(48000); w.writeframes(rest)
                self.player = subprocess.Popen(["ffplay", "-v", "quiet", "-nodisp", "-autoexit", path])
        except (OSError, RuntimeError, wave.Error, subprocess.TimeoutExpired) as e:
            self.status.set(f"재생하지 못했습니다: {e}"); return
        me, self.play_start = self.play_id, time.time() - frac * self.length
        self.playing, self.pos = True, frac
        self.play_btn.configure(text="❚❚ 일시정지")
        def move():
            t = time.time() - self.play_start
            if me == self.play_id:
                if t < self.length or (windows and self.player.thread.is_alive()):   # 끝부분이 잘리지 않게 다 들릴 때까지
                    self.playhead(min(1, t / self.length))
                    self.after(40, move)
                else:
                    self.silence(); self.wave.delete("head")
        move()

    def convert(self, key, label, text, old):     # 화면에 적힌 글자 → 설정 파일 값
        if text == show(key, old):        # 안 바꾼 값은 그대로(다시 분석하지 않게)
            return old
        try:
            v = float(text)
            if not math.isfinite(v):
                raise ValueError
        except ValueError:
            raise ValueError(f"'{label}' 칸에는 숫자를 넣어 주세요.")
        if key == "ceiling":
            v = 10 ** (min(v, 0) / 20)
        elif v < 0 and not key.endswith("_db") and key != "xfade_s":
            raise ValueError(f"'{label}' 값은 0 이상이어야 합니다.")
        if key == "seam_match_db" and v < 0:
            raise ValueError(f"'{label}' 값은 0 이상이어야 합니다.")
        if key in ("asr_window_s", "asr_step_s", "threads", "sample_s", "scene_s") and v <= 0:
            raise ValueError(f"'{label}' 값은 0보다 커야 합니다.")
        if key in ("rest_s", "ear_rest_s", "rest_jitter_s", "scene_fade_s", "tail_silence_s", "blow_resume_s", "flow_pause_s") and v > 600:
            raise ValueError(f"'{label}' 값은 600초 이하로 넣어 주세요.")   # 무음을 그만큼 만들어 메모리가 모자람
        if key in ("swap_count", "brain_count") and v > 1000:
            raise ValueError(f"'{label}' 값은 1000 이하로 넣어 주세요.")
        if key in ("threads", "pair_window", "min_chars", "swap_count", "brain_count"):
            v = int(v)
        return int(v) if float(v).is_integer() else v

    def collect(self):
        data = dict(self.loaded, v20=True, v41=True)
        if getattr(self, "owner", None):      # 구간은 음원 파일마다 따로 보관
            data["seg_owner"] = self.owner
            data["per_file"] = dict(data.get("per_file", {}), **{self.owner: self.read_segs()})
        for key, label, default, _ in SPECS:
            data[key] = self.convert(key, label, self.vals[key].get().strip(), data.get(key, default))
        for key, label in (("tempo", "빠르기"), ("sharp", "또렷함"), ("long", "이어짐"), ("bright", "높은 소리")):
            if not data[key + "_lo"] < data[key + "_hi"] <= 100:
                raise ValueError(f"'{label} 순위'는 '이 이상'이 '이 이하'보다 작고, 100을 넘지 않아야 합니다.")
        data["center_remove"] = self.flags["center_remove"].get()
        data["use_gpu"] = self.flags["use_gpu"].get()
        for k in ("drop_center", "blow_on", "blow_left_first", "lick_only", "quiet_edges", "wave_on", "music_on", "keep_quiet", "lick_alternate", "brain_on", "fill_short", "keep_flow"):
            data[k] = self.flags[k].get()
        data["gui"] = dict({k: v.get() for k, v in self.flags.items()
                            if k not in ("center_remove", "use_gpu", "drop_center", "blow_on", "blow_left_first", "lick_only", "quiet_edges", "wave_on", "music_on", "lick_alternate", "brain_on", "fill_short", "keep_flow")}, mode=self.mode.get(),
                           **{k: o[self.choices[k].get()] for k, _, o in CHOICES},
                           preset=self.preset_name.get(), preset_base=self.base_preset, paths={"out": self.out.get()}, play_vol=round(self.play_vol.get()))
        data.update(self.read_segs())
        self.check_segs(data)
        return data

    def check_segs(self, data):
        ear_ranges.parse(data.get("ear_segments", []))
        for key, _ in SEG_KEYS:
            if key == "ear_segments":
                continue
            for s in data.get(key, []):
                if (not re.fullmatch(r"(\d+:){0,2}\d+(\.\d+)?\s*-\s*(\d+:){0,2}\d+(\.\d+)?", s)
                        or review.parse([s])[0][0] > review.parse([s])[0][1]):     # 끝이 시작보다 앞선 것도 막음
                    raise ValueError(f"지울 구간 형식을 확인해 주세요: {s}")

    def save(self, path=None):
        try:
            data = self.collect()
            write_json(path or self.params.get(), data)
            self.loaded = data
            return True
        except Exception as e:
            messagebox.showerror("오류", str(e))
            return False

    def remember(self):                    # 지금 값과 고른 프리셋을 다음에 켤 때 그대로 (칸이 잘못되면 건너뜀)
        try:
            data = self.collect()
            write_json(os.path.join(self.base, "params.json"), data)
            self.loaded = data
        except (OSError, ValueError):
            pass

    def on_close(self):
        if getattr(self, "closing", False):
            return
        if self.proc is not None:
            self.closing = True
            sure = messagebox.askyesno("작업 중", "지금 만드는 중입니다. 정말 끌까요?\n끄면 진행 중인 작업은 중단됩니다.",
                                       icon="warning", default="no", parent=self)
            self.closing = False
            if not sure:
                return
        if self.paused:
            self.toggle_pause()
        self.left_run = [i for i in [self.running, *getattr(self, "pending", [])] if i]
        self.stopped, self.pending = True, []
        if self.proc is not None:               # 묻는 사이에 끝났을 수도 있음
            kill_tree(self.proc)
            learn_ui.restore()
        if self.running and self.job(self.running):
            self.set_state(self.job(self.running), "중단")
        self.remember()
        self.save_queue()                       # 미뤄 둔 음원별 설정까지 저장
        self.silence()
        self.destroy()

    def save_clicked(self):
        if self.save():
            messagebox.showinfo("설정", "저장했습니다.")

    def save_as(self):
        p = filedialog.asksaveasfilename(initialdir=self.base, defaultextension=".json", filetypes=[("설정 파일", "*.json")])
        if p and self.save(p):
            self.params.set(p)

    def open_preset(self):
        p = filedialog.askopenfilename(initialdir=self.base, filetypes=[("설정 파일", "*.json")])
        if p:
            self.params.set(p)
            self.load()

    def reset(self):
        for key, _, default, _ in SPECS:
            self.vals[key].set(show(key, default))
        for key, _, default in FLAGS:
            self.flags[key].set(default)
        for key, _, options in CHOICES:
            self.choices[key].set(next(iter(options)))
        self.preset(DEFAULT_PRESET)
        self.rebase(DEFAULT_PRESET)

    # ---- 실행
    def base_cmd(self, params=None, out=None):
        return [re.sub(r"pythonw(\.exe)?$", r"python\1", sys.executable, flags=re.I), "-u", os.path.join(self.base, "build.py"),
                "--params", params or self.params.get(), "--out", out or self.out.get() or os.path.join(os.path.dirname(self.base), "out"),
                *space.args(self.base)]

    # ---- 램·저장 공간
    def check_space(self, jobs, out, fmt):     # 안내 줄. 모자라서 취소하면 None
        self.config(cursor="watch"); self.update_idletasks()
        try:
            lines, short = space.estimate(jobs, out, fmt, space.load(self.base))
        finally:
            self.config(cursor="")
        if short:
            text = "\n".join(map(i18n.tr, lines)) + "\n\n" + i18n.tr("그래도 진행할까요?")
            if not i18n._ask(i18n.tr("램·저장 공간 부족"), text, [(i18n.tr("진행"), True), (i18n.tr("취소"), False)],
                             False, parent=self, icon="warning"):
                return None
        return lines

    def storage_dialog(self):
        now = space.load(self.base)
        win = tk.Toplevel(self)
        win.title("램·저장 공간"); win.resizable(False, False); win.transient(self); win.configure(bg=BG)
        body = ttk.Frame(win, padding=16); body.pack(fill="both", expand=True)
        work = tk.StringVar(value=now["work"])
        ttk.Label(body, text="긴 음성 데이터를 두는 곳", font=self.f_sec).pack(anchor="w")
        ttk.Radiobutton(body, text="하드·SSD (램을 적게 씀, 기본)", value="disk", variable=work).pack(anchor="w", pady=(6, 0))
        ttk.Radiobutton(body, text="램 (임시 파일은 적지만 램을 많이 씀)", value="ram", variable=work).pack(anchor="w", pady=(2, 0))
        ttk.Label(body, text="임시 파일 저장 위치", font=self.f_sec).pack(anchor="w", pady=(14, 4))
        row = ttk.Frame(body); row.pack(fill="x")
        paths, box = [], ttk.Combobox(row, state="readonly", width=48)

        def label(path):
            if not path:
                return i18n.tr("저장할 폴더 안 (기본)")
            have = space.free_disk(path)
            return path if have is None else path + "  " + i18n.tr(f"(남은 공간 {have / space.GB:.0f}GB)")

        def show(selected):
            paths[:] = dict.fromkeys(["", *space.drives(), selected])
            box.configure(values=[label(p) for p in paths]); box.current(paths.index(selected))

        def pick():
            p = filedialog.askdirectory(parent=win, initialdir=now["temp"] or self.base, title="임시 파일 저장 위치")
            if p:
                show(os.path.abspath(p))
        show(now["temp"])
        box.pack(side="left", fill="x", expand=True)
        ttk.Button(row, text="폴더 고르기", command=pick).pack(side="left", padx=(6, 0))
        ttk.Label(body, justify="left", wraplength=dp(520), foreground=SUB, text=
                  "원본을 푼 임시 파일은 어느 쪽을 골라도 이 위치에 만듭니다. 고른 위치에는 ASMR_temp 폴더가 생깁니다. "
                  "분석 결과와 완성 파일의 위치는 바뀌지 않습니다.").pack(anchor="w", pady=(10, 0))

        def done():
            try:
                space.save(self.base, dict(work=work.get(), temp=paths[box.current()]))
            except OSError as e:
                return messagebox.showerror("오류", f"설정을 저장하지 못했습니다: {e}", parent=win)
            win.destroy()
        bar = ttk.Frame(body); bar.pack(fill="x", pady=(14, 0))
        ttk.Button(bar, text="취소", command=win.destroy).pack(side="right")
        ttk.Button(bar, text="확인", command=done).pack(side="right", padx=(0, 8))
        win.bind("<Escape>", lambda e: win.destroy())
        win.wait_visibility(); win.grab_set()
        return win

    def run_build(self, only=None):
        if self.proc is not None:
            return
        left, right = self.left.get().strip(), self.right.get().strip()
        if (left or right) and not self.add_duo():     # 칸에 남은 조합은 대기열에 넣고 시작
            return
        if not self.jobs:
            return messagebox.showwarning("알림", "편집할 파일을 먼저 대기열에 넣어 주세요.")
        todo = only or [j["id"] for j in self.jobs if j["state"] != "완료"]
        if not todo:
            if not messagebox.askyesno("다시 만들기", "대기열이 모두 완료 상태입니다. 전부 다시 만들까요?"):
                return
            todo = [j["id"] for j in self.jobs]
        if not self.save():
            return
        extra = ["--mode", self.mode.get()]
        self.run_mode = self.mode.get()
        for key, flag in (("split", "--split"),):     # keep_order·trim 은 항목마다(next_job)
            if self.flags[key].get():
                extra.append(flag)
        # 음원마다의 설정·구간 말고는 시작할 때의 값을 모든 항목에 씀
        self.run_opts = dict(data=dict(self.loaded), extra=extra + self.format_args(),
                             out=os.path.abspath(self.out.get() or os.path.join(os.path.dirname(self.base), "out")))
        notes = self.check_space([j["paths"] for j in map(self.job, todo) if j], self.run_opts["out"],
                                 CHOICES[0][2][self.choices["format"].get()])
        if notes is None:
            return
        self.pending, self.stopped, self.count, self.ok_n, self.fail_n = todo, False, 0, 0, 0
        self.lengths = []
        self.silence(); self.nb.select(self.log_tab)
        if not only:                        # 학습 직후의 반영이면 학습 결과를 지우지 않음
            self.log.delete("1.0", "end")
        self.start_log()
        self.append("".join(n + "\n" for n in notes))
        self.next_job()

    def job_params(self, job):
        data = dict(self.run_opts["data"])
        segs = self.read_segs() if job["key"] == self.owner else self.loaded.get("per_file", {}).get(job["key"], {})
        for key, _ in SEG_KEYS:
            data[key] = segs.get(key, [])
        self.apply_job(data, job)
        self.check_segs(data)
        return data

    def apply_job(self, data, job):        # 시작할 때의 설정 위에 이 음원의 설정을 덮음
        values = job["set"]
        for key, label, default, _ in SPECS:
            if key in JOB_VALUES:
                data[key] = self.convert(key, label, str(values[key]), data.get(key, default))
        for key, label in (("tempo", "빠르기"), ("sharp", "또렷함"), ("long", "이어짐"), ("bright", "높은 소리")):
            if not data[key + "_lo"] < data[key + "_hi"] <= 100:
                raise ValueError(f"'{label} 순위'는 '이 이상'이 '이 이하'보다 작고, 100을 넘지 않아야 합니다.")
        data.update({k: values[k] for k in TOP_FLAGS})
        name = job.get("preset", CUSTOM)            # 결과 파일 이름의 [ ]: 기본 프리셋은 화면 언어로, 고친 것은 Custom
        label = "Custom" if name == CUSTOM else i18n.tr(name) if name in PRESETS else name
        data["gui"] = dict(data.get("gui", {}), preset=name, file_label=label, preset_base=job.get("base"),
                           **{k: values[k] for k in ("keep_order", "trim", "match_level", "keep_quiet")})

    def next_job(self):
        while self.pending:
            order = [j["id"] for j in self.jobs]          # 화면에 보이는 순서대로 만듦
            self.pending.sort(key=lambda i: order.index(i) if i in order else -1)
            job = self.job(self.pending.pop(0))
            if not job:
                continue
            self.count += 1
            self.label = f"[{self.count}/{self.count + len(self.pending)}] {self.job_name(job)}"
            self.append(f"\n━━ {self.label}\n")
            out = self.run_opts["out"]
            params = os.path.join(out, "_queue", job["id"] + ".json")
            try:
                for p in job["paths"]:
                    if not os.path.exists(p):
                        raise ValueError(f"파일을 찾을 수 없습니다: {p}")
                data = self.job_params(job)
                os.makedirs(os.path.dirname(params), exist_ok=True)
                with open(params, "w", encoding="utf-8") as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)
            except (OSError, ValueError) as e:
                self.fail_n += 1
                self.append(f"{e}\n"); self.set_state(job, "실패")
                continue
            cmd = self.base_cmd(params, out) + ["--listen", os.path.join(out, "_preview", job["id"])]
            if job.get("copy", 1) > 1:
                cmd += ["--copy", str(job["copy"])]
            if job["kind"] == "duo":
                cmd += ["--left", job["paths"][0], "--right", job["paths"][1]]
            else:
                cmd += [f"--{job['kind']}", job["paths"][0]]
            self.running, self.dirty, self.result_len = job["id"], False, ""
            self.set_state(job, "진행 중")
            self.save_queue()
            self.show_preset_pick()
            if self.view == job["id"]:          # 지난 목록은 곧 새로 만들어지므로 비움
                self.silence(); self.tree.delete(*self.tree.get_children()); self.draw()
                self.review_summary()
            chosen = data.get("gui", {})
            cmd += [flag for key, flag in (("keep_order", "--keep-order"), ("trim", "--trim")) if chosen.get(key)]
            if not chosen.get("match_level", True):
                cmd.append("--no-match")
            self.append(f"프리셋: {job.get('preset', CUSTOM)}\n")
            return self.launch(cmd + self.run_opts["extra"])
        self.queue_done()

    def run_concat(self):
        files = filedialog.askopenfilenames(initialdir=self.base, filetypes=MEDIA,
                                            title="이어 붙일 파일을 모두 고르세요 (이름 순서로 붙임)")
        if not files:
            return
        if len(files) < 2 or self.proc is not None:
            return self.concat(files)                # 안내는 concat 이 띄움
        exts = sorted({os.path.splitext(f)[1].lower() for f in files})
        if len(exts) == 1:
            text = i18n.tr(CONCAT_HELP) + "\n\n" + i18n.tr(LEVEL_HELP)
            how = self.ask_concat(text, [("빠른 이어 붙이기", "fast"), ("일반 이어 붙이기", "normal"), LEVEL_BUTTON])
        else:
            text = i18n.tr(CONCAT_MIXED) + "\n\n" + i18n.tr("고른 파일의 확장자") + ": " + ", ".join(exts) + "\n\n" + i18n.tr(LEVEL_HELP)
            how = self.ask_concat(text, [("일반 이어 붙이기", "normal"), LEVEL_BUTTON])
        if how:
            self.concat(files, fast=how == "fast", level=how == "level")

    def ask_concat(self, message, buttons):
        buttons = [(i18n.tr(t), v) for t, v in buttons] + [(i18n.tr("취소"), None)]
        return i18n._ask(i18n.tr("파일 이어 붙이기"), i18n.tr(message), buttons, buttons[0][1], parent=self, icon="question")

    def fast_concat_failed(self, files):
        if self.ask_concat(i18n.tr(self.fast_why) + "\n\n" + i18n.tr("일반 방식으로 붙일까요?"), [("일반 이어 붙이기", "normal")]):
            self.concat(files)

    def concat(self, files, fast=False, level=False):
        self.on_done, self.fast_why = None, None
        if self.proc is not None:
            return messagebox.showwarning("알림", "지금 만드는 중입니다. 끝난 뒤에 해 주세요.")
        if len(files) < 2:
            return messagebox.showwarning("알림", "파일을 2개 이상 골라 주세요.")
        if not self.save():
            return
        if not self.check_concat_space(files, fast):
            return
        cmd = self.base_cmd() + ["--concat", *sorted(files, key=natural)]
        self.label, self.stopped = "이어 붙이기", False
        self.silence(); self.nb.select(self.log_tab); self.log.delete("1.0", "end")
        self.start_log()
        if fast:
            cmd.append("--fast")
            self.on_done = lambda ok: self.fast_concat_failed(files) if not ok and self.fast_why else None
        if level:
            cmd.append("--level")
        self.launch(cmd + self.format_args())

    def check_concat_space(self, files, fast):     # 조금씩 읽어 붙이므로 램은 거의 안 쓰고 결과 공간만 봄
        out = os.path.abspath(self.out.get() or os.path.join(os.path.dirname(self.base), "out"))
        need = (sum(os.path.getsize(f) for f in files if os.path.exists(f)) if fast else
                space.output_bytes(space.seconds(files), CHOICES[0][2][self.choices["format"].get()]))
        have = space.free_disk(out)
        if have is None or need + 0.2 * space.GB <= have:
            return True
        lines = [f"예상 저장 공간: 약 {need / space.GB:.1f}GB ({space.drive(out)} 남은 공간 {have / space.GB:.1f}GB)",
                 "저장 공간이 모자랄 수 있습니다.", "그래도 진행할까요?"]
        return i18n._ask(i18n.tr("램·저장 공간 부족"), "\n".join(map(i18n.tr, lines)),
                         [(i18n.tr("진행"), True), (i18n.tr("취소"), False)], False, parent=self, icon="warning")

    def format_args(self):
        return [v for k, _, o in CHOICES for v in (f"--{k}", o[self.choices[k].get()])]

    def launch(self, cmd):
        if self.proc is not None:
            return
        self.started, self.stage = time.time(), "준비 중"
        self.saved = ""
        self.bar["value"] = 0
        for b in (self.run_btn, self.cat_btn):
            b.state(["disabled"])
        self.stop_btn.state(["!disabled"])
        self.paused = False
        self.pause_btn.configure(text=i18n.tr("일시정지")); self.pause_btn.state(["!disabled"])
        kw = {}
        if sys.platform.startswith("win"):
            kw["creationflags"] = subprocess.CREATE_NO_WINDOW
        else:
            kw["start_new_session"] = True
        try:
            self.proc = subprocess.Popen(cmd, cwd=self.base, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                         text=True, encoding="utf-8", errors="replace",
                                         env=dict(os.environ, PYTHONIOENCODING="utf-8", ASMR_GUI="1"), **kw)
        except OSError as e:
            return self.finish(str(e))
        threading.Thread(target=self.reader, args=(self.proc,), daemon=True).start()
        self.tick()

    def tick(self):
        if getattr(self, "tick_id", None):     # 다음 항목으로 넘어가도 타이머는 하나만
            self.after_cancel(self.tick_id)
            self.tick_id = None
        if self.proc is not None:
            t = int(time.time() - self.started)
            self.status.set(f"{self.label} · {int(self.bar['value'])}% · {self.stage} · 경과 {t//60}:{t%60:02d}")
            self.tick_id = self.after(500, self.tick)

    def reader(self, proc):
        try:
            for line in proc.stdout:
                self.after(0, self.append, line)
            rc = proc.wait()
            self.after(0, self.finish, "완료했습니다." if rc == 0 else "중단되었거나 오류가 났습니다. 위 내용을 확인해 주세요.")
        except (RuntimeError, tk.TclError):      # 창이 이미 닫힘
            pass

    def append(self, text):
        if text.startswith("@@"):
            pct, self.stage = text[2:].strip().split(" ", 1)
            self.bar["value"] = int(pct)
            return
        if self.running and text.startswith("완료: "):      # build.py 가 마지막에 알리는 결과 길이
            self.result_len = text[4:].strip()
        if text.startswith("저장: ") and not self.saved:     # 나눠 저장하면 첫 파일
            self.saved = text[len("저장: "):].strip()
        if text.startswith("빠른 이어 붙이기 불가: "):
            self.fast_why = text.strip()
        lines = text.splitlines(True)
        if self.log_path:                  # 로그 파일은 어떤 화면 언어든 영어
            try:
                with open(self.log_path, "a", encoding="utf-8") as f:
                    f.write("".join(map(i18n.english, lines)))
            except OSError:
                self.log_path = None
        self.log.insert("end", "".join(map(i18n.tr, lines)))     # 화면은 고른 언어
        self.log.see("end")

    def finish(self, msg):
        self.proc = None
        self.paused = False
        self.pause_btn.configure(text=i18n.tr("일시정지")); self.pause_btn.state(["disabled"])
        ok = msg == "완료했습니다."
        self.append(f"\n{msg}\n")
        job = self.job(self.running)
        self.running = None
        mode = self.run_opts["extra"][1] if job else ""
        if ok and self.saved and mode in ("", "full", "sample"):     # 확인용 조각은 결과로 치지 않음
            self.last_file = self.saved
            if job:
                job["file"] = self.saved
        if not job:                        # 파일 이어 붙이기·학습
            self.queue_done(msg)
            done, self.on_done = getattr(self, "on_done", None), None
            return done(ok) if done else None
        if ok:
            self.ok_n += 1
            job["length"] = self.result_len
            if job["length"]:
                self.lengths.append(job["length"])
            self.set_state(job, "다시" if self.dirty else "완료")
        else:
            self.fail_n += 0 if self.stopped else 1
            self.set_state(job, "중단" if self.stopped else "실패")
        if self.view == job["id"]:
            self.refresh()
        if self.stopped:
            return self.queue_done()
        self.next_job()

    def queue_done(self, msg=None):
        self.pending = []
        for b in (self.run_btn, self.cat_btn):
            b.state(["!disabled"])
        self.stop_btn.state(["disabled"])
        done_jobs = msg is None                # 파일 이어 붙이기는 검토할 목록이 없음
        if msg is None:
            msg = ("중단했습니다. " if self.stopped else "끝났습니다. ") + f"완료 {self.ok_n}개"
            msg += f", 실패 {self.fail_n}개 (진행 상황 확인)" if self.fail_n else ""
            clean = not (self.stopped or self.fail_n)
            self.append(f"\n{msg}\n")
        else:
            clean = msg == "완료했습니다."
        if clean:
            self.bar["value"] = 100
            if done_jobs:
                self.nb.select(self.review_tab); self.review_tab.focus_set()
        else:
            self.nb.select(self.log_tab)
            if self.log_path:
                self.append(f"로그 파일: {self.log_path}\n")
        shown = i18n.tr(msg)
        if done_jobs and len(self.lengths) == 1 and not self.stopped:
            shown += " · " + i18n.tr(f"결과 길이 {self.lengths[0]}")
        self.status.set(shown)
        if not self.stopped:
            flash_taskbar(self)

    def toggle_pause(self):
        if self.proc is None or self.proc.poll() is not None:
            return
        self.paused = not self.paused
        suspend_tree(self.proc, self.paused)
        self.pause_btn.configure(text=i18n.tr("계속" if self.paused else "일시정지"))
        if self.paused:
            self.paused_at = time.time()
            if getattr(self, "tick_id", None):
                self.after_cancel(self.tick_id); self.tick_id = None
            self.status.set(f"{self.label} · {i18n.tr('일시정지')}")
        else:
            self.started += time.time() - self.paused_at
            self.tick()

    def offer_resume(self):              # 끄거나 강제 종료해 남은 작업을 이어서
        ids = [i for i in self.interrupted if self.job(i)]
        yes = bool(ids) and self.proc is None and messagebox.askyesno(i18n.tr("이어서 하기"),
            i18n.tr(f"중단된 작업이 {len(ids)}개 있습니다. 이어서 할까요?"), parent=self)
        self.interrupted = []               # 답했으면 다시 묻지 않음
        self.save_queue()
        if yes:
            self.mode.set(self.run_mode)    # 미리듣기 등을 하던 중이면 같은 방식으로
            self.run_build(ids)

    def stop(self):
        if self.paused:
            self.toggle_pause()
        self.stopped, self.pending = True, []
        if self.proc is not None:
            kill_tree(self.proc)

    # ---- 결과
    def refresh(self):
        if self.refresh_wait:
            self.after_cancel(self.refresh_wait); self.refresh_wait = None
        out = ""                                  # 보고 있는 항목이 마지막으로 쓴 [날짜 시간] 폴더
        try:
            with open(os.path.join(self.clip_dir(), "run.txt"), encoding="utf-8") as f:
                out = f.read().strip()
        except OSError:
            pass
        self.silence()                    # 새 결과: 선택을 비워 저절로 재생되지 않게
        self.shown = None
        self.tree.delete(*self.tree.get_children())
        self.fill()
        self.draw()
        self.show_length(out)
        images = [os.path.join(out, n) for n in ("scenes.png", "왼쪽_scenes.png", "오른쪽_scenes.png")] if out else []
        try:
            self.shots = [tk.PhotoImage(file=p) for p in images if os.path.exists(p)]
        except tk.TclError:
            self.shots = []
        self.draw_map()

    def draw_map(self):                    # 장면 지도를 칸 너비에 맞춰 다시 그림
        c = self.map
        c.delete("all")
        if not self.shots:
            c.create_text(0, 0, anchor="nw", text="아직 없습니다.")
            return
        width, y, band = max(dp(200), c.winfo_width()), 0, dp(80)
        for shot in self.shots:            # 그림은 위 절반이 왼쪽 귀, 아래 절반이 오른쪽 귀
            n, half = shot.width(), shot.height() // 2
            for row in (0, 1):
                colors = [shot.get(x, row * half + half // 2) for x in range(n)]
                start = 0
                for x in range(1, n + 1):
                    if x == n or colors[x] != colors[start]:
                        rgb = colors[start]
                        rgb = rgb.split() if isinstance(rgb, str) else rgb
                        c.create_rectangle(round(start * width / n), y + row * band, round(x * width / n),
                                           y + (row + 1) * band, width=0, fill="#%02x%02x%02x" % tuple(map(int, rgb)))
                        start = x
            y += 2 * band + dp(12)

    def show_length(self, out):
        self.len_tree.delete(*self.len_tree.get_children())
        try:
            with open(os.path.join(out, "length_report.csv"), encoding="utf-8-sig", newline="") as f:
                head, *rows = list(csv.reader(f))
        except (OSError, ValueError):
            head, rows = [], []
        for c, h in zip('abcd', ('단계', '왼쪽 CV', '오른쪽 CV', '합계') if 'CV' in ''.join(head[1:2]) else ('단계', '시간', '남은 시간', '줄이려면 / 설명')):
            self.len_tree.heading(c, text=h)
        rows = [[v.replace("가운데·손 소리", "중앙·손 소리") for v in row] for row in rows]     # 1.9.5 까지 만든 표
        for n, row in enumerate(rows or [["아직 없습니다.", "", "", "[시작]으로 한 번 만들면 여기에 표가 나옵니다."]]):
            tag = "sum" if row[0].startswith(("남은", "결과")) else "odd" if n % 2 else ""
            self.len_tree.insert("", "end", values=row, tags=(tag,))
        font = tkfont.nametofont("TkDefaultFont")     # 긴 글이 잘리지 않게 칸을 내용에 맞춤(넘치면 가로 스크롤)
        for n, (c, base) in enumerate((("a", 230), ("b", 80), ("c", 90), ("d", 420))):
            longest = max((font.measure(i18n.tr(str(r[n]))) for r in rows if len(r) > n), default=0)   # 보이는 번역문의 길이로
            self.len_tree.column(c, width=max(dp(base), longest + dp(16)))

    def start_log(self):
        keep = {k: v for k, v in self.loaded.items() if k not in ("gui", "per_file", "seg_owner", "labels")}
        self.log_path = new_log("run", f"설정: {json.dumps(keep, ensure_ascii=False)}\n")

    def report_callback_exception(self, exc, val, tb):     # 화면 쪽 오류도 파일로 남김
        path = new_log("error", "".join(traceback.format_exception(exc, val, tb)))
        if not self.error_open:                            # 알림 창이 겹겹이 뜨지 않게
            self.error_open = True
            messagebox.showerror("오류", f"{val}\n\n자세한 내용: {path or '기록하지 못했습니다.'}")
            self.error_open = False

    def out_dir(self):
        return os.path.abspath(self.out.get() or os.path.join(os.path.dirname(self.base), "out"))

    def clean_storage(self):
        extras.cleanup_dialog(self, self.out_dir())

    def make_report(self):
        extras.report_dialog(self, self.out_dir(), VERSION, LOG_DIR)

    def play_result(self):              # 보고 있는 항목의 결과, 없으면 마지막으로 만든 결과를 기본 재생기로 엶
        job = self.job(self.view)
        path = (job or {}).get("file") or self.last_file
        if not path:
            return messagebox.showwarning("알림", "아직 만든 결과가 없습니다.")
        if not os.path.isfile(path):
            return messagebox.showwarning("알림", f"결과 파일을 찾을 수 없습니다: {path}")
        self.silence()
        self.open_path(path)

    def open_logs(self):
        os.makedirs(LOG_DIR, exist_ok=True)
        self.open_path(LOG_DIR)

    def open_doc(self, name):
        path = os.path.join(os.path.dirname(self.base), name)     # 안내 문서는 app 의 바깥에 있음
        if os.path.exists(path):
            self.open_path(path)
        else:
            messagebox.showwarning("알림", f"{name} 파일이 없습니다.")

    def open_out(self):
        out = os.path.abspath(self.out.get() or os.path.join(os.path.dirname(self.base), "out"))
        os.makedirs(out, exist_ok=True)
        self.open_path(out)

    def open_audio(self):
        audio = os.path.join(os.path.abspath(self.out.get() or os.path.join(os.path.dirname(self.base), "out")), "audio")
        os.makedirs(audio, exist_ok=True)
        self.open_path(audio)

    def open_path(self, out):
        if sys.platform.startswith("win"):
            os.startfile(out)
        else:
            subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", out])


if __name__ == "__main__":
    try:
        i18n.load(); i18n.install()
        if already_running():
            tell_running()
        else:
            here = os.path.dirname(os.path.abspath(__file__))     # 예전 한글 파일·폴더 이름을 옮김
            migrate.run(here); migrate.output(os.path.join(os.path.dirname(here), "out"))
            app = App()
            root = os.path.dirname(here)
            if app.auto_update.get() and not os.path.exists(os.path.join(root, ".git")):   # 개발 폴더는 덮어쓰지 않음
                app.after(1500, app.check_update)
            app.mainloop()
            if app.restart:
                start_again(root)
    except Exception:                  # pythonw 로 켜면 창 없이 꺼지므로 파일과 알림으로 남김
        path = new_log("error", traceback.format_exc())
        try:
            messagebox.showerror("오류", f"프로그램을 시작하지 못했습니다.\n자세한 내용: {path}")
        except tk.TclError:
            pass
        raise
