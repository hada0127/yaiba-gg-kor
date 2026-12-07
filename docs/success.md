# success — 관문 통과 기록

## G1 — PoC (P1, 2026-12-07)

> **과거 기록 (뱅크 9 시절).** 아래 증거는 대사 표·문자열이 뱅크 9(`$AD0F`)에 있던 PoC ROM 기준이다. D5(대사 블록 뱅크 `0x1F` 이전) 뒤 재확인은 아래 「G1 재확인 — D5」 절.

판정: **G1-1~5 전부 PASS.** 대안 B 상정 없음.

대상: `temp/poc/poc.gg` SHA1 `9b4b2692b63aa8aee231484f29f54197d9502905` (원본 `21b08c5c…` + `asm/bridge.asm`·`asm/draw.asm` + 개발용 픽스처 `temp/poc/fixture.csv`).
에뮬: Mesen 2.2.1 `--testrunner` (`tools/emu/run.py`, 지역 `NtscJapan` 고정 — `docs/research.md`).
증거는 전부 `temp/poc/` 아래(커밋 안 함). 프로브·입력·판정 스크립트도 T1 관례대로 `temp/poc/probes/` 에 있다.

### 재현 명령 (모두 exit 0)
아래 명령은 커밋 `f7670ec` 기준이다. T4 에서 `tools/poc_build.py` 는 `tools/build.py` 로 대체돼 지워졌고 `tools/poc_fixture.py` 는 `tools/dev_fixture.py`(출력 `temp/dev/fixture.csv`, 폰트 텍스트 행은 승인 번역 유지)로 바뀌었다.
```sh
python3 tools/poc_fixture.py                           # 201행, 필러 158음절 -> temp/poc/fixture.csv
python3 tools/lint.py --csv temp/poc/fixture.csv       # 0 error(s), dialogue-glyphs 213/960
python3 tools/poc_build.py --zero                      # G1-1
python3 tools/poc_build.py                             # temp/poc/poc.gg + poc.json
python3 temp/poc/probes/mkinputs.py                    # 입력 a18 / b18 / c34 / d02
temp/poc/probes/run_g1.sh                              # 원본·패치·원본(잡음 기준) x 4흐름 = 12회, 각 mesen exit=0
python3 temp/poc/probes/check_g1.py > temp/poc/g1_report.txt   # 60 PASS, 0 failure(s)
tools/ghidra/disasm.sh temp/poc/poc.gg 0x6dda 0x6dda 0xd6 temp/poc/dis/poc_renderer_6dda.txt
tools/ghidra/disasm.sh temp/poc/poc.gg 0x74000 0x8000 0xa2 temp/poc/dis/poc_body_8000.txt
tools/ghidra/disasm.sh temp/poc/poc.gg 0x6957 0x6957 0x18 temp/poc/dis/poc_6957.txt
tools/ghidra/disasm.sh "original/Kenyuu Densetsu Yaiba (Japan).gg" 0x6dda 0x6dda 0xd6 temp/poc/dis/orig_renderer_6dda.txt
```

### 흐름
| 흐름 | 입력 | 내용 |
|---|---|---|
| a18 | 타이틀 Start → script 18, 탭 320f 간격(전부 대기 중) | sid 0(G1-2), sid 2 보통 속도(G1-3), sid 3~7 재진입, 대사 뒤 스테이지 1 |
| b18 | a18 + f2310 탭(sid 2 출력 중) | 빠른 글자 경로(G1-4) |
| d02 | 디버그 ROUND 2 → script 19 → 04, 탭 400f | sid 64 = id 40 속도 0(G1-4 지연 0), 재진입, CONTINUE 화면 |
| c34 | 디버그 ROUND 34 → script 29 → 0c → 0e, 탭 400f | sid 121(0c, `？`), sid 127(0e, 속도 0 14x2), 재진입 |

