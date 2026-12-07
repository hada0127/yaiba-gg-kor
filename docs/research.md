# research — 도구 확인 기록

ROM: `original/Kenyuu Densetsu Yaiba (Japan).gg`, SHA1 `21b08c5c4b086e169d5f780cafc22c041e19807b` (2026-12-07 `sha1sum` 재확인).
산출물(스크린샷·덤프)은 전부 `temp/` 아래에 있고 커밋하지 않는다.

## T0 — 에뮬 스모크 (G0)

### 방식
- emucap mesen2 어댑터는 MCP listener + GUI 창(Script Window)이 필요해서 헤드리스 일괄 실행에는 맞지 않는다.
  대신 같은 Mesen 2.2.1 바이너리(`~/.local/share/emucap/mesen/2.2.1/Mesen`)의 **`--testrunner` 모드 + Lua** 를 쓴다. 창 없이 돌고, Lua `emu.stop(code)` 가 프로세스 종료 코드가 된다.
- `tools/emu/run.py`: Mesen 을 `temp/emu/portable/` 에 복사하고(옆에 `settings.json` 이 있으면 포터블 모드) 설정을 쓴 뒤 `Mesen --testrunner <rom> tools/emu/run.lua` 를 실행한다.
- `tools/emu/run.lua`: N 프레임 실행, 입력 재생(`inputPolled` 에서 `emu.setInput`), 마지막 프레임에 `screen.png`·`vram.bin`(16KB)·`nametable.bin`(32×28×2B, `vdp.effectiveNametableAddress` 기준)·`cram.bin`(64B)·`report.txt` 저장.
- 입력 스크립트: 한 줄에 `<시작프레임> <누르는 프레임 수> <버튼>`, 버튼은 `up/down/left/right/one/two/start` 를 `+` 로 묶음. `start` 는 Mesen 키 `pause`(GG Start).

### 꼭 필요한 설정 (없으면 실패)
`temp/emu/portable/settings.json` (run.py 가 매번 씀):
```json
{"Debug":{"ScriptWindow":{"AllowIoOsAccess":true,"AllowNetworkAccess":false,"ScriptTimeout":60}},
 "Preferences":{"SingleInstance":false},
 "Sms":{"RamPowerOnState":"AllZeros","GameGearRegion":"NtscJapan","Port1":{"Type":"SmsController"}}}
```
- `Sms.Port1.Type` 이 없으면 컨트롤러가 연결되지 않아 `emu.setInput` 이 조용히 무시된다(`emu.getInput(0)` 이 빈 테이블). 실측.
- `RamPowerOnState` 기본값에서는 같은 입력으로 두 번 돌려도 VRAM 이 1,119바이트 달랐다(`0x06c0~0x0aff`, `0x37xx`, `0x3fxx`). `AllZeros` 로 두면 VRAM·네임테이블·CRAM·스크린샷 SHA1 이 두 번 모두 같다. 실측.
- `GameGearRegion` (P1 추가): Mesen 은 원본 ROM 을 DB 로 알아보고 `NtscJapan` 으로 돌리지만, 패치 ROM 은 DB 에 없어 `Ntsc`(해외판)로 돌린다(`emu.getState().region` 실측). 둘을 같은 조건으로 비교하려고 `NtscJapan` 으로 고정했다.
- 전원 투입 위상은 고정되지 않는다(P1 실측): 같은 ROM·같은 입력이라도 첫 프레임 끝의 `cpu.cycleCount` 가 19,610~39,673 으로 실행마다 다르고, 그 때문에 게임 사건이 1프레임 앞뒤로 밀릴 수 있다. 원본끼리 두 번 돌린 결과를 잡음 기준으로 같이 둔다(`docs/success.md` G1).

