# 검용전설 야이바 한글 패치 (게임기어)

게임기어판 「검용전설 야이바」(剣勇伝説YAIBA, 1994)를 한글로 옮긴 비공식 팬 패치입니다.

## 소개

- 게임 대사 225개를 전부 한글로 옮겼습니다.
- 화면에 그림으로 박힌 글자도 바꿨습니다. 타이틀의 「검용전설」·「야이바」, 부팅 인트로의 구슬, 라운드 카드(`제N화`와 부제), 지도, 재도전 화면, 스태프롤이 한글로 나옵니다.
- 타이틀의 영문 `YAIBA` 로고는 원본 그대로 두었습니다.
- 한글 글꼴은 [Galmuri](https://github.com/quiple/galmuri) 를 썼습니다.

ROM 파일은 들어 있지 않습니다. 직접 가진 원본 ROM 에 패치를 적용해서 쓰세요.

## 스크린샷

왼쪽이 원본, 오른쪽이 한글판입니다.

![타이틀 비교](docs/images/compare-title.png)

![대사 비교](docs/images/compare-dialogue.png)

![라운드 카드 비교](docs/images/compare-round-card.png)

| | |
|---|---|
| ![부팅 인트로의 구슬](docs/images/intro-orbs.png) | ![지도](docs/images/map.png) |
| ![대사 1](docs/images/dialogue-1.png) | ![대사 2](docs/images/dialogue-2.png) |
| ![재도전 화면](docs/images/retry.png) | ![스태프롤](docs/images/staff-roll.png) |

## 패치 적용법

[Releases](../../releases) 에서 `yaiba-kor-v1.0.zip` 을 받습니다. 안에 같은 내용의 패치가 두 형식으로 들어 있으니 편한 쪽을 쓰면 됩니다.

### 원본 ROM

| 항목 | 값 |
|---|---|
| 파일명 (No-Intro) | `Kenyuu Densetsu Yaiba (Japan).gg` |
| 크기 | 524,288 바이트 (512 KiB) |
| CRC32 | `D9CE3F4C` |
| SHA1 | `21b08c5c4b086e169d5f780cafc22c041e19807b` |

헤더가 붙은 ROM 이나 다른 판본에는 적용되지 않습니다.

### xdelta (`yaiba-kor.xdelta`)

- **RomPatcher.js (웹)**: https://www.marcrobledo.com/RomPatcher.js/ 에서 ROM 과 패치 파일을 고르고 Apply patch. 파일은 브라우저 안에서만 처리됩니다.
- **xdelta UI** / **Delta Patcher** (Windows): 패치 파일, 원본 ROM, 저장할 파일 이름을 고르고 적용.
- **명령줄**: `xdelta3 -d -s "Kenyuu Densetsu Yaiba (Japan).gg" yaiba-kor.xdelta yaiba-kor.gg`

### BPS (`yaiba-kor.bps`)

- **RomPatcher.js (웹)**: 위와 같습니다.
- **Floating IPS (Flips)**: Apply Patch → `yaiba-kor.bps` → 원본 ROM → 저장 위치.
- **Python 3** (이 저장소): `python3 tools/apply_bps.py <원본.gg> yaiba-kor.bps <결과.gg>`

### 결과 ROM

524,288 바이트, SHA1 `c1728876458de7eedf8194a8774c563d3ca6700e`.
두 형식 모두 결과 체크섬을 담고 있어서, 원본이 다르면 도구가 오류를 냅니다.

## 확인한 환경

- **Mesen 2.2.1**: 주 테스트 환경. ROUND 0–48 전부와 재도전·컨티뉴 흐름을 끝까지 돌리고 원본과 장면·대사 순서를 대조했습니다. 대사 225개는 하나씩 직접 불러내 깨짐·잘림이 없는지 봤습니다. 일부 스테이지는 무적·클리어 플래그 같은 메모리 수정으로 넘겼습니다.
- **Genesis Plus GX** (libretro): 부팅부터 첫 대사까지.
- **RetroArch iOS, Gearsystem 코어** (아이폰): 실제로 플레이해서 확인했습니다.

게임기어 실기에서는 확인하지 않았습니다.

## 알려진 문제

- 스태프롤은 8×8 크기 한글이라 글자가 작고, 일부(`사람들`)는 뭉개져 보일 수 있습니다.
- 부팅 인트로의 짙은 파랑 구슬(`빙`)은 원본 한자처럼 글자와 바탕의 대비가 낮습니다.
- 숨은 디버그 메뉴의 히라가나는 깨져 보입니다. 일반 플레이에서는 나오지 않습니다.

## 빌드하기

개발자용입니다. Python 3, Pillow, sdcc(`sdasz80`/`sdldz80`)가 필요합니다.

```
python3 tools/build.py --rom "original/Kenyuu Densetsu Yaiba (Japan).gg" --out output/yaiba-kor.gg --bps dist/yaiba-kor.bps
xdelta3 -e -9 -S none -A -s "original/Kenyuu Densetsu Yaiba (Japan).gg" output/yaiba-kor.gg dist/yaiba-kor.xdelta
```

저장소에는 원본 ROM 에서 나온 데이터를 넣지 않았습니다. 그래픽은 빌드할 때 원본 ROM 에서 다시 만들어집니다. 결과 ROM 의 SHA1 이 위 값과 같아야 합니다.

번역 원문과 번역문은 `data/script.csv`, 용어는 `data/glossary.json` 에 있습니다.

## 크레딧·라이선스

- 한글 글꼴: [Galmuri](https://github.com/quiple/galmuri) © Lee Minseo (quiple), SIL Open Font License 1.1. 배포 묶음의 `OFL.txt` 에 전문이 있습니다.
- 원작 게임의 권리는 각 권리자에게 있습니다.
- 이 패치는 팬 작업이며 원작 권리자와 관련이 없습니다. ROM 파일은 배포하지 않습니다.