### 항목별 결과
| G1 | 판정 | 증거 |
|---|---|---|
| 1 무변경 재빌드 | PASS | `poc_build.py --zero` → `temp/poc/zero.gg` SHA1 `21b08c5c4b086e169d5f780cafc22c041e19807b` = 원본 |
| 2 가시성·혼합 | PASS | sid 0 `젠장! 왜 못 이기지?` / `오니마루한테 3번째야!` (받침·`왜`·`!` `?` `3`·공백). 글리프 213개(음절 212 + `？`), 206=`테`(E0 DE)·207=`한`(E0 DF) 둘 다 문장 안. 창 네임테이블 56워드 = 의도값, 슬롯 32장 = 글리프 바이트, **1번 줄 윗슬롯 7장의 0~1행 = 원본 타일 0x10B 0~1행(`ff000000ff000000`)**. 같은 프레임 원본 대비 VRAM(슬롯·창 칸 제외)·CRAM 동일. 스크린샷 `temp/poc/evidence/screen_a18_poc_1940_x4.png`(사용자 전달용 폰트 실화면), 슬롯 덤프 `slots_a18_poc_1940.bin`, 창 워드 `window_nt_a18_poc_1940.bin`, 6장 모음 `g1_windows_sheet.png` |
| 3 최대 크기·보통 속도 | PASS | sid 2 `최대 길이 시험! 14칸?` / `둘째 줄도 꽉 찬 OK문장`(14칸x2). @2600 네임테이블·슬롯 30장 일치, 원본 대비 나머지 VRAM·CRAM 동일. 토큰당 10프레임(29토큰 290f, 원본 28토큰 280f) — 지연 동작 같음 |
| 4 빠른 경로·지연 0 | PASS | **빠른**: f2310 탭 → 나머지 글자를 f2312 218라인부터 f2313 115라인까지 이어 씀(VBlank 걸침, 데이터 쓰기 908회). @2320·@2600 네임테이블·슬롯 일치, @2600 나머지 VRAM·CRAM 원본과 동일. **지연 0**: sid 64 `오오오! 이번에야말로 0!` / `가자, 나의 검 4자루!!` 를 f4599 115라인~f4601 127라인에 출력(VBlank 2번 걸침, 1,112회). @4602·@4700 일치. 패치판은 이 문자열 뒤 스크립트가 2프레임 늦게 재개(id 41 시작 +2f) → 같은 프레임(@4700) VRAM 은 동일, CRAM 만 페이드 위상 차; 2프레임 맞춘 비교(원본 @4698)는 VRAM·CRAM 모두 동일. **IRQ**: 프레임당 진입 횟수 원본과 프레임별 동일(빠른 f2286-2340 전부 1회, 지연 0 f4590-4620 0회 8·1회 23, 보통 f1650-2700 전부 1회). **IRQ 최대 지연**(원본 평소 진입 라인 193 기준): 빠른 10라인, 지연 0 6라인, 보통 0라인(원본 0). **오디오**: 프레임마다 PSG 레지스터(톤 3·볼륨 3·노이즈 제어·볼륨·GG 패닝)가 세 구간 모두 원본과 동일(원본 두 번 실행도 동일 → 결정적). **쓰기 위치**: 본체 데이터 쓰기 전부 슬롯 `0x1900~0x1FFF`, 0x6957 워드 쓰기 전부 창 칸, 모든 대사 VDP 데이터 쓰기 IFF1=0, 본체 쓰기 간격 최소 71사이클(0x6957 은 44~55) |
| 5 출입 회귀 | PASS | sid 2 → sid 3 재진입, sid 7(script 18 마지막) 일치·나머지 VRAM 동일. script 18 뒤 스테이지 1(@4300·@4690) 스크린샷·VRAM·CRAM 원본과 동일. 0c 장면 sid 121 `굉장해!` / `좋아, 가 볼까？`(전각 `？` 글리프) @5950 일치·나머지 VRAM 동일. 지연 0 뒤 재진입(sid 65 @4900, sid 128 @6990) 일치. **영문 UI**: 대사 뒤 CONTINUE 화면(script 02, sid 76) @7200 — 원본의 같은 사건 시점(@7232, 패치판이 32f 앞섬: 게임 진행 타이밍 차)과 VRAM(슬롯·창 칸 제외)·CRAM 동일, `CONTINUE 5` 표시(`screen_d02_poc_7200_x4.png`). 줄바꿈은 2번 줄이 행 3 에 놓이는 것을 네임테이블로 확인 |

비교 규칙: 원본끼리 두 번 돌린 결과(`*_orig2`)를 잡음 기준으로 둔다. 패치판과 원본의 차이는 "원본끼리도 다른 스프라이트 항목"만 허용했고, 이번 최종 실행에서는 그런 차이도 없었다(전 항목 `diff none`).