### 명령과 결과 (모두 exit 0)
```sh
R="original/Kenyuu Densetsu Yaiba (Japan).gg"
python3 tools/emu/run.py "$R" --frames 1400 --out temp/t0/title                     # 타이틀
python3 tools/emu/run.py "$R" --frames 1600 --input temp/t0/inputs/start1400.txt --out temp/t0/start1400   # 1400프레임에 Start 5프레임
python3 tools/emu/run.py "$R" --frames 1500 --input temp/t0/inputs/debug.txt --out temp/t0/debug_menu      # 디버그 입력
python3 tools/emu/run.py "$R" --frames 1500 --input temp/t0/inputs/control_12.txt --out temp/t0/control_12 # 대조군: 1+2 만
python3 tools/emu/run.py "$R" --frames 2400 --input temp/t0/inputs/start1400.txt --exec-addr 0x6de8 --out temp/t0/render_probe
```
| 결과 | 증거 |
|---|---|
| 300f SEGA 로고 → 600f 검 그림 → 900f 야이바 → **1200f 이후 타이틀**(剣勇伝説 YAIBA, PRESS START BUTTON) | `temp/t0/title/screen.png` (SHA1 `8302a7ee…`), `vram.bin` (`835895b5…`), `nametable.bin` (`9aabfff6…`, 네임테이블 `0x3800`) |
| 입력 재생 동작: 타이틀에서 Start → "第1話 だとうオニマル" 화면 | `temp/t0/start1400/screen.png` |
| 2400f 에 첫 대사 표시("ちくしょう!どうすれば オニマルにかてるんだ!") | `temp/t0/render_probe/screen.png` |
| 실행 시간: 1400프레임 2.3초(`time`, 헤드리스) | — |

### Lua 로 읽을 수 있는 것 (실측)
- 사이클: `emu.getState()["cpu.cycleCount"]`, `masterClock` (1400f 에 83,641,346). `emu.getCpuCycleCount`·`emu.getMasterClock` 함수도 있다.
- 스캔라인: `vdp.scanline`, `vdp.vcounter`, `vdp.cycle`, `vdp.frameCount`. `endFrame` 시점에는 `scanline=192`.
- VDP 상태: `vdp.addressReg`, `vdp.codeReg`, `vdp.nametableAddress`, 팔레트 등.
- 실행 콜백: `emu.addMemoryCallback(fn, emu.callbackType.exec, a, a, emu.cpuType.sms, emu.memType.smsMemory)` 동작. `$0038`(IRQ) 은 1400f 동안 1,306회. 렌더러 `$6DE8` 은 첫 대사까지(2400f) 1회 — 문자열 하나당 한 번 진입한다는 §0 해석과 맞음(글자 루프는 `0x6dfc` 재진입).
- 메모리 타입: `smsVideoRam`, `smsPaletteRam`, `smsMemory`, `smsWorkRam`, `smsPrgRom` 등. VRAM 쓰기는 버스 밖이라 메모리 쓰기 콜백으로는 안 잡힘(emucap README; 이번엔 미시험).
- `emu.callbackType`: read/write/exec. `emu.counterType`: exec/read/writeCount 등.

### 디버그 메뉴 입력
타이틀에서 2×5, 1×2, 2×5, 1, 1+2 (`temp/t0/inputs/debug.txt`: 1260f 부터 12프레임 간격, 각 4프레임) → **"こんふぃぎゅれーしょん" 설정 메뉴가 뜸**(PLAYERS 3 / ROUND オープニング / きょく / SOUND / わざ / たま). 증거 `temp/t0/debug_menu/screen.png` (SHA1 `9bfbf90c…`, 두 번 실행 동일).
대조군 1+2 만 누르면 타이틀 그대로(`temp/t0/control_12/screen.png`). → 입력 재현됨.
참고: 이 메뉴는 가나 텍스트(ひらがな·カタカナ)를 폰트로 그린다. 포인터 테이블 밖 텍스트 후보(T1-5 에서 확인, 지금은 unverified).

## T0b — 조립·역어셈블 절차

### ① sdasz80 절대 주소 조립 (sdas V05.50.4, sdcc 4.6.0)
`temp/t0b/hook.s`:
```asm
        .module hook
        .area   HOOK (ABS)
        .org    0x6e0e
start:
        ld      hl, #0x78d4
        ld      a, #9
        ld      (0xdcbe), a
        ld      (0xffff), a
        jp      0x6dfc
        jr      start
```
```sh
sdasz80 -l -o -s hook.s                  # exit 0 → hook.rel, hook.lst, hook.sym
sdldz80 -i hook.ihx hook.rel             # exit 0 → hook.ihx
makebin -p -o 0x6e0e hook.ihx hook.bin   # exit 0 → 16B, 주소 0x6e0e 부터
```
- 결과 `21 d4 78 3e 09 32 be dc 32 ff ff c3 fc 6d 18 f0` — 리스팅(`hook.lst`) 바이트와 기계 비교 일치(`match True`). `jr start` → `18 f0` 로 절대 주소 기준 상대 분기가 맞게 나옴.
- 주의: `.area _CODE (ABS)` 는 에러(`_CODE` 가 이미 REL 로 정의됨). **ABS 영역은 다른 이름**을 쓴다. 즉값은 `#` 필수.
- `makebin -o N` 은 "앞 N 바이트 건너뜀", `-p` 는 마지막 사용 바이트까지 자름. `-p` 없으면 `0x8000` 까지 FF 로 채움.

