# ASMR Binaural Editor

왼쪽 귀 장면과 오른쪽 귀 장면을 겹쳐, 양쪽에서 동시에 들리는 음원을 만드는 윈도우 프로그램입니다.

A Windows program that layers left-ear and right-ear ASMR scenes so both ears are heard at once.

[한국어](#korean) | [English](#english)

[다운로드 / Download](https://github.com/Pinwheel-9/ASMR-Binaural-Editor/releases/latest)

지원 언어: 한국어, English, 日本語, 简体中文

<a id="korean"></a>

## 소개

이 프로그램은 **미미나메(귀 핥기)** 를 주로 듣기 위해 만들었습니다.

미미나메(귀 핥기) ASMR은 보통 왼쪽과 오른쪽이 번갈아 나옵니다. 이 프로그램은 두 장면을 같은 시간대에 겹쳐 줍니다.

말소리나 음악처럼 빼고 싶은 부분은 자동으로 찾고, 결과는 직접 들어 보면서 고칠 수 있습니다.

이 프로그램은 AI인 Claude(Anthropic)를 활용해 만들었습니다.

비상업적 목적이면 무료로 쓸 수 있고, 상업적 이용은 할 수 없습니다. 저작권은 제작자에게 있습니다.

![검토 화면](docs/images/review.png)

화면 속 음원은 설명용으로 합성한 시험 소리입니다.

## 할 수 있는 것

- 왼쪽 장면과 오른쪽 장면 겹치기
- 말소리, 음악, 중앙에서 나는 소리 자동 제거
- 파형을 보고 들으면서 구간 넣고 빼기
- 프리셋 8종(자연스럽게, 수면, 깊은 수면 등)과 직접 만든 프리셋
- 여러 음원을 대기열에 넣고 음원마다 따로 설정
- 좌우에 서로 다른 파일 지정
- 판정이 마음에 들지 않을 때 내 음원으로 학습
- 음원의 말을 txt, srt 파일로 받아쓰기

말소리 인식은 일본어, 한국어, 영어, 중국어를 따로 설정하지 않고 처리합니다. 화면 언어는 Windows 언어를 따르며 `설정 > 언어`에서 바꿀 수 있습니다. 지원하지 않는 언어 환경에서는 영어로 나옵니다.

## 어떤 음원에 맞나

- 왼쪽과 오른쪽 장면이 번갈아 나오는 바이노럴(더미헤드) 녹음용입니다.
- 한쪽 귀만 있는 녹음은 겹칠 수 없습니다. 이때는 `좌우 CV를 따로 고르기`로 파일 두 개를 지정해 주세요.
- 좌우를 겹치기 때문에 결과는 원본보다 짧아집니다. 보통 절반 이하이고, `길이 내역` 탭에서 어디가 빠졌는지 볼 수 있습니다.
- 이어폰이나 헤드폰으로 듣는 것을 전제로 합니다.

| 구분 | 형식 |
|---|---|
| 입력 (음성) | m4a, mp3, aac, ogg, opus, wav, flac |
| 입력 (영상, 소리만 사용) | mp4, mkv, webm |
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

1. [최신 릴리스](../../releases/latest)에서 `ASMR-Binaural-Editor-v1.0.1.zip`을 받습니다. `Source code`와 `update`가 붙은 파일은 처음 설치용이 아닙니다.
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
- 업데이트는 `update`가 붙은 파일로만 하세요. 자세한 방법은 [주의 사항](#주의-사항)에 있습니다.
- 삭제는 프로그램 폴더를 지우면 됩니다. 결과 음원이 있는 `out` 폴더는 먼저 옮겨 두세요.

## 사용법

1. `파일 추가`로 음원이나 영상을 넣습니다.
2. `미리듣기`로 먼저 만들어 확인하고, 괜찮으면 `전체`를 골라 `시작`합니다.
3. 고칠 부분은 `검토` 탭에서 바꾸고 다시 `시작`합니다.

자세한 내용은 [USAGE.ko.txt](docs/USAGE.ko.txt)에 있습니다.

| 항목 | 내용 |
|---|---|
| 운영체제 | Windows 10 (1803) 이상, 64비트 |
| 인터넷 | 처음 실행할 때 필요 |
| 메모리 | 원본 1시간당 약 4.5GB (추정) |
| GPU | 없어도 됨 (NVIDIA 지원) |

## 자주 묻는 질문

**결과 파일은 어디에 있나요?**<br>
저장할 폴더 안의 `audio` 폴더에 있습니다. `음성 폴더 열기`를 누르면 바로 열립니다.

**원본 파일이 바뀌나요?**<br>
아니요. 원본은 읽기만 하고 결과는 새 파일로 저장합니다.

**내 음원이 인터넷으로 전송되나요?**<br>
분석과 편집은 PC 안에서 합니다. 인터넷은 필요한 파일을 받고 새 버전을 확인할 때 씁니다.

**처음 분석이 오래 걸려요.**<br>
첫 분석은 원래 느립니다. 분석 결과를 저장해 두고 다음에 다시 씁니다.

**남겨야 할 소리가 지워졌어요.**<br>
`검토` 탭에서 그 구간을 포함으로 바꾸고 다시 `시작`하세요. 자주 그러면 `학습` 메뉴를 써 보세요.

**프로그램 창이 안 떠요.**<br>
`app\logs` 폴더에서 `error_`로 시작하는 파일을 확인하세요. 파일을 받다가 끊긴 경우에는 bat 파일을 다시 실행하면 됩니다.

**버그는 어디에 알리나요?**<br>
[Issues](../../issues)에 Windows 버전, 프로그램 버전, 어떤 작업을 했는지 적어 주세요. 로그를 첨부할 때는 파일 이름과 폴더 경로를 먼저 확인하고, 음원 파일은 올리지 마세요.

## 주의 사항

1.0.1부터는 프로그램을 켤 때 새 버전이 있으면 업데이트할지 묻습니다. `예`를 누르면 학습 결과와 설정은 두고 프로그램 파일만 바꾼 뒤 다시 켭니다. 자동 확인은 `설정` 메뉴에서 켜고 끌 수 있고, `도움말` 메뉴에서 직접 확인할 수도 있습니다. 1.0.0에서 올릴 때는 아래 방법으로 한 번 직접 업데이트해야 합니다.

> [!IMPORTANT]
> **직접 업데이트할 때는 반드시 `update`가 붙은 파일을 쓰세요.** 전체 압축 파일로 덮어쓰면 **학습한 결과가 사라지고** 설정도 처음 상태가 됩니다.
>
> 1. 프로그램을 닫습니다.
> 2. `ASMR-Binaural-Editor-v버전-update.zip`의 압축을 풉니다.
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

[PolyForm Noncommercial 1.0.0](LICENSE.txt)을 따릅니다. 저작권은 제작자에게 있습니다.

| 용도 | 가능 여부 |
|---|---|
| 개인적, 비상업적 사용 | 가능 (무료) |
| 비상업적 수정과 재배포 (라이선스와 저작권 표시 포함) | 가능 |
| 상업적 이용 (판매, 유료 서비스, 수익 목적의 작업 등) | 불가 |

음성 인식 모델 등 외부 구성요소는 각자의 라이선스를 따릅니다. 목록은 [THIRD_PARTY_NOTICES.txt](docs/THIRD_PARTY_NOTICES.txt)에 있습니다.

---

<a id="english"></a>

## Overview

This program was made mainly for listening to **ear licking**.

Ear-licking ASMR usually alternates between the left and right ear. This program layers the two sides onto the same timeline.

It finds parts you would want removed, such as speech or music, and you can listen to the result and correct it yourself.

This program was made with the help of Claude, an AI by Anthropic.

It is free to use for noncommercial purposes. Commercial use is not permitted. Copyright belongs to the author.

![Review screen](docs/images/review-en.png)

The audio in the screenshots is a synthetic test sound made for illustration.

## What it does

- Layers left-ear and right-ear scenes
- Removes speech, music and center sounds automatically
- Lets you include or exclude ranges while listening with a waveform view
- Has 8 presets (Natural, Sleep, Deep sleep and others), plus your own
- Processes a queue of files, each with its own settings
- Can use a different file for each ear
- Can be trained on your own audio when you disagree with a verdict
- Transcribes speech to txt and srt files

Speech recognition handles Japanese, Korean, English and Chinese without any setting. The UI follows the Windows language and can be changed in `Settings > Language`. Other system languages see English.

## What audio works

- Binaural (dummy head) recordings where left and right scenes alternate.
- A recording with only one ear cannot be layered. Use `Separate L/R CVs` with two files instead.
- Because the two sides are layered, the result is shorter than the source, usually half or less. The `Length breakdown` tab shows what was removed.
- Meant for earphones or headphones.

| Type | Formats |
|---|---|
| Audio input | m4a, mp3, aac, ogg, opus, wav, flac |
| Video input (only the audio is used) | mp4, mkv, webm |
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

1. Download `ASMR-Binaural-Editor-v1.0.1.zip` from the [latest release](../../releases/latest). `Source code` and the `update` file are not for a first install.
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
- Update only with the `update` file. See [Cautions](#cautions) for the steps.
- To uninstall, delete the program folder. Move the `out` folder with your results first.

## Usage

1. Add audio or video files with `Add Files`.
2. Make a `Preview` first, then choose `All` and press `Start`.
3. Fix ranges on the `Review` tab and press `Start` again.

See [USAGE.txt](docs/USAGE.txt) for details.

| Item | Requirement |
|---|---|
| OS | Windows 10 (1803) or later, 64-bit |
| Internet | Required on first run |
| Memory | About 4.5 GB per hour of source audio (estimate) |
| GPU | Optional (NVIDIA) |

## FAQ

**Where are the results?**<br>
In the `audio` folder inside the output folder. `Open Audio Folder` opens it.

**Are my original files changed?**<br>
No. They are only read, and results are saved as new files.

**Is my audio uploaded anywhere?**<br>
Analysis and editing run on your PC. The internet is used to download required files and to check for new versions.

**The first analysis is slow.**<br>
That is expected. The analysis is saved and reused next time.

**A sound I wanted was removed.**<br>
Include that range on the `Review` tab and press `Start` again. If it keeps happening, try the `Training` menu.

**The program window does not appear.**<br>
Check the file starting with `error_` in the `app\logs` folder. If a download was interrupted, run the bat file again.

**Where do I report a bug?**<br>
Open an [issue](../../issues) with your Windows version, program version and what you did. Check file names and folder paths before attaching logs, and do not upload audio files.

## Cautions

From 1.0.1 the program asks to update when a new version is available at startup. `Yes` replaces the program files, keeps your training results and settings, and restarts. The automatic check can be turned on or off in the `Settings` menu, and you can check manually in the `Help` menu. Updating from 1.0.0 has to be done by hand once, as below.

> [!IMPORTANT]
> **Always use the `update` file to update by hand.** Overwriting with the full archive **erases your training results** and resets your settings.
>
> 1. Close the program.
> 2. Extract `ASMR-Binaural-Editor-v<version>-update.zip`.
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

[PolyForm Noncommercial 1.0.0](LICENSE.txt). Copyright belongs to the author.

| Use | Allowed |
|---|---|
| Personal and noncommercial use | Yes, free |
| Noncommercial modification and redistribution (with license and copyright notice) | Yes |
| Commercial use (selling, paid services, work for profit, etc.) | No |

This is source-available software, not OSI open source. Third-party components, including the speech recognition model, have their own licenses. See [THIRD_PARTY_NOTICES.txt](docs/THIRD_PARTY_NOTICES.txt).