### 최종 배치 역어셈블 (Ghidra, 최종 ROM 위치)
- `temp/poc/dis/poc_renderer_6dda.txt` vs `orig_renderer_6dda.txt` 차이는 세 곳뿐: `0x6e1b~0x6e26`(브리지 앞), `0x6e2f~0x6e48`(브리지 뒤 + 래퍼), `0x6e5b` 피연산자(`CALL 0x6957` → `CALL 0x6e43`).
  - 경계: `0x6e1b` 는 `0x6e19 JR C` 다음, `0x6e25 JR 0x6e2f` 가 `0x6e26` 에서 끝나고 `0x6e27`(원본 ASCII 분기) 보존. `0x6e48 RET` 다음 `0x6e49` 는 원본 `JR NC,0x6e50` 명령 시작(경계 일치, 9B 는 죽은 원본 바이트로 남김).
  - 대상: `JR 0x6e2f`, `CALL 0x8000`, `JP 0x6e91`(원본 `LD A,B` 경계), 래퍼 `0x6e43: DI / CALL 0x6957 / EI / RET`, `0x6e5b CALL 0x6e43`.
  - 보존(바이트 동일): `0x6dda~0x6e1a`, `0x6e27~0x6e2e`, `0x6e49~0x6e5b`, `0x6e5e~0x6eae`, `0x6957~0x696e`, 헤더 `0x7ff0~0x7fff`. 원본 대비 바뀐 파일 구간은 위 훅 3곳, 포인터 표·뱅크 9 텍스트 `[0x26d0f, 0x28000)`, 뱅크 0x1D `0x74000~` 뿐.
  - 브리지 효과: 쌍을 한 번에 소비(`INC HL / LD D,(HL)`), `$DCBE`→`$FFFF` 순으로 뱅크 0x1D, 본체 뒤 `BC`·`HL` 복원, 같은 순서로 뱅크 9 복원, `INC HL` 후 `0x6e91` 복귀(선읽기 건너뜀).
- `temp/poc/dis/poc_body_8000.txt`: 본체 `$8000~$80A1`, 내부 호출 `0x806a`(타일 주소)·`0x807d`(글리프 행)·`0x8093`(원시 행)·`0x809b`(데이터 1바이트 + 간격), 외부 대상 `0x6e43`(래퍼)·`0x83f8`(테두리 8B). 타일 1장 = `DI … EI` 한 묶음, 네임테이블 워드는 래퍼(DI/EI) 경유.
- **0x6957 스택 균형**(래퍼 사용 전 확인): `PUSH AF / … / PUSH IX / POP IX / POP AF / … / PUSH IX / POP IX / PUSH AF / … / POP AF / RET`(`poc_6957.txt`) — 넣고 뺀 수가 같고 SP 상대 접근이 없어 호출 깊이가 하나 늘어도 동작이 같다. 실행으로도 ASCII 칸 전부 의도한 워드.

### 크기
| 항목 | 크기 | 자리 |
|---|---|---|
| 브리지 | 32B (12 + 20) | `0x6e1b~0x6e26`, `0x6e2f~0x6e42` |
| ASCII 래퍼 | 6B | `0x6e43~0x6e48` |
| 브리지 + 래퍼 | **38B / 47B** (9B 남음) | |
| CALL 피연산자 | 2B | `0x6e5c~0x6e5d` (기대 `57 69`) |
| 본체 코드 | 162B / 1,016B | 파일 `0x74000~0x740a1` (`$8000~`) |
| 테두리 | 8B | `$83F8` (타일 0x10B 0~1행, 빌드가 스트림 `0x18CE1` 에서 읽음) |
| 글리프 | 213 x 16B = 3,408B | `$8400~` |
| 뱅크 9 텍스트(픽스처) | 2,446B / 4,399B | `[0x26ed1, 0x28000)`, 나머지 `FF` |