### ② Ghidra 12.1.4 헤드리스 Z80 역어셈블
- `tools/ghidra/DumpDisasm.java`: 올린 블록을 첫 주소부터 흐름 따라 역어셈블하고, 남은 미정의 바이트도 순서대로 역어셈블해서 `주소  바이트  명령` 으로 파일에 씀.
- `tools/ghidra/disasm.sh <rom> <file_offset> <logical_base> <length> <out.txt>` 가 아래 명령을 감쌈(JDK21 을 PATH 앞에 둠 — PATH 의 `java` 는 깨진 mise shim 이라 `JAVA_HOME` 만으로는 Ghidra 런처가 실패: "Unable to prompt user for JDK path, no TTY detected").
```sh
export JAVA_HOME=$HOME/.local/opt/jdk-21.0.12.1+1 PATH=$HOME/.local/opt/jdk-21.0.12.1+1/bin:$PATH
nice -n 15 ~/.local/opt/ghidra_12.1.4_PUBLIC/support/analyzeHeadless <proj_dir> disasm -deleteProject -noanalysis -max-cpu 4 \
  -import "<rom>" -loader BinaryLoader -loader-baseAddr 0x6de8 -loader-fileOffset 0x6de8 -loader-length 0x6a \
  -processor z80:LE:16:default -scriptPath tools/ghidra -postScript DumpDisasm.java <out.txt>
```
- 실행: `tools/ghidra/disasm.sh "original/Kenyuu Densetsu Yaiba (Japan).gg" 0x6de8 0x6de8 0x6a temp/t0b/renderer_6de8_wrapper.txt` → exit 0, 약 4초. 직접 명령 결과(`temp/t0b/renderer_6de8.txt`)와 동일.
- 파일 오프셋 ≠ 논리 주소도 확인: `0x26d0f` → `0xad0f` 로 올리면 첫 바이트 `d1 ae`(=포인터 `$AED1`) 가 `ram:ad0f` 에 나옴(`temp/t0b/slot2_test.txt`).

**§0 대조 (renderer 0x6de8~0x6e51)** — 전부 일치:
| §0 내용 | Ghidra 출력 |
|---|---|
| `HL=ID*2+$AD0F` | `6de8 LD L,A / LD H,0x0 / ADD HL,HL / LD DE,0xad0f / ADD HL,DE` |
| 뱅크 9 `$DCBE`→`$FFFF` | `6df0 LD A,0x9 / 6df2 LD (0xdcbe),A / 6df5 LD (0xffff),A` (글자 루프 `6dfc` 에서 다시 같은 순서) |
| 종결 `0x00` | `6e04 LD A,(HL) / OR A / RET Z` |
| 줄바꿈 `0x6e09~0x6e16` | `6e09 CP 0xa / JR NZ,0x6e17 / PUSH HL / 6e0e LD HL,0x78d4 / LD (0xc1e3),HL / POP HL / JR 0x6e5f` |
| 코드→타일 구간 | `≥0xA6`: `<0xB0` −0x11, 그 외 −0x12. `<0xA6` 은 `6e27` 로: `<0x5B` +0x35, `<0x65` +0x6B, `<0x70` +0x6B, `<0x95` +0x6A, `<0xA0` −0x96 + `INC C`(속성 8→9), 나머지(`0xA0~0xA5`) +0x2B |

추가로 본 것: 줄바꿈은 커서 변수 `$C1E3` 에 `$78D4` 를 쓴다(시작값 `$7854` 는 이 구간에 없음 — unverified). 0x6a 바이트 이후(`0x6e52~`) 는 이번 범위 밖.

## 정리
- 남은 프로세스 없음(`pgrep -af 'ghidra|Mesen'` 비어 있음). 작업 시작 전 CPU 63°C.
