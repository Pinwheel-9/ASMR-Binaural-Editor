<div align="center">

# ASMR Binaural Editor

왼쪽 귀 장면과 오른쪽 귀 장면을 겹쳐, 양쪽에서 동시에 들리는 음원을 만드는 윈도우 프로그램입니다<br>
A Windows program that layers left-ear and right-ear ASMR scenes so both ears are heard at once.

Languages: 한국어 · English · 日本語 · 中文

[한국어](#korean) | [English](#english)

[다운로드 / Download](https://github.com/Pinwheel-9/ASMR-Binaural-Editor/releases/latest)<br>

</div>

<a id="korean"></a>

## 개요

이 프로그램은 **미미나메(귀 핥기) ASMR**을 비롯해 좌우 귀의 장면이 번갈아 녹음된 스테레오 ASMR 음원을 자동으로 분석하고 편집한 뒤, 원하는 형식으로 인코딩하기 위해 제작되었습니다.

스테레오 채널을 분석하여 왼쪽과 오른쪽 귀의 장면을 구분하고, 이를 하나의 타임라인으로 재구성합니다.

말소리나 음악 등의 구간을 자동으로 감지할 수 있으며, 파형 검수 화면에서 결과를 미리 듣고 구간을 직접 수정할 수도 있습니다.

> [!NOTE]
> **주요 용도:** 좌우 귀의 소리가 번갈아 녹음된 스테레오 ASMR 음원을 자동으로 분석·편집한 뒤 원하는 형식으로 인코딩합니다.<br>
> KU100이나 3Dio와 같은 특정 장비로 녹음한 음원에 한정되지 않습니다. 녹음 장비와 관계없이 좌우 구분이 가능한 스테레오 음원 파일이라면 사용할 수 있습니다.<br>
> 일반적인 3D 공간음향 렌더러나 모노 음원을 바이노럴 음원으로 변환하는 프로그램은 아닙니다.

- **로컬 처리:** 음원 분석과 편집은 PC 안에서 수행하며 원본 음원은 서버로 업로드하지 않습니다.
- **인터넷 연결:** 최초 실행에 필요한 구성 요소 다운로드와 업데이트 확인에는 인터넷 연결이 필요합니다.
- **개발 보조:** 개발 과정에서 Claude(Anthropic)를 활용했습니다.

![검토 화면](docs/images/review.png)

화면 속 음원은 설명용으로 합성한 시험 소리입니다.

## 할 수 있는 것

- 왼쪽 장면과 오른쪽 장면 겹치기
- 겹치지 않고 원본의 좌우 소리를 그대로 둔 채 지울 부분만 빼기(음원 하나)
- 소리가 한쪽 귀에서 중앙을 지나 반대쪽 귀로 움직이는 뇌 핥기(脳舐め) 효과
- [프리셋](#preset-ko), [상황별 저장 형식](#format-ko), [램·저장 공간](#ram-ko), [학습 사용법](#train-ko) 안내는 아래에 있습니다
- 말소리, 음악, 중앙에서 나는 소리 자동 제거
- 파형을 보고 들으면서 구간 넣고 빼기
- 프리셋 11종(자연스럽게, 원본 템포, 수면, 뇌 핥기 등)과 직접 만든 프리셋
- 여러 음원을 대기열에 넣고 음원마다 따로 설정
- 좌우에 서로 다른 파일 지정, 좌우 바꾸기, 모자란 쪽을 다시 써서 채우기
- 판정이 마음에 들지 않을 때 내 음원으로 학습
- 음원의 말을 txt, srt 파일로 받아쓰기
- 파일 이어 붙이기(다시 압축하지 않는 빠른 방식, 음량 맞춰 붙이기 포함)
- 만든 결과 바로 듣기, 저장 공간 정리, 오류 보고 묶음 만들기
- 긴 작업 데이터를 램과 하드 중 어디에 둘지, 임시 파일을 어느 드라이브에 만들지 선택

말소리 인식은 일본어, 한국어, 영어, 중국어를 따로 설정하지 않고 처리합니다. 화면 언어는 Windows 언어를 따르며 `설정 > 언어`에서 바꿀 수 있습니다. 지원하지 않는 언어 환경에서는 영어로 나옵니다.

<a id="preset-ko"></a>

## 프리셋

| 프리셋 | 특징 |
|---|---|
| 자연스럽게 | 기본 균형 |
| 원래 순서 그대로 | 각 귀의 장면을 녹음 순서대로 겹침 |
| 좌우 균형 우선 | 양쪽 귀에 비슷한 소리가 나오게 맞춤 |
| 원본 템포 | 말·노래·중앙 소리만 지우고 미미나메와 바람을 녹음 순서대로 이어 붙임(잘린 자리에만 짧은 틈) |
| 수면 | 부드럽고 느린 핥기 위주, 작은 음량 |
| 깊은 수면 | 아주 작은 음량, 미미후 없음 |
| 일정하게 | 빠르기와 또렷함이 중간인 소리 위주, 미미후 없음 |
| 자극 강하게 | 빠르고 또렷하고 밝은 소리 위주, 큰 음량, 미미후 없음 |
| 미미후 많이 | 바람 사이 간격이 짧음 |
| 단일 음성 잡음 제거 | 겹치지 않고 원본 좌우 소리와 순서를 유지하며 말·노래·중앙 소리·무음을 삭제(음원 하나 전용) |
| 뇌 핥기 | 원본 순서로 이어 붙이고 소리가 양쪽 귀를 계속 왕복 |

- **원본 템포:** 기존 방식의 결과가 빠르게 느껴질 때 고르세요. 음원 하나와 좌우 CV 모두 됩니다. 작은 소리와 숨은 남기고, 아무 소리도 없는 곳만 최대 5초로 줄입니다(시간은 변경 가능). 좌우 CV의 분량이 달라도 긴 쪽을 자르지 않습니다. 음원 하나일 때는 잘라낸 자리에 1초 틈을 두고(시간 변경 가능), 10초 이하의 짧은 핥기는 버리며(바람은 남김), 최소 장면 길이를 넣으면 그보다 짧은 반대쪽 전환은 좌우를 뒤집어 옆 장면에 합칩니다.
- **뇌 핥기:** `뇌 핥기` 탭에서 이동 시간, 귀에 머무는 시간, 움직이는 폭과 횟수를 바꿀 수 있습니다. 다른 방식의 결과에도 켤 수 있습니다.

## 어떤 음원에 맞나

- 왼쪽과 오른쪽 장면이 번갈아 나오는 바이노럴(더미헤드) 녹음용입니다.
- 한쪽 귀만 있는 녹음은 겹칠 수 없습니다. 이때는 `좌우 CV를 따로 고르기`로 파일 두 개를 지정하거나, 겹치지 않는 `단일 음성 잡음 제거` 프리셋을 쓰세요.
- 좌우를 겹치는 방식은 결과가 원본보다 짧아지며, 보통 절반 이하입니다. 음원 하나를 겹치지 않고 쓰는 방식(`원본 템포`, `단일 음성 잡음 제거`, `뇌 핥기`)은 주로 지운 만큼 짧아집니다. 어디가 빠졌는지는 `길이 내역` 탭에서 볼 수 있습니다.
- 이어폰이나 헤드폰으로 듣는 것을 전제로 합니다.

| 구분 | 형식 |
|---|---|
| 입력 (음성) | m4a, mp3, aac, ogg, opus, wav, flac, mka, wma |
| 입력 (영상, 소리만 사용) | mp4, mkv, webm, ts, mov, flv |
| 출력 (음성) | ogg(기본), m4a, mp3, aac, opus, wav, flac |

## 화면

길이 내역: 단계마다 얼마나 빠졌는지 보여 줍니다.

![길이 내역](docs/images/length.png)

장면 지도: 파랑은 왼쪽 귀, 주황은 오른쪽 귀, 회색은 지운 부분입니다.

![장면 지도](docs/images/scene-map.png)

설정 화면

![설정 화면](docs/images/settings.png)

## 설치

설치 프로그램은 없습니다. 압축을 풀고 bat 파일을 실행하면 됩니다.

1. [최신 릴리스](../../releases/latest)에서 `ASMR-Binaural-Editor-최신버전.zip`을 받습니다. `Source code`와 `update`가 붙은 파일은 처음 설치용이 아닙니다.
2. 압축을 풉니다. 한글이 없는 경로를 권장합니다. (예: `C:\ASMR Binaural Editor`)
3. `ASMR Binaural Editor.bat`을 두 번 누릅니다.
4. 처음 실행할 때는 필요한 파일을 받습니다. 끝날 때까지 검은 창을 닫지 마세요.
5. 프로그램 창이 뜨면 끝입니다. 다음부터도 같은 파일로 실행합니다.

### 자동으로 받는 것

처음 실행할 때 필요한 것을 먼저 찾아보고, **이미 있으면 그것을 그대로 쓰며** 없는 것만 받습니다. 받은 파일은 프로그램 폴더에 저장됩니다.

| 항목 | 크기(약) | 이미 있을 때 |
|---|---|---|
| 파이썬 3.12 | 36MB | PC의 파이썬이 3.9 이상 64비트이고 tkinter, numpy, sherpa-onnx를 모두 갖췄으면 그것을 씁니다. 하나라도 없으면 프로그램 전용 파이썬을 받습니다. |
| ffmpeg 7.1.1 | 90MB | 이전에 저장한 위치, 프로그램의 `app\ffmpeg\bin`, PC의 PATH, `C:\ffmpeg\bin`, `C:\Program Files\ffmpeg\bin` 순서로 찾아 있으면 씁니다. |
| 음성 인식, 소리 분류 모델 | 210MB (설치 후 280MB) | 프로그램의 `app\models` 폴더에 있으면 다시 받지 않습니다. 다른 위치의 모델은 찾지 않습니다. |
| 파이썬 패키지 (numpy, sherpa-onnx, tkinterdnd2) | 수십 MB | 사용하는 파이썬에 설치돼 있으면 그 버전을 그대로 씁니다. |

- PC의 파이썬을 쓰는 경우, 없는 패키지(드래그 앤 드롭용 tkinterdnd2 등)는 그 파이썬에 설치됩니다.
- `학습` 기능을 처음 쓸 때 scikit-learn과 SciPy가 없으면 추가로 받습니다.
- ffmpeg를 받지 못하면 PC의 `ffmpeg.exe`를 직접 고르는 창이 열립니다.
- 직접 설치한 ffmpeg에 해당 인코더(libvorbis, libmp3lame, libopus 등)가 없으면 그 형식으로는 저장할 수 없습니다.

### 사용하는 프로그램

| 이름 | 용도 | 라이선스 |
|---|---|---|
| [Python](https://www.python.org/) | 프로그램 실행 | PSF |
| [ffmpeg](https://ffmpeg.org/) (gyan.dev essentials 빌드) | 음원·영상 읽기, 결과 저장 | GPL v3 |
| [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) | 인식 모델 실행 | Apache 2.0 |
| [SenseVoice-Small](https://github.com/FunAudioLLM/SenseVoice) | 말소리 인식 | FunASR Model License 1.1 |
| [CED-Mini](https://github.com/RicherMans/CED) | 소리 종류 분류 | Apache 2.0 |
| [NumPy](https://numpy.org/) | 소리 데이터 계산 | BSD |
| [tkinterdnd2](https://github.com/Eliav2/tkinterdnd2) | 파일 끌어다 놓기 | MIT |
| [scikit-learn](https://scikit-learn.org/), [SciPy](https://scipy.org/) | 학습 기능 | BSD |
| NVIDIA CUDA 라이브러리 | GPU 분석 (선택) | NVIDIA |

- Windows의 PC 보호 창이 뜨면, 이 저장소의 Releases에서 받은 파일이 맞는지 확인한 뒤 `추가 정보 > 실행`을 누릅니다.
- NVIDIA GPU를 쓰려면 프로그램을 닫고 `Install_GPU.bat`을 한 번 실행합니다. 몇 GB를 더 받습니다.
- 1.0.1 이상은 프로그램을 켤 때 새 버전이 있으면 업데이트할지 묻습니다. 직접 업데이트할 때는 `update`가 붙은 파일로만 하세요. 자세한 방법은 [주의 사항](#주의-사항)에 있습니다.
- 삭제는 프로그램 폴더를 지우면 됩니다. 결과 음원이 있는 `out` 폴더는 먼저 옮겨 두세요.

## 사용법

1. `파일 추가`로 음원이나 영상을 넣습니다.
2. `미리듣기`로 먼저 만들어 확인하고, 괜찮으면 `전체`를 골라 `시작`합니다. 만든 음원은 `결과 듣기`로 바로 들을 수 있습니다.
3. 고칠 부분은 `검토` 탭에서 바꾸고 다시 `시작`합니다.

자세한 내용은 [USAGE.ko.txt](docs/USAGE.ko.txt)에 있습니다.

| 항목 | 내용 |
|---|---|
| 운영체제 | Windows 10 (1803) 이상, 64비트 |
| 인터넷 | 처음 실행할 때 필요 |
| 메모리, 저장 공간 | 아래 [램과 저장 공간](#ram-ko) 참고 |
| GPU | 없어도 됨, [NVIDIA 지원](#gpu-ko) |

<a id="format-ko"></a>

### 상황별 권장 저장 형식

`저장 형식`과 `비트레이트`는 프로그램 화면 위쪽에서 고릅니다.

| 상황 | 저장 형식 | 비트레이트 | 결과 1시간당 용량(약) |
|---|---|---|---|
| 평소 듣기, 용량 아끼기 | opus | 192 | 86MB |
| 여러 기기에서 재생 (아이폰, 차량 등) | m4a | 192 또는 256 | 86~115MB |
| 원본 비트레이트에 맞추기 | opus 또는 m4a | 원본과 같게 | 원본에 따라 다름 |
| 나중에 다시 편집 | wav | 해당 없음 | 690MB |

- 겹치면서 다시 압축하므로 손실 압축 형식(opus, m4a, ogg 등)은 원본과 완전히 같지는 않습니다. 비트레이트를 원본보다 높여도 음질이 좋아지지 않습니다.
- `원본과 같게`는 입력 파일 가운데 **가장 높은** 비트레이트를 따릅니다. M4A와 WAV를 섞으면 320kbps(ogg는 500kbps)가 되기 쉬우니, 용량을 줄이려면 192를 직접 고르세요.
- 기본값은 ogg입니다. 일부 기기와 앱에서는 ogg, opus가 재생되지 않을 수 있습니다.
- flac은 24비트로 저장되어 wav(16비트)보다 작지 않을 수 있습니다.
- 인코딩 속도는 wav, flac이 가장 빠릅니다. 다만 전체 작업 시간은 대부분 분석이 차지합니다.

<a id="gpu-ko"></a>

### GPU (NVIDIA)

GPU는 없어도 됩니다. AMD, Intel 그래픽카드에서는 CPU로 분석합니다.

- NVIDIA GPU를 쓰려면 프로그램을 닫고 `Install_GPU.bat`을 한 번 실행합니다.
- `설정 > 분석·GPU`의 `GPU로 분석하기 (NVIDIA만)`로 켜고 끕니다. 바꾸면 다시 분석합니다.
- GPU를 쓸 수 없는 상태면 CPU로 분석합니다.
- 음성 인식은 GPU에서 CPU와 다른 모델을 쓰므로, 실제 녹음에서는 말 제거 결과가 CPU와 조금 다를 수 있습니다.
- 핥기 판정에 쓰는 소리 분류는 GPU를 켜도 CPU에서 같은 모델로 실행합니다.

<a id="ram-ko"></a>

### 램과 저장 공간

**긴 음원은 저장 공간이나 램을 많이 씁니다.** m4a, mp3 같은 압축 파일은 용량이 작아도 작업할 때 풀어서 쓰기 때문에, 사용량은 파일 용량이 아니라 **길이**로 정해집니다.

`설정 > 램·저장 공간`에서 고릅니다.

| 원본 길이 | 하드·SSD 방식 (기본): 램 / 임시 파일 | 램 방식: 램 / 임시 파일 |
|---|---|---|
| 1시간 | 약 1.5GB / 5GB | 약 4.5GB / 1.4GB |
| 2시간 | 약 2GB / 10GB | 약 8GB / 2.8GB |
| 4시간 | 약 3GB / 20GB | 약 15GB / 5.6GB |

- 여유를 둔 추정값입니다. 완성 파일 공간은 따로 필요합니다(1시간당 ogg·m4a 약 0.15GB, wav 약 0.7GB).
- 임시 파일은 기본적으로 저장할 폴더 안에 만듭니다. C 드라이브가 좁으면 다른 드라이브를 고를 수 있습니다. 고른 곳에는 `ASMR_temp` 폴더가 생깁니다.
- `시작`을 누르면 진행 상황 탭에 예상 사용량이 나오고, 모자라 보이면 경고 창이 뜹니다. 그대로 진행할 수도 있습니다.
- 여러 음원을 대기열에 넣으면 램과 임시 파일은 가장 긴 항목을 기준으로 봅니다.
- 하드·SSD 방식에서는 작업 관리자의 메모리 사용량이 캐시 때문에 높게 보일 수 있습니다.
- 임시 파일을 많이 쓰고 지우므로 HDD보다 SSD가 빠릅니다.

#### 어느 쪽을 고를까

![램·저장 공간 설정](docs/images/storage.png)

| 상황 | 선택 |
|---|---|
| 잘 모르겠음 | 하드·SSD (기본) |
| 램이 16GB 이하이고 음원이 김 | 하드·SSD |
| 램은 넉넉한데 저장 공간이 좁음 | 램 |
| C 드라이브만 좁음 | 임시 파일 저장 위치를 다른 드라이브로 변경 |

<a id="train-ko"></a>

## 학습 사용법

자동 판정이 마음에 들지 않을 때, 짧은 구간을 직접 듣고 답해서 내 음원에 맞게 가르치는 기능입니다. 먼저 `시작`을 한 번 눌러 모델을 받아 두세요. 처음 학습할 때는 필요한 파이썬 패키지를 더 받습니다(인터넷 필요).

| 방법 | 언제 | 여는 곳 |
|---|---|---|
| 검토 전 학습 | 새 음원을 만들기 전에 먼저 가르칠 때 | 대기열에서 항목을 고르고 왼쪽 아래 `검토 전 학습` |
| 검토 후 학습 | 만들어 본 결과의 판정을 고칠 때 | `검토` 탭의 `학습` 버튼 |

두 방법 모두 `학습` 메뉴에서도 열 수 있습니다.

### 검토 전 학습

1. 대기열에서 음원을 고르고 `검토 전 학습`을 누릅니다.
2. 물어볼 문항 수를 정합니다(5~100, 기본 30).
3. 분석이 끝나면 학습 창이 열립니다. 도중에 닫아도 다음에 이어서 답할 수 있습니다.

### 검토 후 학습

1. `시작`으로 결과를 만든 뒤 `검토` 탭을 엽니다.
2. 틀린 행은 판정을 바꾸고, 가르치고 싶은 행은 골라 둡니다.
3. `학습`을 누릅니다. 바꾼 판정, 고른 행, 프로그램이 애매해하는 곳이 문항으로 담깁니다. 이미 확신하거나 배운 곳도 확인용으로 섞입니다.

### 학습 창에서 답하기

![학습 창](docs/images/learn.png)

- 왼쪽 목록에서 문항을 고릅니다. 한 문항은 6초입니다.
- 파형의 위는 왼쪽 귀, 아래는 오른쪽 귀입니다. 파형을 누르면 그 위치부터 재생합니다.
- 들리는 소리에 맞는 단추를 누르거나 숫자 키를 누릅니다.
- 미미나메가 들어간 답(1, 2, 4번)은 어느 쪽 귀인지도 고를 수 있습니다. 좌우 CV를 따로 지정한 항목의 검토 후 학습에서는 묻지 않습니다.

| 키 | 답 | 결과 |
|---|---|---|
| 1 | 손+미미나메 | 살림 |
| 2 | 미미나메만 | 살림 |
| 3 | 귀 맞춤 키스 | 살림 |
| 4 | 복수 사운드 | 살림 |
| 5 | 미미후 | 바람 |
| 6 | 손만 | 지움 |
| 7 | 뇌 핥기·키스 | 지움 |
| 8 | 말소리 | 지움 |
| 9 | 귀 만지기+말 | 지움 |
| 0 | 복수 사운드 | 지움 |
| - | 모르겠음 (건너뜀) | 배우지 않음 |

`복수 사운드`는 핥는 소리 사이에 아주 작고 짧은 속삭임 같은 다른 소리가 섞인 구간입니다.

`스페이스`는 재생/일시정지, `←` `→`는 이전/다음 문항입니다.

### 반영하고 되돌리기

1. `학습 반영`을 누르고 진행 상황 탭에 완료가 뜰 때까지 기다립니다.
2. `반영 뒤 바로 다시 만들기`가 켜져 있으면(기본) 대기열에 있는 해당 음원을 다시 만듭니다.
3. 답한 음원에는 `남길 소리` 탭의 `학습한 자료를 바탕으로 판단하기`가 자동으로 켜집니다. 다른 음원에도 적용하려면 이 항목을 켜세요.

- `정확도 검사까지`를 켜면 몇 분 더 걸립니다.
- 되돌리려면 `학습 > 마지막 학습 되돌리기`를 누릅니다.
- 학습해도 나아지지 않으면 `tools\Learn3_Request_Analysis.bat`으로 분석용 zip을 만들 수 있습니다. 음원 조각과 파일 이름이 들어 있으니 공개 게시판에는 올리지 마세요.
- 업데이트할 때 학습 결과를 지키려면 [주의 사항](#주의-사항)의 방법을 따르세요.

## 자주 묻는 질문

**결과 파일은 어디에 있나요?**<br>
저장할 폴더 안의 `audio` 폴더에 있습니다. `음성 폴더 열기`를 누르면 바로 열립니다.

**원본 파일이 바뀌나요?**<br>
아니요. 원본은 읽기만 하고 결과는 새 파일로 저장합니다.

**내 음원이 인터넷으로 전송되나요?**<br>
분석과 편집은 PC 안에서 합니다. 인터넷은 필요한 파일을 받고 새 버전을 확인할 때 씁니다.

**처음 분석이 오래 걸려요.**<br>
첫 분석은 원래 느립니다. 분석 결과를 저장해 두고 다음에 다시 씁니다.

**결과의 템포가 빨라서 듣기 힘들어요.**<br>
`원본 템포` 프리셋을 써 보세요. 녹음 순서대로 이어 붙이고, 원본의 크기 변화를 그대로 둡니다.

**저장 공간을 비우고 싶어요.**<br>
`파일 > 저장 공간 정리`에서 분석 기록, 듣기 조각, 중단된 작업의 임시 파일을 지울 수 있습니다. 원본, 완성한 음성, 설정과 학습 결과는 지우지 않습니다.

**남겨야 할 소리가 지워졌어요.**<br>
`검토` 탭에서 그 구간을 포함으로 바꾸고 다시 `시작`하세요. 자주 그러면 `학습` 메뉴를 써 보세요.

**프로그램 창이 안 떠요.**<br>
`app\logs` 폴더에서 `error_`로 시작하는 파일을 확인하세요. 파일을 받다가 끊긴 경우에는 bat 파일을 다시 실행하면 됩니다.

**버그는 어디에 알리나요?**<br>
[Issues](../../issues)에 Windows 버전, 프로그램 버전, 어떤 작업을 했는지 적어 주세요. 로그를 첨부할 때는 파일 이름과 폴더 경로를 먼저 확인하고, 음원 파일은 올리지 마세요. `파일 > 오류 보고 묶음 만들기`를 쓰면 최근 로그와 실행 기록이 zip 하나로 묶입니다. 음원은 들어가지 않고 사용자 폴더 이름은 가려지지만, 음원 파일 이름은 그대로 남습니다.

## 주의 사항

> [!IMPORTANT]
> **직접 업데이트할 때는 반드시 `update`가 붙은 파일을 쓰세요.** 전체 압축 파일로 덮어쓰면 **학습한 결과가 사라지고** 설정도 처음 상태가 됩니다.
>
> 1. 프로그램을 닫습니다.
> 2. `ASMR-Binaural-Editor-최신버전-update.zip`의 압축을 풉니다.
> 3. 안에 있는 `ASMR Binaural Editor` 폴더의 **내용물**을 복사해 기존 프로그램 폴더에 붙여넣고, `덮어쓰기`를 선택합니다.
>
> 기존 폴더를 지우고 새로 풀어도 학습한 결과가 사라집니다.

- 권리가 있는 음원만 사용하세요. 구매한 작품을 편집해서 배포하면 저작권 침해가 될 수 있습니다.
- 자동 판정은 틀릴 수 있습니다. 잠들기 전에 들을 때는 결과를 먼저 확인하고, 작은 음량으로 시작하세요.
- 말 제거 규칙은 주로 일본어 음원으로 맞췄습니다. 다른 언어는 `검토` 탭에서 확인해 주세요.
- 원본은 따로 보관하고, 작업 중에는 옮기지 마세요.
- 로그와 학습 분석용 zip에는 파일 이름, 폴더 경로, 음원 조각이 들어갈 수 있습니다.
- 보증 없이 제공되며, 사용 중 생긴 문제의 책임은 사용자에게 있습니다.

## 라이선스
> [!IMPORTANT]
> **라이선스 및 저작권**<br>
> 현재 공개 버전은 [PolyForm Noncommercial 1.0.0](LICENSE.txt)에 따라 비상업적 용도로 제공됩니다.<br>
> 별도 허가 없는 상업적 이용은 허용되지 않습니다. 저작권은 제작자에게 있습니다.

| 용도 | 가능 여부 |
|---|---|
| 개인적, 비상업적 사용 | 가능 |
| 비상업적 수정과 재배포 (라이선스와 저작권 표시 포함) | 가능 |
| 상업적 이용 (판매, 유료 서비스, 수익 목적의 작업 등) | 불가 |

음성 인식 모델 등 외부 구성요소는 각자의 라이선스를 따릅니다. 목록은 [THIRD_PARTY_NOTICES.txt](docs/THIRD_PARTY_NOTICES.txt)에 있습니다.

---

<a id="english"></a>

## Overview

This program was developed to automatically analyze and edit stereo ASMR recordings, particularly **ear-licking (miminame) ASMR**, where left-ear and right-ear scenes alternate, and encode the edited audio into the desired format.

It analyzes the stereo channels to distinguish left-ear and right-ear scenes, then recombines them on a shared timeline.

Sections such as speech or music can be automatically detected, and you can preview the results and manually adjust ranges in the waveform review screen.

> [!NOTE]
> **Main purpose:** Automatically analyze and edit stereo ASMR recordings with alternating left-ear and right-ear scenes, then encode the edited audio into the desired format.
>
> The tool is not limited to recordings made with specific equipment such as the KU100 or 3Dio. It can be used with any stereo audio file that contains distinguishable left-ear and right-ear audio.
>
> This is not a general-purpose 3D spatial audio renderer or a tool for converting mono audio into binaural audio.

- **Local processing:** Audio analysis and editing are performed locally on your PC. Original audio is never uploaded to a server.
- **Internet connection:** An internet connection is required to download necessary components on first launch and to check for updates.
- **Development assistance:** Claude (Anthropic) was used during development.

![Review screen](docs/images/review-en.png)

The audio in the screenshots is a synthetic test sound made for illustration.

## What it does

- Layers left-ear and right-ear scenes
- Can instead keep the original left/right sound and only cut unwanted parts, with no layering (single source)
- Adds brain licking (脳舐め): the sound travels from one ear through the center to the other
- See below for [presets](#preset-en), [output formats](#format-en), [RAM and disk space](#ram-en) and [training](#train-en)
- Removes speech, music and center sounds automatically
- Lets you include or exclude ranges while listening with a waveform view
- Has 11 presets (Natural, Original tempo, Sleep, Brain licking and others), plus your own
- Processes a queue of files, each with its own settings
- Can use a different file for each ear, swap sides, and reuse audio to fill the shorter side
- Can be trained on your own audio when you disagree with a verdict
- Transcribes speech to txt and srt files
- Joins files, including a fast mode without re-encoding and a matched-volume mode
- Plays the result right away, frees up storage and creates error report bundles
- Lets you keep long working data in RAM or on disk, and choose the drive for temporary files

Speech recognition handles Japanese, Korean, English and Chinese without any setting. The UI follows the Windows language and can be changed in `Settings > Language`. Other system languages see English.

<a id="preset-en"></a>

## Presets

| Preset | What it does |
|---|---|
| Natural | Default balance |
| Original order | Layers each ear's scenes in recording order |
| Balanced L/R | Matches similar sounds on both ears |
| Original tempo | Removes only talking, songs and center sounds, and joins ear licking and blows in recording order (short gap only at cuts) |
| Sleep | Mostly soft, slow licking at a lower volume |
| Deep sleep | Very quiet, no ear blows |
| Steady | Mostly medium speed and sharpness, no ear blows |
| Intense | Mostly fast, sharp, bright sounds, louder, no ear blows |
| More ear blows | Shorter gaps between ear blows |
| Single-voice noise removal | No layering: keeps the original left/right sound and order, and removes talking, songs, center sounds and silence (single source only) |
| Brain licking | Joins in the original order while the sound keeps travelling between both ears |

- **Original tempo:** choose this if layered results feel too fast. It works with a single file and with two CVs. Quiet sounds and breaths are kept, and only completely silent stretches are shortened, to 5 s at most (adjustable). With two CVs of different length, the longer side is not cut. With a single file, a 1 s gap is added at cuts (adjustable), licking of 10 s or less is dropped (blows are kept), and a minimum scene length mirrors shorter side changes into the neighboring scene.
- **Brain licking:** the `Brain licking` tab sets travel time, time at each ear, movement width and number of moves. It can also be turned on for other modes.

## What audio works

- Binaural (dummy head) recordings where left and right scenes alternate.
- A recording with only one ear cannot be layered. Use `Separate L/R CVs` with two files, or the `Single-voice noise removal` preset, which does not layer.
- When the two sides are layered, the result is shorter than the source, usually half or less. Modes that use one source without layering (`Original tempo`, `Single-voice noise removal`, `Brain licking`) get shorter mainly by what is removed. The `Length breakdown` tab shows what was removed.
- Meant for earphones or headphones.

| Type | Formats |
|---|---|
| Audio input | m4a, mp3, aac, ogg, opus, wav, flac, mka, wma |
| Video input (only the audio is used) | mp4, mkv, webm, ts, mov, flv |
| Audio output | ogg (default), m4a, mp3, aac, opus, wav, flac |

## Screenshots

Length breakdown: how much was removed at each step.

![Length breakdown](docs/images/length-en.png)

Scene map: blue is the left ear, orange is the right ear, grey is removed.

![Scene map](docs/images/scene-map-en.png)

Settings

![Settings](docs/images/settings-en.png)

## Installation

There is no installer. Extract the archive and run the bat file.

1. Download `ASMR-Binaural-Editor-latest.zip` from the [latest release](../../releases/latest). `Source code` and the `update` file are not for a first install.
2. Extract it. A path without non-English characters is recommended (for example `C:\ASMR Binaural Editor`).
3. Double-click `ASMR Binaural Editor.bat`.
4. The first run downloads the required files. Do not close the console window until it finishes.
5. When the program window appears, you are done. Use the same file from then on.

### What is downloaded automatically

The first run looks for what it needs. **Anything already present is used as it is**, and only missing items are downloaded into the program folder.

| Item | Approx. size | If you already have it |
|---|---|---|
| Python 3.12 | 36 MB | Your Python is used if it is 3.9 or later, 64-bit, and already has tkinter, numpy and sherpa-onnx. Otherwise a private copy is downloaded. |
| ffmpeg 7.1.1 | 90 MB | Looked for in the previously saved location, the program's `app\ffmpeg\bin`, your PATH, `C:\ffmpeg\bin` and `C:\Program Files\ffmpeg\bin`, in that order. |
| Speech recognition and audio classification models | 210 MB (280 MB on disk) | Not downloaded again if they are in the program's `app\models` folder. Models elsewhere are not searched for. |
| Python packages (numpy, sherpa-onnx, tkinterdnd2) | tens of MB | The version already installed in the Python being used is kept. |

- When your own Python is used, missing packages (such as tkinterdnd2 for drag and drop) are installed into it.
- The first use of `Training` also downloads scikit-learn and SciPy if they are missing.
- If ffmpeg cannot be downloaded, a dialog asks you to choose `ffmpeg.exe` yourself.
- If your own ffmpeg lacks an encoder (libvorbis, libmp3lame, libopus and so on), that output format cannot be saved.

### Programs used

| Name | Used for | License |
|---|---|---|
| [Python](https://www.python.org/) | Running the program | PSF |
| [ffmpeg](https://ffmpeg.org/) (gyan.dev essentials build) | Reading audio and video, saving results | GPL v3 |
| [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) | Running the recognition models | Apache 2.0 |
| [SenseVoice-Small](https://github.com/FunAudioLLM/SenseVoice) | Speech recognition | FunASR Model License 1.1 |
| [CED-Mini](https://github.com/RicherMans/CED) | Sound type classification | Apache 2.0 |
| [NumPy](https://numpy.org/) | Audio data processing | BSD |
| [tkinterdnd2](https://github.com/Eliav2/tkinterdnd2) | Drag and drop | MIT |
| [scikit-learn](https://scikit-learn.org/), [SciPy](https://scipy.org/) | Training | BSD |
| NVIDIA CUDA libraries | GPU analysis (optional) | NVIDIA |

- If "Windows protected your PC" appears, make sure the file came from this repository's Releases, then choose `More info > Run anyway`.
- To use an NVIDIA GPU, close the program and run `Install_GPU.bat` once. It downloads several more GB.
- From 1.0.1, the app asks to update on launch when a new version is available. To update by hand, use only the `update` file. See [Cautions](#cautions) for the steps.
- To uninstall, delete the program folder. Move the `out` folder with your results first.

## Usage

1. Add audio or video files with `Add Files`.
2. Make a `Preview` first, then choose `All` and press `Start`. `Play result` plays the finished audio right away.
3. Fix ranges on the `Review` tab and press `Start` again.

See [USAGE.txt](docs/USAGE.txt) for details.

| Item | Requirement |
|---|---|
| OS | Windows 10 (1803) or later, 64-bit |
| Internet | Required on first run |
| RAM and disk space | See [RAM and disk space](#ram-en) below |
| GPU | Optional ([NVIDIA](#gpu-en)) |

<a id="format-en"></a>

### Which output format to use

Choose `Format` and `Bitrate` at the top of the program window.

| Situation | Format | Bitrate | Size per hour of result (approx.) |
|---|---|---|---|
| Everyday listening, small files | opus | 192 | 86 MB |
| Playing on many devices (iPhone, car and so on) | m4a | 192 or 256 | 86 to 115 MB |
| Matching the source bitrate | opus or m4a | Same as source | depends on the source |
| Editing again later | wav | not used | 690 MB |

- Audio is re-encoded when layered, so lossy formats (opus, m4a, ogg and so on) are not identical to the source. A bitrate above the source does not improve quality.
- `Same as source` follows the **highest** bitrate among the input files. Mixing M4A and WAV usually gives 320 kbps (500 kbps for ogg), so pick 192 yourself for smaller files.
- The default is ogg. Some devices and apps cannot play ogg or opus.
- flac is saved as 24-bit, so it may not be smaller than wav (16-bit).
- wav and flac encode fastest, but most of the total time is analysis.

<a id="gpu-en"></a>

### GPU (NVIDIA)

A GPU is not required. With AMD or Intel graphics, analysis runs on the CPU.

- To use an NVIDIA GPU, close the program and run `Install_GPU.bat` once.
- Turn it on or off with `Analyse with GPU (NVIDIA only)` in `Settings > Analysis/GPU`. Changing it analyzes again.
- If the GPU cannot be used, analysis runs on the CPU.
- Speech recognition uses a different model on the GPU, so on real recordings the speech removal results may differ slightly from the CPU.
- Sound classification, which licking judgement relies on, runs on the CPU with the same model even when the GPU is on.

<a id="ram-en"></a>

### RAM and disk space

**Long audio needs a lot of disk space or RAM.** Compressed files such as m4a and mp3 are decoded while working, so usage depends on the **duration**, not the file size.

Choose in `Settings > RAM and storage`.

| Source length | HDD/SSD mode (default): RAM / temporary files | RAM mode: RAM / temporary files |
|---|---|---|
| 1 hour | about 1.5 GB / 5 GB | about 4.5 GB / 1.4 GB |
| 2 hours | about 2 GB / 10 GB | about 8 GB / 2.8 GB |
| 4 hours | about 3 GB / 20 GB | about 15 GB / 5.6 GB |

- These are estimates with some margin. Finished files need extra space (per hour, about 0.15 GB for ogg or m4a, about 0.7 GB for wav).
- Temporary files go inside the output folder by default. You can pick another drive; an `ASMR_temp` folder is created there.
- After `Start`, the estimate appears on the Progress tab. A warning opens if it looks too large, and you can still continue.
- With several files queued, RAM and temporary space are judged by the longest one.
- In HDD/SSD mode, Task Manager may show high memory use because of the file cache.
- An SSD is faster than an HDD for the temporary files.

#### Which mode to choose

![RAM and storage settings](docs/images/storage-en.png)

| Situation | Choice |
|---|---|
| Not sure | HDD/SSD (default) |
| 16 GB of RAM or less and long audio | HDD/SSD |
| Plenty of RAM but little disk space | RAM |
| Only the C drive is small | Move the temporary file location to another drive |

<a id="train-en"></a>

## Training

When you disagree with the automatic verdicts, you can listen to short clips and answer to teach the program about your audio. Press `Start` once first so the models are downloaded. The first training also downloads the required Python packages (internet needed).

| Method | When | Where to open it |
|---|---|---|
| Train Before Review | To teach on a new source before making it | Select an item in the queue, then `Train Before Review` at the bottom left |
| Train After Review | To correct the verdicts of a result you made | The `Training` button on the `Review` tab |

Both are also in the `Training` menu.

### Train Before Review

1. Select a source in the queue and press `Train Before Review`.
2. Choose how many questions to answer (5 to 100, default 30).
3. The training window opens after the analysis. If you close it midway, you can continue later.

### Train After Review

1. Make a result with `Start`, then open the `Review` tab.
2. Change the verdict of wrong rows, and select rows you want to teach.
3. Press `Training`. The questions include your changes, the selected rows and places the program is unsure about. Some places it is already sure of, or has learned, are mixed in to check them.

### Answering in the training window

![Training window](docs/images/learn-en.png)

- Pick a question in the list on the left. Each question is 6 seconds.
- The top of the waveform is the left ear, the bottom is the right ear. Click the waveform to play from there.
- Press the button that matches what you hear, or its number key.
- For answers that include ear licking (1, 2 and 4), you can also say which ear. Training after review does not ask this for items with separate L/R CVs.

| Key | Answer | Result |
|---|---|---|
| 1 | Hand + ear lick | Keep |
| 2 | Ear lick only | Keep |
| 3 | Ear kiss | Keep |
| 4 | Multiple sounds | Keep |
| 5 | Ear blowing | Blow |
| 6 | Hand only | Remove |
| 7 | Brain lick/kiss | Remove |
| 8 | Speech | Remove |
| 9 | Ear touch + speech | Remove |
| 0 | Multiple sounds | Remove |
| - | Not sure (skip) | Not learned |

`Multiple sounds` means licking with another sound mixed in, such as a very quiet, short whisper.

`Space` plays or pauses, and `←` `→` move between questions.

### Applying and undoing

1. Press `Apply` and wait until the Progress tab shows that it is done.
2. With `Render again after applying` on (default), the matching sources in the queue are made again.
3. `Judge using trained data` on the `Keep` tab is turned on for the sources you answered about. Turn it on for other sources to apply the training to them.

- `Also check accuracy` takes a few minutes more.
- To undo, use `Training > Undo Last Training`.
- If training does not help, `tools\Learn3_Request_Analysis.bat` creates zip files for analysis. They contain audio clips and file names, so do not post them publicly.
- To keep training results when updating, follow [Cautions](#cautions).

## FAQ

**Where are the results?**<br>
In the `audio` folder inside the output folder. `Open Audio Folder` opens it.

**Are my original files changed?**<br>
No. They are only read, and results are saved as new files.

**Is my audio uploaded anywhere?**<br>
Analysis and editing run on your PC. The internet is used to download required files and to check for new versions.

**The first analysis is slow.**<br>
That is expected. The analysis is saved and reused next time.

**The result feels too fast.**<br>
Try the `Original tempo` preset. It joins in recording order and keeps the original loudness changes.

**How do I free up disk space?**<br>
`File > Free up storage` deletes analysis records, playback clips and temporary files left by interrupted runs. Originals, finished audio, settings and training results are not deleted.

**A sound I wanted was removed.**<br>
Include that range on the `Review` tab and press `Start` again. If it keeps happening, try the `Training` menu.

**The program window does not appear.**<br>
Check the file starting with `error_` in the `app\logs` folder. If a download was interrupted, run the bat file again.

**Where do I report a bug?**<br>
Open an [issue](../../issues) with your Windows version, program version and what you did. Check file names and folder paths before attaching logs, and do not upload audio files. `File > Create error report bundle` puts recent logs and run records into one zip. It contains no audio and hides your user folder name, but audio file names remain.

## Cautions

> [!IMPORTANT]
> **Always use the `update` file to update by hand.** Overwriting with the full archive **erases your training results** and resets your settings.
>
> 1. Close the program.
> 2. Extract `ASMR-Binaural-Editor-latest-update.zip`.
> 3. Copy the **contents** of its `ASMR Binaural Editor` folder, paste them into your existing program folder and choose to replace the files.
>
> Deleting the old folder and extracting again also erases your training results.

- Use only audio you have the rights to. Distributing edited versions of works you bought may infringe copyright.
- Automatic judgement can be wrong. Check the result before listening at bedtime, and start at a low volume.
- The speech removal rules were tuned mainly on Japanese audio. Check other languages on the `Review` tab.
- Keep your original files, and do not move them while working.
- Logs and training analysis zips can contain file names, folder paths and audio clips.
- Provided without warranty. You are responsible for any problems arising from use.

## License

> [!IMPORTANT]
> **License and Copyright**<br>
> The current public release is provided for non-commercial use under the [PolyForm Noncommercial 1.0.0](LICENSE.txt) license.<br>
> Commercial use is not permitted without separate permission. Copyright belongs to the author.

| Use | Allowed |
|---|---|
| Personal and noncommercial use | Yes |
| Noncommercial modification and redistribution (with license and copyright notice) | Yes |
| Commercial use (selling, paid services, work for profit, etc.) | No |

This is source-available software, not OSI open source. Third-party components, including the speech recognition model, have their own licenses. See [THIRD_PARTY_NOTICES.txt](docs/THIRD_PARTY_NOTICES.txt).