### 계획 대비 달라진 점
- `tools/emu/run.py` 설정에 `GameGearRegion: NtscJapan` 추가(패치 ROM 이 해외판으로 돌던 것). `docs/research.md` 에 기록.
- 지연 0 검증은 0c/0e 대신 **script 04(ROUND 2) sid 64** 로 했다. 0e 는 서브게임이라 원본끼리도 사건 순서·스프라이트·효과음이 실행마다 달라 "같은 프레임 대조"가 성립하지 않았다(0e 의 sid 127 은 표시 확인만).
- 지연 0·CONTINUE 대조는 사건으로 맞춘 프레임에서 했다(패치판이 늦거나 앞선 프레임 수는 `events.txt` 로 계산). 지연 0 은 같은 프레임 VRAM 도 동일.
- 픽스처 행에 lint 의 기존 예외 표시 `glossary-ok: dev fixture` 를 붙였다(자리표시 문구라 용어집 검사 대상이 아님). 나머지 lint 규칙은 그대로 통과.
- `tools/encode.py`·`tools/font.py`(T4 이름)를 P1 에 필요한 만큼만 만들었고 `tools/bdf.py` 에 BBX 를 읽는 `read_glyphs` 를 더했다(`read_bdf` 결과는 같음). 테스트는 T4 몫.
- 글리프 세로 위치: BDF 기준선을 16행 중 15행(ASCII 타일 바닥과 같은 줄)에 둠 → 한글 잉크 5~15행.

### T4 가 알아야 할 사실
- 본체 계약: 입력 `E`=리드(E0~E3만, 960자 한도), `D`=둘째 바이트, `C`=속성. `$C1E3` 를 +2 하고 윗슬롯 `T = (L & 0x3F) + 0xB2 (+0x1C, 2번 줄)`. `AF BC DE HL` 파괴(브리지가 BC·HL 저장), IX/IY 안 씀.
- 대사 태스크 스택은 `DD80~DDBF`(64B, 태스크 표 `0x031d`). 실측 최저점: 패치 `DD8D`(여유 13B), 원본 `DD8F`. CONTINUE 화면은 다른 태스크(`DCC0~DCFF`, 진입 SP `DCF9`)에서 렌더러를 돌리고 최저점은 원본과 같은 `DCEB`. 본체 호출 깊이를 늘리면 다시 재야 한다.
- 타일 1장 DI 구간 ≈ 32 x 71~93 사이클 → IRQ 가 최대 10라인 늦는다(VBlank 안, 화면·오디오 영향 없음 실측).
- 한글 1칸 ≈ 70회 VDP 쓰기. 지연 0·빠른 경로에서 28칸이면 2프레임 남짓 걸려 그동안 스크립트가 멈춘다(그 뒤 진행은 같음).
- 스프라이트 패턴 기준이 `0x0000`(Mesen `vdp.spritePatternSelector=0x1800`, 모드 4 비트 2=0)이라 스프라이트도 타일 0~255 를 쓸 수 있다. G1 패치판 캡처 41장에서 슬롯 `0xC8~0xFF` 를 쓰는 스프라이트 0개. 전 장면 확인은 T8.
- 정적 확인: 대사가 있는 스크립트(29개)의 `lz_vram`·`vram_fill`·`tilemap` 중 `0x1900~0x1FFF` 를 덮는 것 없음(덮는 건 대사 없는 script 00·31 뿐). 장면 시작 폰트 재로드가 슬롯을 덮는 건 다음 글자가 다시 쓰므로 무해.
- 에뮬 전원 위상이 실행마다 달라 사건이 1프레임 밀릴 수 있다: 대조는 원본 2회(잡음 기준) + 사건 정렬로.
- `poc_build.py` 의 포인터 재작성(문자열을 sid 순으로 쌓고 `ptr_ids` 공유 유지)과 기대 바이트 검사 창 목록은 `tools/build.py` 로 옮길 때 그대로 쓸 수 있다.

## G1 재확인 — D5 (대사 블록 뱅크 0x1F, 2026-12-07)

판정: **G1-4/5 재확인 PASS** (보통 지연·지연 0·빠른 경로·재진입, IRQ·PSG·VDP 쓰기 위치·스택). 아래 PSG 1건은 대사 앞(타이틀 음악 위상)에서 생긴 차이라 대사 경로와 무관.

