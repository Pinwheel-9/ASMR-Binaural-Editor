ASMR Binaural Editor
====================
왼쪽 귀 장면과 오른쪽 귀 장면을 겹쳐 '양쪽 귀 동시' 바이노럴 음원을 만드는 윈도우 프로그램입니다.
(English is below.)

지원 언어(화면): 한국어 · English · 日本語 · 简体中文

■ 저작권과 라이선스
- 저작권은 제작자에게 있습니다.
- 비상업적 목적이면 누구나 무료로 자유롭게 사용·수정·재배포할 수 있습니다.
- 상업적 이용은 할 수 없습니다. (판매, 유료 서비스, 수익 목적의 작업 등)
- 정확한 조건은 LICENSE.txt (PolyForm Noncommercial 1.0.0) 원문을 따릅니다.
- 함께 쓰는 다른 구성요소는 각자의 라이선스를 따릅니다.

■ 필요한 것
- 윈도우 10(1803) 이상 64비트
- 처음 실행할 때 인터넷 연결 (파이썬, ffmpeg, 모델을 프로그램 폴더에 자동으로 받습니다)

■ 입력과 출력 형식
- 입력(음성): m4a, mp3, aac, ogg, opus, wav, flac, mka, wma
- 입력(영상, 소리만 사용): mp4, mkv, webm, ts, mov, flv
- 출력(음성): ogg(기본), m4a, mp3, aac, opus, wav, flac

■ 자동으로 받는 것 (이미 있으면 그것을 쓰고, 없는 것만 받습니다)
- 파이썬 3.12 (약 36MB)
  PC의 파이썬이 3.9 이상 64비트이고 tkinter, numpy, sherpa-onnx를 모두 갖췄으면 그것을 씁니다.
  아니면 프로그램 전용 파이썬을 받습니다.
- ffmpeg 7.1.1 (약 90MB)
  저장해 둔 위치, 프로그램의 app\ffmpeg\bin, PC의 PATH, C:\ffmpeg\bin, C:\Program Files\ffmpeg\bin
  순서로 찾아 있으면 씁니다. 받지 못하면 ffmpeg.exe를 직접 고릅니다.
- 음성 인식, 소리 분류 모델 (약 210MB, 설치 후 280MB)
  프로그램의 app\models 폴더에 있으면 다시 받지 않습니다. 다른 위치의 모델은 찾지 않습니다.
- 파이썬 패키지 numpy, sherpa-onnx, tkinterdnd2 (수십 MB)
  사용하는 파이썬에 이미 있으면 그 버전을 씁니다. 없는 것은 그 파이썬에 설치합니다.
- 학습 기능을 처음 쓸 때 scikit-learn, SciPy가 없으면 추가로 받습니다.

■ 사용하는 프로그램
- Python (PSF)                        프로그램 실행
- ffmpeg, gyan.dev 빌드 (GPL v3)      음원·영상 읽기, 결과 저장
- sherpa-onnx (Apache 2.0)            인식 모델 실행
- SenseVoice-Small (FunASR 1.1)       말소리 인식
- CED-Mini (Apache 2.0)               소리 종류 분류
- NumPy (BSD)                         소리 데이터 계산
- tkinterdnd2 (MIT)                   파일 끌어다 놓기
- scikit-learn, SciPy (BSD)           학습 기능
- NVIDIA CUDA 라이브러리 (NVIDIA)     GPU 분석 (선택)

■ 시작하기
1. 압축을 풉니다. 한글이 없는 경로를 권장합니다. (예: C:\ASMR Binaural Editor)
2. "ASMR Binaural Editor.bat" 을 두 번 누릅니다.
3. [파일 추가] 로 음원이나 영상을 대기열에 넣습니다.
4. 먼저 [미리듣기] 로 [시작] 해서 확인한 뒤, [전체] 를 골라 [시작] 합니다.
5. [검토] 탭에서 넣고 뺄 곳을 확인해 바꾸고 다시 [시작] 합니다.
결과는 저장할 폴더 안의 audio 폴더에 저장됩니다.

■ 문서
- docs\USAGE.ko.txt      사용법
- docs\TRAINING.txt      내 음원으로 판정 학습시키기
- LICENSE.txt       라이선스 원문
- docs\THIRD_PARTY_NOTICES.txt  함께 쓰는 다른 구성요소

