"""1.8 이하의 한글 파일·폴더 이름을 영어 이름으로 옮김. 이미 옮겼으면 아무 일도 하지 않음."""
import os

# (옛 이름, 새 이름). 배포본에 든 새 파일보다 옛 것(사용자의 학습 결과)이 우선
MOVES = [('정답지.csv', 'answers.csv'), ('작업기록/data', 'training/data'), ('작업기록/names.json', 'training/names.json'),
         ('작업기록/학습기록.txt', 'training/training_log.txt'), ('작업기록/학습음원', 'training/training_audio'),
         ('작업기록/백업', 'training/backup'), ('학습', 'learning')]
OUT_MOVES = [('음성', 'audio'), ('_분석캐시', '_cache'), ('_듣기', '_preview'), ('_대기열', '_queue')]


def _move(old, new, failed):
    if os.path.isdir(old):
        if not os.path.exists(new):
            os.makedirs(os.path.dirname(new), exist_ok=True)
            try:
                os.replace(old, new)
                return
            except OSError:            # 윈도우: 탐색기 등이 폴더를 잡고 있으면 통째로는 못 옮김 → 하나씩
                pass
        os.makedirs(new, exist_ok=True)
        for name in os.listdir(old):
            _move(os.path.join(old, name), os.path.join(new, name), failed)
        try:
            os.rmdir(old)
        except OSError:                # 빈 폴더가 남아도 지장 없음
            pass
    else:
        try:
            os.makedirs(os.path.dirname(new), exist_ok=True)
            os.replace(old, new)
        except OSError as e:
            failed.append(e)


def run(base, moves=MOVES):
    for old, new in moves:
        old, new = os.path.join(base, old), os.path.join(base, new)
        if os.path.exists(old):
            failed = []
            try:
                _move(old, new, failed)
            except OSError as e:
                failed.append(e)
            if failed:                 # 다른 프로그램이 쓰는 중이면 다음에 켤 때 다시
                print(f'{len(failed)} file(s) still in use, will retry next time: {old} ({failed[0]})')


def output(folder):
    """결과 폴더 (설정에서 다른 곳을 고른 경우 포함)"""
    run(folder, OUT_MOVES)