대상: 제품 ROM `output/yaiba-kor.gg` SHA1 `40ead2aa2982259bdabe5b5e9d40ab63afac3ced` (`data/script.csv` 승인 번역, `--beta`; 그래픽은 title_kanji 만 포함).
비교 기준: 원본 2회(`a18/b18/c34/d02` 의 `_orig`·`_orig2`, G1 때 실행한 것을 그대로 씀 — 같은 원본 ROM·같은 입력·같은 프로브). 증거 `temp/d5/g1/`(커밋 안 함).
```sh
RUNSET=poc temp/d5/g1/run_g1.sh                     # 제품 ROM x 4흐름, 각 mesen exit=0 (a18 캡처에 4000, d02 에 7243 추가)
python3 temp/d5/g1/check_g1.py > temp/d5/g1/g1_report.txt   # 60 PASS, 1 FAIL(아래 PSG 설명)
```
`check_g1.py` 는 G1 판의 복사본이다. 바뀐 점: 기대 문자열을 PoC 목록 대신 제품 ROM 뱅크 0x1F 표에서 읽음, "나머지 VRAM 동일" 비교에서 계획된 변경 두 곳(폰트 텍스트 시트 타일 `0x95~0xC7` = VRAM `0x12A0~0x18FF`, 타이틀에서 남은 title_kanji 타일 `0x102~0x112` = VRAM `0x2040~0x225F`)을 뺌.

| 항목 | 결과 |
|---|---|
| 보통 지연 (a18, sid 0/2/3/7) | 창 워드 56개·슬롯 타일 = 의도값, 나머지 VRAM·CRAM 원본과 동일. IRQ 프레임당 1회 f1650-2700 프레임별 원본과 같음, IRQ 지연 0라인 |
| 빠른 경로 (b18, f2310 탭) | 나머지 글자를 f2311 239라인 ~ f2312 178라인에 씀(VBlank 걸침). @2320·@2600 의도값, IRQ f2286-2340 원본과 같음, PSG 같음 |
| 지연 0 (d02 sid 64 = id 40) | f4599 116라인 ~ f4600 39라인(VBlank 걸침). @4602·@4700 의도값, @4700 같은 프레임 VRAM·CRAM 원본과 동일(이번엔 사건 밀림 0f), IRQ f4590-4620 원본과 같음(0회 8·1회 23), IRQ 최대 지연 7라인, PSG 같음. c34 sid 127(14칸x2 지연 0) 표시 의도값 |
| 재진입 | sid 2→3, sid 7(@4000, 제품 문자열이 f3976 에 끝나서 3950 대신), 0c 장면 sid 121, 지연 0 뒤 sid 65(@4900)·sid 128(@6990) 전부 의도값. script 18 뒤 스테이지 @4300·@4690 스크린샷 원본과 같음 |
| 대사 뒤 영문 UI | CONTINUE(sid 76): 제품판이 43f 늦게 도달(한국어 id 46 이 보통 속도로 원본보다 길어 4번 반복에서 누적) → 제품 @7243 대 원본 @7200 정렬 비교 동일 |
| VDP 쓰기 | 4흐름 모두 본체 쓰기 전부 슬롯 `0x1900~0x1FFF`, 워드 쓰기 전부 창 칸, 대사 VDP 쓰기 전부 IFF1=0, 본체 쓰기 간격 최소 71사이클 |
| 스택 | 대사 태스크 최저점 a18 `DD95`·b18 `DD91`·c34 `DD91`·d02 `DD8F`(여유 15B 이상), CONTINUE 태스크 `DCEB` = 원본 |
| PSG (FAIL 1건 설명) | a18 f1650-1712 동안 noise 제어값만 원본 5 / 제품 6. 대사 시작(f1656) 전 f1600 부터 이미 다름: 제품판 타이틀 음악이 1프레임 일찍 돈다(noise 변화 f1067 대 f1068, `temp/d5/g1/noise_*`) → f1400 Start 가 다른 위상에서 음악을 끊어 값이 남음. 다음 noise 쓰기(f1713) 뒤 f1713-2700 은 모든 필드 원본과 같음(PASS). 원인은 title_kanji 스트림 길이 변화로 추정 (unverified) |

뱅크 의존(D5 먼저 확인할 것 (b)): 처음 확인은 간접 분기 `0x0776`·`0x5d95`, `0x6382` 함수 호출자의 이어짐, 작업 전환 `0x0233` 을 정적으로 닫지 못하고 동적 53회로만 덮었다(T11 리뷰 B5).
T11 B5 에서 이 셋을 표 열거·태스크 구조로 닫고, 렌더러 호출 지점 7곳을 모두 실행하는 67회 동적 확인(원본·제품 `665ee521…`)을 더해 **렌더링 도중·복귀 뒤 모두 의존 없음** 결론을 유지한다 → 종료 복원 변경 없음. 근거 docs/text-engine.md 「(b) 보완 — 간접 분기·표 호출 이어짐·작업 전환 (T11 B5)」.