■ 주의 사항
- 권리가 있는 음원만 사용하세요. 구매한 작품을 편집한 결과물을 남에게 주거나 올리면
  저작권 침해가 될 수 있습니다.
- 자동 판정은 틀릴 수 있습니다. 잠들 때 듣기 전에 [검토] 탭과 결과를 확인하고, 작은 음량으로 시작하세요.
- 원본 파일은 따로 보관하세요. 작업 중에는 원본을 옮기지 마세요.
- 긴 음원은 저장 공간이나 램을 많이 씁니다. 압축 파일(m4a 등)도 풀어서 쓰므로 길이에 따라 정해집니다(추정).
  하드 방식(기본): 1시간당 임시 파일 약 5GB, 램은 1시간 약 1.5GB
  램 방식: 1시간당 램 약 3.5GB(+기본 1GB), 임시 파일 약 1.4GB
  [설정] > [램·저장 공간] 에서 방식과 임시 파일 위치를 고릅니다.
- app\logs 폴더의 기록에는 내 PC의 폴더 경로와 파일 이름이 들어 있습니다. 보내기 전에 확인하세요.
- 보증 없이 제공되며, 사용으로 생긴 문제의 책임은 사용자에게 있습니다.

■ 업데이트
- 켤 때 새 버전이 있으면 업데이트할지 묻습니다. [설정] 메뉴에서 켜고 끌 수 있고, [도움말] 메뉴에서 직접 확인할 수도 있습니다.
- 이름에 'update' 가 붙은 압축 파일의 내용을 기존 폴더에 덮어씁니다. 설정·대기열·프리셋·학습 결과가 남습니다.
- 전체 압축 파일로 덮어쓰면 설정과 학습 결과가 처음 상태가 됩니다.


----------------------------------------------------------------------
English
----------------------------------------------------------------------
A Windows tool that overlaps left-ear and right-ear ASMR scenes into one binaural track.
UI languages: Korean, English, Japanese, Simplified Chinese.

Copyright belongs to the author. Anyone may use, modify and share it free of charge for
noncommercial purposes. Commercial use is not permitted. See LICENSE.txt.

Requirements: Windows 10 (1803) or later, 64-bit. Internet connection on first run.

Formats
- Audio input: m4a, mp3, aac, ogg, opus, wav, flac, mka, wma
- Video input (only the audio is used): mp4, mkv, webm, ts, mov, flv
- Audio output: ogg (default), m4a, mp3, aac, opus, wav, flac

Downloads (anything you already have is used; only missing items are downloaded)
- Python 3.12, about 36 MB. Your own Python is used if it is 3.9 or later, 64-bit, and already
  has tkinter, numpy and sherpa-onnx. Otherwise a private copy is downloaded.
- ffmpeg 7.1.1, about 90 MB. Looked for in the saved location, the program's app\ffmpeg\bin, PATH,
  C:\ffmpeg\bin and C:\Program Files\ffmpeg\bin. If the download fails, you choose ffmpeg.exe.
- Speech and audio classification models, about 210 MB (280 MB on disk). Not downloaded again if
  they are in the program's app\models folder. Other locations are not searched.
- Python packages numpy, sherpa-onnx, tkinterdnd2. Installed versions are kept; missing ones are
  installed into the Python being used.
- The first use of training also downloads scikit-learn and SciPy if missing.

Programs used
Python (PSF), ffmpeg gyan.dev build (GPL v3), sherpa-onnx (Apache 2.0),
SenseVoice-Small (FunASR Model License 1.1), CED-Mini (Apache 2.0), NumPy (BSD),
tkinterdnd2 (MIT), scikit-learn and SciPy (BSD), NVIDIA CUDA libraries (optional, GPU only)

Start: extract, double-click "ASMR Binaural Editor.bat", add files, make a preview, then render all.
Check the [Review] tab and render again. Results are saved in the "audio" folder of the output folder.
Manual: docs\USAGE.txt

Cautions: use only audio you have the rights to, and do not redistribute edited versions of works you
bought. Automatic judgement can be wrong, so check the result before listening at night.
Long audio needs a lot of disk space or RAM (estimates, based on duration, not file size).
HDD/SSD mode (default): about 5 GB of temporary files per hour, about 1.5 GB of RAM for one hour.
RAM mode: about 1 GB plus 3.5 GB of RAM per hour, about 1.4 GB of temporary files per hour.
Choose in Settings > RAM and storage. Log files contain folder paths and file names.
Provided without warranty.
