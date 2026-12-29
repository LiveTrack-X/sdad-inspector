![SDAD Inspector 3.3.2 · 읽기 전용 뷰어와 Doctor, 실측 결과](web/public/sdad-inspector-banner.png)

> **언어:** [English](README.md) | **[한국어](README.ko.md)** | [日本語](README.ja.md) | [简体中文](README.zh-CN.md)

# SDAD Inspector

<!-- inspector-source-version -->Source version: `v3.3.2`<!-- /inspector-source-version -->

[![Cross-platform checks](https://github.com/LiveTrack-X/sdad-inspector/actions/workflows/cross-platform.yml/badge.svg)](https://github.com/LiveTrack-X/sdad-inspector/actions/workflows/cross-platform.yml)
[![Latest release](https://img.shields.io/github/v/release/LiveTrack-X/sdad-inspector?label=release)](https://github.com/LiveTrack-X/sdad-inspector/releases/latest)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Sponsor](https://img.shields.io/badge/Sponsor-LiveTrack--X-ea4aaa?logo=githubsponsors)](https://github.com/sponsors/LiveTrack-X)

**SDAD Inspector**는 AI와 함께 개발하는 프로젝트에서 지금 하는 일과 그 근거를 확인하는 읽기 전용 뷰어입니다. 프로젝트 폴더를 열면 요청 원문, 활성 SPEC, 남은 TODO, 검증 기록을 한 화면에서 대조할 수 있습니다. Inspector는 프로젝트 파일을 수정하거나 프로젝트가 선언한 검증 명령을 실행하지 않습니다.

[3.3.2 다운로드](https://github.com/LiveTrack-X/sdad-inspector/releases/tag/v3.3.2) · [SHA256SUMS](https://github.com/LiveTrack-X/sdad-inspector/releases/download/v3.3.2/SHA256SUMS) · [변경 내역](docs/releases/v3.3.2.md) · [SDAD 한국어 가이드](https://github.com/LiveTrack-X/spec-driven-ai-development/blob/v3.3.2/docs/user-guide.ko.md)

## SDAD 3.3으로 작업을 읽는 법

**SDAD**는 **SPEC-Directed AI Development**의 약자입니다. 어떤 결과를 원하는지, 어디까지 바꿔도 되는지, 무엇으로 결과를 확인할지를 저장소에 기록하는 작업 규약입니다. Inspector 3.3.2에는 [SDAD Protocol 3.3.2](https://github.com/LiveTrack-X/spec-driven-ai-development/releases/tag/v3.3.2)의 Doctor가 들어 있어 로컬에서 검사할 수 있습니다.

**3.3.2의 새 기능** · **검증 기록 읽기 → 기록 검사**에서 [실측 결과](docs/VERIFICATION_RECEIPTS.md#measured-criteria)를 확인하세요. 명령 실행 결과와 함께 판단 원칙, 목표값, 지켜야 할 조건, 기준값과 실측값을 보여 줍니다.

**3.3에서 달라진 점**은 요청과 검증을 연결하는 방식입니다. 사용자는 눈으로 확인할 수 있는 결과와 목적, 접근 가능한 범위를 정하고 에이전트는 그 안에서 도구를 고릅니다. 지침을 간소화할 때도 같은 작업으로 전후 결과를 비교하고, 위험이나 수락 기준에 따라 독립 검토를 거칩니다.

예를 들어 “선택한 주문만 CSV로 내보내 주세요”라는 요청이라면 다음과 같이 확인합니다.

| 단계 | 확인할 내용 |
| --- | --- |
| Plan · 계획 | 주문 2건을 선택하면 CSV에도 그 2건만 있어야 합니다. |
| Route · 범위 확인 | 활성 SPEC에서 내보내기 조건을 찾고, 현재 작업 묶음인 패킷의 범위와 테스트를 확인합니다. |
| Implement · 구현 | 현재 TODO와 변경 파일을 대조합니다. Git 기록만으로는 변경 이유를 알 수 없습니다. |
| Verify · 검증 | 실제 CSV의 주문 번호와 행 수를 확인한 테스트 기록을 찾습니다. |
| Report · 보고 | 확인한 결과와 남은 위험을 정리해 소유자가 수락 여부를 판단합니다. |

보호된 작업은 실행 전에 **소유자 승인**이 필요합니다. 다른 세션이나 담당자가 이어서 작업할 때 **핸드오프**를 남깁니다.

### 3.3에서 바로 해 볼 수 있는 일

- **TODO 경고 확인** — Doctor가 누락된 제목과 수정 방법을 보여 줍니다. 예를 들어 `## Active Work`가 빠졌다면 해당 문서를 열어 원문을 확인하고, 외부 편집기에서 보완한 뒤 **다시 검사**를 누르세요. 경고 해소는 문서 구조가 맞아졌다는 뜻입니다. 기능 검증 결과는 **검증 기록 읽기**에서 따로 확인합니다.
- **지침 검토** — 검사가 끝나면 **Rule 5 규칙 제안 → 에이전트 지침 검토**에서 `AGENTS.md` 등 프로젝트에 설치된 지침 파일 하나를 선택하고 **파일 검토**를 누르세요. 규칙 후보가 0개여도 사용할 수 있습니다. 영어·한국어의 일부 표현을 찾아 줄 번호, 이유, 수정 제안을 표시합니다. 문맥을 확인한 뒤 채택 여부를 결정하세요. 검토 결과가 Doctor 판정이나 승인 상태를 바꾸지는 않습니다.
- **수정 요청 작성** — 패킷 목표나 펼친 TODO에서 **이 항목 질문·수정 요청**을 선택하세요. 원하는 변경을 적고 원문과 출처를 확인한 뒤 복사해 에이전트에 전달하세요. 승인 조건은 오른쪽 Inspector 패널에서 따로 확인할 수 있습니다.

> **규칙을 파일로 남기려면** 반복되는 문제나 위험이 큰 실패를 기록한 활성 발견사항을 선택하고 원인, 예방책, 회귀 검증 방법 등 필수 항목을 채우세요. **규칙 추출 → Markdown 미리보기 확인 → 로컬 .md 저장** 순서로 프로젝트 밖에 제안서를 저장합니다. 실제 규칙 채택은 별도 결정입니다.

> **3.3.2 포터블 배포본은 서명과 공증을 받지 않았습니다.** 실행 전 아래 방법으로 압축 파일의 SHA-256을 확인하세요. 조직에서 미서명 앱을 차단하면 정책을 따르세요.

## 3분 만에 시작하기

Python이나 Node.js를 설치할 필요가 없습니다. 각 압축 파일 안에는 런타임, UI,
SDAD 3.3.2 엔진을 담은 포터블 실행 파일 하나가 들어 있습니다.

1. [`v3.3.2` 릴리스](https://github.com/LiveTrack-X/sdad-inspector/releases/tag/v3.3.2)를 엽니다.
2. 내 컴퓨터에 맞는 압축 파일과 `SHA256SUMS`를 받습니다.
3. 아래 방법으로 해시를 확인합니다.
4. 압축을 풀고 실행 파일을 엽니다.
5. 안내가 표시되면 `sdad-state.yaml`이 있는 프로젝트 루트를 고릅니다.

| 컴퓨터 | 받을 파일 | 압축 안의 실행 파일 |
| --- | --- | --- |
| Windows x64 | [`SDAD-Inspector-3.3.2-windows-x64.zip`](https://github.com/LiveTrack-X/sdad-inspector/releases/download/v3.3.2/SDAD-Inspector-3.3.2-windows-x64.zip) | `SDAD-Inspector.exe` |
| macOS Apple Silicon | [`SDAD-Inspector-3.3.2-macos-arm64.tar.gz`](https://github.com/LiveTrack-X/sdad-inspector/releases/download/v3.3.2/SDAD-Inspector-3.3.2-macos-arm64.tar.gz) | `SDAD-Inspector` |
| Linux x64 | [`SDAD-Inspector-3.3.2-linux-x64.tar.gz`](https://github.com/LiveTrack-X/sdad-inspector/releases/download/v3.3.2/SDAD-Inspector-3.3.2-linux-x64.tar.gz) | `SDAD-Inspector` |

**Linux x64** · 3.3.2 포터블 파일은 glibc 2.43 이상이 필요합니다. Ubuntu 26.04.1에서 실행을 확인했습니다. Ubuntu 24.04에서는 [소스의 브라우저 모드나 CLI](docs/CROSS_PLATFORM.md#linux-compatibility)를 사용하세요.

현재 릴리스에 없는 아키텍처(예: Intel Mac)는 지원된다고 가정하지 마세요. 소스
실행은 가능할 수 있지만, 공개 릴리스의 빌드·스모크 근거에는 포함되지 않습니다.

### Windows에서 해시 확인

압축 파일과 `SHA256SUMS`가 같은 폴더에 있을 때 PowerShell에서 실행합니다.
마지막 결과가 `True`여야 합니다.

```powershell
$archive = Get-Item .\SDAD-Inspector-3.3.2-windows-x64.zip
$expected = (Select-String .\SHA256SUMS -Pattern $archive.Name).Line.Split()[0]
$actual = (Get-FileHash $archive -Algorithm SHA256).Hash.ToLower()
$actual -eq $expected
```

### macOS에서 해시 확인

```bash
grep 'macos-arm64' SHA256SUMS | shasum -a 256 -c -
```

### Linux에서 해시 확인

```bash
grep 'linux-x64' SHA256SUMS | sha256sum -c -
```

macOS/Linux에서 실행 권한이 없다는 메시지가 나오면 압축을 푼 실행 파일에만
권한을 줍니다.

```bash
chmod +x ./SDAD-Inspector
./SDAD-Inspector /path/to/your-project
```

Windows에서는 더블클릭하거나 프로젝트 경로를 인수로 줄 수 있습니다.

```powershell
.\SDAD-Inspector.exe "C:\path\to\your-project"
```

### 현재 소스의 시작 방식

Inspector 창이 먼저 열립니다. 이전에 열었던 유효한 프로젝트가 있으면 가장 최근
항목을 자동으로 불러옵니다. 처음 실행한 컴퓨터에서는 Inspector UI가 나타난 뒤
앱 안의 프로젝트 선택 창을 보여 줍니다. 운영체제 폴더 선택 창은 **찾아보기**를
눌렀을 때만 열립니다. 이후에는 상단 폴더 버튼으로 언제든 프로젝트를 바꿀 수 있습니다.

## 화면은 이렇게 읽으면 됩니다

![Inspector 3.3.2에서 명령 성공과 한 행 누락으로 인한 필수 조건 위반을 구분하는 화면](docs/assets/sdad-inspector-overview-ko.png)

*Inspector 3.3.2에서 예제 JSON 내보내기 기록을 열었습니다. 명령은 성공했고 출력은 9바이트에서 5바이트로 줄었지만, 한 행을 잃어 필수 조건을 위반했습니다.*

- **개요** — 프로젝트에 요청과 AI 해석이 기록돼 있으면 먼저 두 내용을 대조하세요. TODO는 현재 항목, 그 밖의 남은 일, 체크한 일, 보류한 일로 나뉩니다. 항목을 펼치면 세부 내용과 출처가 보입니다.
- **검증과 재개** — 직접 읽은 검증 기록 두 건을 비교할 수 있습니다. 재개 비교를 사용하려면 현재 검사 결과를 기준점으로 저장하세요. 이후 검사로 기준점이 자동 교체되지는 않습니다.

- **상단 바** — 현재 프로젝트와 선택한 SDAD 엔진을 확인하고, 수동/AUTO 15초
  재검사, 폴더 열기, 경로 복사, 언어, 테마, 90–150% UI 확대/축소를 조작합니다.
  기본 크기는 110%이며 `Ctrl/Cmd` + `+`, `-`, `0` 단축키도 지원합니다.
- **왼쪽 저장소 패널** — 상태, 활성 SPEC, 활성 패킷, TODO, 개발 흐름, Rule 5
  제안, 연결된 문서, 발견사항으로 바로 이동합니다.
- **가운데 작업 공간** — 패킷 목표와 상태, 남은 일/완료된 일, 관찰된 변경 파일,
  최근 커밋, 핸드오프를 함께 봅니다.
- **개발 흐름** — 공식 `Plan → Route → Implement → Verify → Report` 순서와 조건부
  Owner Gate/Handoff를 구분합니다. 명시된 현재 TODO가 있으면 해당 공식 단계만
  강조하고, 실제로 읽은 근거 문서를 클릭해 읽기 전용 뷰어에서 열 수 있습니다.
- **오른쪽 Inspector** — 선택한 값의 권한 근거, 관찰값, 원본 경로, 검사 시각,
  관련 발견사항과 안전한 읽기 전용 동작을 보여 줍니다.
- **증거 항목** — 출처 메타데이터를 먼저 보여 주고 바로 아래에서 범위가 제한된
  원문 본문을 읽을 수 있습니다. Doctor/스냅샷은 JSON, 상태는 YAML, 저장소 문서는
  안전한 Markdown 뷰어로 표시합니다.

표시된 Git 변경이나 커밋은 관찰 근거일 뿐입니다. Inspector는 “이 파일은 어느
단계 때문에 바뀌었다”거나 “작업이 몇 퍼센트 끝났다”고 추측하지 않습니다.

## 어떤 SDAD에 붙여 쓸 수 있나요?

[SDAD Protocol](https://github.com/LiveTrack-X/spec-driven-ai-development)을
도입했고 저장소 루트에 `sdad-state.yaml`이 있는 프로젝트라면 연결할 수 있습니다.
SDAD 프레임워크 저장소만 보는 도구가 아니라, SDAD 방식으로 운영하는 실제 제품
저장소를 읽는 도구입니다.

| 계약 | 3.3.2 |
| --- | --- |
| 내장 엔진 | SDAD Protocol `3.3.2`, 릴리스 커밋 `b5f99ee` |
| 기본 프로토콜 어댑터 | `official-sdad-3` |
| Doctor 호환성 검증 | 공개 릴리스 3.2.1~3.2.4와 3.3.0~3.3.2에서 얻은 보고서 34개 |
| SDAD state schema | 1, 2 |
| Doctor report schema | 1, 2 |
| Inspector snapshot schema | 2 |
| 프로젝트 시작점 | 루트 `sdad-state.yaml` |
| 의도/권한 기준 | state가 선언한 단일 `active_spec` |

### Inspector와 SDAD 엔진은 분리되어 있습니다

Inspector UI와 loopback 서버는 특정 SDAD 버전의 파일 규칙을 직접 해석하지
않습니다. 명시적으로 선택된 **프로토콜 어댑터**가 엔진 인증, Doctor 실행 인수,
report/state 스키마 정규화, 제어 파일 경로, 근거 문서와 선택적 Rule 5 기능을
Inspector snapshot schema 2로 변환합니다. UI는 스냅샷 외에 문서와 선택한 검증 기록도 로컬 서비스에서 읽습니다.

3.3.2 소스에는 인증된 Doctor가 포함되어 있습니다. 이전 버전과 비교할 때는 소스 검사 명령에 `--sdad-checkout /path/to/checkout`을 붙여 인증된 3.2.1~3.2.4 또는 3.3.0~3.3.1 체크아웃을 지정할 수 있습니다. 스냅샷에는 실제 사용한 엔진이 기록됩니다. 다른 SDAD 계열을 연결하려면 다음 조건을 갖춘 어댑터가 필요합니다.

- `ProtocolAdapter` 계약을 구현한, 운영자가 설치한 Python 코드
- 지원 엔진·report/state 스키마와 제어 경로의 명시적 선언
- `register_protocol_adapter(...)`를 통한 프로세스 로컬 등록
- 실행 시 `--protocol-adapter <adapter-id>` 또는 Python API의 명시적 선택

검사 대상 저장소가 어댑터 이름이나 Python 경로를 써서 코드를 자동 로드하게 만들
수는 없습니다. 이 제한은 문서를 여는 행위가 코드 실행 권한으로 바뀌지 않게 하는
보안 경계입니다. 공개 확장 계약과 최소 구현 예시는
[`docs/SDAD_INTEGRATION_CONTRACT.md`](docs/SDAD_INTEGRATION_CONTRACT.md)에 있습니다.

가장 알아보기 쉬운 프로젝트 구조는 다음과 같습니다.

```text
your-project/
├─ sdad-state.yaml              # Inspector가 가장 먼저 읽는 실행 상태
├─ SPEC/
│  └─ SPEC-COMPLETE.md          # state가 지정한 현재 의도
├─ docs/
│  ├─ INDEX.md                  # 이 예시에서 Doctor가 요구하는 문서 안내 파일
│  └─ TODO-Open-Items.md        # 현재 패킷 TODO
├─ review-findings.md           # 열려 있는 발견사항
└─ ...your product source and tests
```

[예제 프로젝트](tests/fixture-projects/state-v2)처럼 [docs/INDEX.md](tests/fixture-projects/state-v2/docs/INDEX.md)를 포함해 위의 문서 네 개를 준비하세요. 아래 날짜, 작업, 검증 명령과 경로는 프로젝트에 맞게 바꾸세요. `sdad-state.yaml`의 예입니다.

```yaml
version: 2
updated: 2026-12-13
scale: standard
execution_scope: packet
active_spec: SPEC/SPEC-COMPLETE.md
active_packet:
  id: APP-001
  objective: 선택한 주문만 CSV로 내보낸다.
  status: in_progress
validation_for: APP-001
owner_gates: []
validation:
  - command: python -m unittest tests.test_export
    proves: 내보낸 주문 번호와 행 수가 선택한 주문과 일치한다.
routed_docs:
  - docs/TODO-Open-Items.md
  - review-findings.md
```

### 현재 작업과 단계 표시 방법

같은 패킷 ID를 사용해 `docs/TODO-Open-Items.md`에 두 제목을 영문 그대로 유지하세요.

```markdown
## Active Work

- [ ] [packet:APP-001] [phase:Implement] [current] 선택한 주문 번호로 CSV 행을 필터링한다.

## Release / Production Readiness

이번 작업에는 배포가 없습니다.
```

`[current]`와 `[phase:…]`는 Inspector의 선택적 표시입니다. TODO를 온전히 읽었고 활성 패킷의 보류되지 않은 열린 현재 항목들이 한 단계에 일치할 때만 강조합니다. 단계가 빠지거나 충돌하면 추측하지 않습니다. `routed_docs`에 등록해도 실행이나 변경 권한이 생기지 않습니다.

## 자동 제품 업데이트

포터블 릴리스 앱은 시작할 때와 실행 중 6시간마다 제품 업데이트를 확인합니다.
업데이트가 있으면 다음 순서가 자동으로 진행됩니다.

1. `LiveTrack-X/sdad-inspector`의 공식 GitHub Releases API만 확인합니다.
2. 현재보다 새롭고 게시가 끝난 **immutable release**만 선택합니다.
3. 현재 OS/아키텍처와 정확히 일치하는 자산 하나를 백그라운드에서 받습니다.
4. GitHub가 제공한 SHA-256 digest, 크기, 다운로드 호스트, 압축 형식, 내부 파일
   이름과 개수를 검증합니다.
5. 검사가 진행 중이 아니면 10초 카운트다운 뒤 검증된 새 실행 파일의 복사본을
   업데이트 헬퍼로 실행합니다.
6. 헬퍼가 현재 앱 종료를 기다리고 이전 실행 파일 하나를 `.previous`로 보관한 뒤,
   현재 포터블 실행 파일을 원자적으로 교체하고 같은 프로젝트를 다시 엽니다.

새 앱이 정상적으로 시작되면 인증된 UI가 성공 핸드오프를 한 번 확인하고, 현재
실행 파일과 정확히 짝이 맞는 `.previous` 백업과 성공 표식을 정리합니다. 완료
알림은 닫을 수 있고 잠시 뒤 자동으로 사라지므로 다음 실행에서 반복되지 않습니다.

상단 알림에서 **나중에**를 누르면 이번 실행의 자동 재시작을 미룰 수 있습니다.
교체가 실패하면 가능한 경우 이전 파일을 복원하고 이전 앱을 다시 엽니다. 실패한
교체 뒤에는 재시작 루프를 막기 위해 자동 재시도를 중지하며, 사용자가 **다시
시도**를 눌러야 합니다.

이 기능은 **Inspector 제품 실행 파일만** 업데이트합니다. 새 실행 파일에는 해당
릴리스가 선언한 번들 엔진이 포함됩니다. 엔진을 별도로 내려받거나 검사 대상 프로젝트를
마이그레이션·수정하지 않습니다. 소스 실행과 브라우저 모드는
자기 파일을 교체하지 않습니다.

[Windows x64에서 3.3.1을 3.3.2로 업데이트](docs/VERSIONING.md#update-and-compatibility-limits)해 확인했습니다. 즉시 재시작과 자동 재시작 모두 새 앱에서 같은 프로젝트가 다시 열렸습니다.

## Inspector가 하는 일 / 하지 않는 일

### 하는 일

- 선택한 엔진의 인증된 SDAD Doctor를 별도 프로세스로 실행하고 실제 exit code와 JSON 근거를
  보존합니다.
- 현재 SPEC·패킷·TODO·발견사항·owner gate·선언된 검증·Git 관찰값을 한 화면에
  정규화합니다.
- 한국어/English/日本語/简体中文, 라이트/다크, 넓은 화면/좁은 화면에서 같은 React UI를 사용합니다.
- 검사 대상 밖의 사용자가 고른 위치에 redacted HTML 보고서를 만들 수 있습니다.
- 완전한 발견사항을 미리 본 뒤 확인했을 때만 비활성 Rule 5 Markdown 제안을 외부
  경로에 저장합니다.

### 하지 않는 일

- 프로젝트가 선언한 검증 명령 실행
- 프로젝트 소스, SPEC, state, TODO 자동 수정
- 별도의 SDAD 엔진 자동 다운로드 또는 프로젝트 마이그레이션
- 저장소 Markdown 안의 HTML/스크립트 실행
- 일반 JavaScript→Python 또는 임의 파일시스템 브리지 제공
- 텔레메트리 전송

최근 프로젝트 최대 6개와 언어, 테마, 확대 비율은 사용자별 앱 설정에 저장됩니다. 패널 너비와 재검사 모드는 브라우저 주소별로 저장되므로 포트가 바뀌면 달라질 수 있습니다. 저장한 정정 요청과 비교 기준점도 검사 대상 밖에서 관리합니다.

## 다른 컴퓨터에서 실행되지 않을 때

### `Failed to load Python DLL ... _internal\python313.dll`

이 메시지는 현재 single-file 릴리스가 아니라 예전 one-folder 빌드의 실행 파일만
복사했거나 압축을 일부만 푼 경우에 발생합니다. 현재 릴리스는 CPython 3.12 기반의
단일 실행 파일이며 옆에 `_internal` 폴더가 필요하지 않습니다.

1. 기존 복사본과 `_internal` 폴더를 섞어 쓰지 않습니다.
2. 공식 `v3.3.2` 자산을 새 폴더에 다시 받습니다.
3. `SHA256SUMS`를 확인합니다.
4. 압축 속 실행 파일 하나를 꺼내 그 파일을 실행합니다.

그래도 같은 경로가 보인다면 바탕 화면/작업 표시줄 바로가기가 이전 실행 파일을
가리키는지 확인하세요.

### Windows 탐색기에 예전 파이썬 아이콘이 보임

`v3.3.2`의 EXE에는 SDAD Inspector 로고와 제품 버전 정보가 들어 있습니다. 다만
Windows 탐색기는 실행 파일의 전체 경로를 기준으로 아이콘을 캐시하기 때문에, 같은
폴더의 같은 `SDAD-Inspector.exe`를 수동 교체하면 실행 전에는 예전 PyInstaller
아이콘이 남아 있을 수 있습니다.

1. `v3.3.2`를 한 번 실행합니다. 정상적인 Windows 포터블 시작은 현재 EXE의 정확한
   경로와 아이콘 연결을 셸에 다시 알립니다.
2. 바탕 화면을 선택하고 <kbd>F5</kbd>를 눌러 표시를 새로 고칩니다.
3. 파일 **속성 → 자세히**에서 제품 이름 `SDAD Inspector`, 제품 버전 `3.3.2`를
   확인합니다.
4. 실행 전부터 확인해야 한다면 릴리스 압축을 새 폴더에 풀어, 캐시 이력이 없는
   경로의 아이콘을 비교합니다.

자동 업데이트도 검증된 교체 직후 같은 경로 갱신을 요청합니다. 이 새로 고침은
표시 전용이며, 실패해도 프로그램 시작·업데이트 성공·롤백을 막지 않습니다. 아이콘
표시는 실행 파일의 동작이나 SHA-256 검증 결과와 별개입니다.

### 창이 열리지 않음

- **Windows:** OS WebView2 런타임이 필요합니다. 최신 Windows에는 대개 포함되어
  있지만 제거된 환경이라면 조직 정책에 따라 설치해야 합니다.
- **macOS:** 현재 공개 자산은 Apple Silicon arm64이며 unsigned입니다. Gatekeeper
  정책이 허용하지 않으면 보호를 우회하지 말고 소스 모드를 사용하세요.
- **Linux:** 그래픽 데스크톱, EGL/GL/XCB 계열 런타임, 실행 가능한 임시 파일시스템이
  필요합니다. 자세한 CI 기준은 [`docs/CROSS_PLATFORM.md`](docs/CROSS_PLATFORM.md)에
  있습니다.

## 소스에서 실행하기

HTML 보고서(`report`)가 필요하면 아래 태그 복제 단계 대신 [수정된 소스 ZIP](https://github.com/LiveTrack-X/sdad-inspector/archive/629fb11fd04a8f7529f6c41f52dbdc47645dfa46.zip)을 풀고 해당 폴더에서 시작하세요. 원본 태그에는 HTML을 저장한 뒤 JSON 요약을 출력할 때 오류로 종료되는 문제가 있습니다.

Git, Python 3.10 이상, Node.js 22.x(22.13.0 이상)을 준비하세요. 포터블 빌드에는 CPython 3.12가 필요합니다. 소스에 3.3.2 엔진이 포함되어 있습니다.

```bash
git clone --branch v3.3.2 --depth 1 https://github.com/LiveTrack-X/sdad-inspector.git
cd sdad-inspector
```

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[desktop,build]"
npm --prefix web ci
npm --prefix web run build
sdad-inspector desktop
```

### macOS / Linux

Linux에서는 [그래픽 환경과 시스템 라이브러리](docs/CROSS_PLATFORM.md)도 필요합니다.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[desktop,build]"
if [ "$(uname -s)" = Linux ]; then
  python -m pip install "pywebview[qt]>=5.4,<7"
fi
npm --prefix web ci
npm --prefix web run build
sdad-inspector desktop
```

실행 시 `desktop` 뒤에 프로젝트 경로를 지정할 수 있습니다. 생략하면 최근 프로젝트를 복원하거나 폴더 선택 화면을 엽니다.

### 브라우저 UI

```bash
sdad-inspector serve /path/to/your-project
```

서버는 `127.0.0.1`에만 바인딩되고 매 실행마다 새 세션 토큰을 사용합니다. Host와
Origin을 확인하고 API 응답에 `no-store`를 적용합니다.

### Snapshot JSON

```bash
sdad-inspector inspect /path/to/your-project --pretty
```

### Redacted HTML 보고서

출력 경로는 검사 대상 프로젝트 밖이어야 합니다.

```bash
sdad-inspector report /path/to/your-project \
  --output /path/outside-project/sdad-report.html \
  --redact-paths --redact-evidence
```

소스/브라우저 실행에서는 자동 제품 업데이트가 비활성화됩니다. 새 버전을 쓰려면
Git checkout과 의존성을 직접 갱신하세요.

## 구조와 보안 경계

```mermaid
flowchart LR
    P["선택한 SDAD 저장소\n읽기 전용 bounded input"]
    A["명시적 ProtocolAdapter\n엔진·규칙·경로 정규화"]
    E["선택된 SDAD Doctor\n별도 프로세스"]
    R["보존된 Doctor raw JSON"]
    N["Inspector core\nsnapshot schema 2"]
    S["인증된 loopback API\nHost/Origin/token/no-store"]
    U["React UI\n브라우저 + pywebview"]
    G["공식 immutable GitHub release\nexact asset + SHA-256"]
    H["업데이트 helper\nbackup → replace → relaunch"]
    P --> A
    A --> E --> R --> A
    A --> N --> S --> U
    G --> H --> U
```

프로젝트 정보는 선택된 어댑터를 지나 한 방향으로 snapshot에 들어옵니다. UI는
엔진 구현, 일반 파일시스템이나 Python 브리지를 받지 않습니다. 저장소는 어댑터
코드를 선택하거나 로드할 수 없습니다. 제품 업데이트 경로는 프로젝트 읽기·SDAD
엔진 경로와 분리되어 있고, 정해진 GitHub 저장소·자산·staging·실행 파일만
다룹니다.

```text
sdad_inspector/       Python core, protocol registry/adapters, loopback server, desktop, updater
web/                  React/Vite 공용 UI와 실제 로고 자산
scripts/              공개 경계, 브라우저, 네이티브, 릴리스 검증
packaging/            PyInstaller one-file 및 OS 아이콘
tests/                Python/프런트엔드 회귀와 SDAD 호환 fixture
docs/                 공개 연동·플랫폼·디자인·현지화·릴리스 문서
.github/workflows/    3개 OS 지속 검증과 tagged 정식 릴리스
```

더 자세한 공개 문서:

- [`README.md`](README.md) — 기본 영문 안내
- [`README.ko.md`](README.ko.md) — 이 한국어 안내
- [`README.ja.md`](README.ja.md) — 일본어 사용 안내
- [`README.zh-CN.md`](README.zh-CN.md) — 중국어 간체 사용 안내
- [`docs/SDAD_INTEGRATION_CONTRACT.md`](docs/SDAD_INTEGRATION_CONTRACT.md) — 엔진,
  report/state schema 호환성
- [`docs/CROSS_PLATFORM.md`](docs/CROSS_PLATFORM.md) — OS별 어댑터와 근거 한계
- [`docs/RELEASING.md`](docs/RELEASING.md) — 버전 원본, 같은 커밋의 검증 후보 게시,
  태그 불변성과 재시도 범위
- [`docs/DESIGN_SYSTEM.md`](docs/DESIGN_SYSTEM.md) — 화면 구조, 토큰, 컴포넌트,
  반응형 동작
- [`docs/LOCALIZATION.md`](docs/LOCALIZATION.md) — 네 가지 UI 언어와 원문 근거 경계
- [`docs/VERSIONING.md`](docs/VERSIONING.md) — 공통 버전 번호와 각 저장소의 발행 조건
- [`docs/releases/v3.3.2.md`](docs/releases/v3.3.2.md) — 현재 공개 릴리스
- [검증 기록 연결과 비교](docs/VERIFICATION_RECEIPTS.md) · [정정 이력과 초안 복구](docs/CORRECTION_HISTORY.md)
- [SDAD와 Inspector에서 같은 실측 결과 확인하기](docs/PAIRED-PREVIEW.ko.md)
- [3.2.4 릴리스 기록](docs/releases/v3.2.4.md) · [전체 변경 기록](docs/releases/)

## 빌드와 검증

로컬 unsigned one-file 빌드는 공식 CPython 3.12와 제품 버전이 일치하는 인증된
SDAD 엔진으로 실행합니다.

```bash
npm --prefix web run build
python scripts/build_native.py
python scripts/smoke_native.py tests/fixture-projects/state-v2
```

저장소 루트에서 실행하는 로컬 검증 항목입니다.

```bash
python scripts/release_metadata.py --check
python scripts/validate_public_repository.py
python scripts/validate_release.py
python scripts/validate_sdad_compatibility.py --runtime sdad_inspector/bundled_engine
python -m unittest discover -s tests -v
npm --prefix web run typecheck
npm --prefix web test -- --run
npm --prefix web run build
python scripts/validate_browser_contract.py
python scripts/validate_static_report.py
python scripts/validate_native_contract.py
python scripts/build_native.py --check
```

일반 `cross-platform.yml`은 Windows, macOS, Linux에서 소스·UI·네이티브 빌드와
직접 실행 스모크를 수행하고, 별도 깨끗한 runner가 내려받은 압축을 다시 검사하고
실행합니다. 이 단기 CI 자산은 릴리스가 아닙니다.

태그 워크플로우는 같은 커밋의 main 검증 후보를 선택하고,
버전·압축 해시를 대조한 뒤 내려받은 실행 파일의 스모크를 다시 수행합니다.
실행 파일을 다시 빌드하지 않으며, 모든 검증을 통과한 세 플랫폼 압축·체크섬·
후보 출처 manifest를 GitHub attestation과 함께 게시합니다. 기존 태그와 릴리스는
덮어쓰지 않습니다. 버전 원본·보관 기간·재시도 절차는
[릴리스 유지보수 안내](docs/RELEASING.md)를 참고하세요. [3.3.2 배포 검사](https://github.com/LiveTrack-X/sdad-inspector/actions/runs/52549539750)에서는 세 운영체제 모두 공개 압축 파일을 다시 내려받아 해시를 대조하고 실행했습니다. 원본 커밋과 빌드 번호, 파일별 해시는 [배포 파일 목록](https://github.com/LiveTrack-X/sdad-inspector/releases/download/v3.3.2/candidate-manifest.json)에서 확인할 수 있습니다.

## 현재 릴리스의 한계

- installer, code signing, notarization, package registry, 안정 버전 지원 보증이 없습니다.
- automatic product update가 포함되어 있지만 unsigned 포터블 범위입니다. 공식
  immutable release와 digest를 검증하고 이전 실행 파일 하나를 보관해도, 서명된
  installer의 upgrade/uninstall/복구 보증을 대신하지 않습니다.
- GitHub-hosted runner의 정확한 빌드·스모크 결과는 모든 OS 버전, 보안 정책, GPU,
  디스플레이 서버와 데스크톱 환경을 일반적으로 보증하지 않습니다.
- PyInstaller one-file 앱은 시작할 때 임베디드 런타임을 OS 임시 디렉터리에 풉니다.
  Linux 임시 파일시스템이 `noexec`이면 현재 검증 범위 밖입니다.
- 실행 파일은 Python과 앱 의존성을 포함하지만 OS 웹뷰/디스플레이 구성요소까지
  내장하지 않습니다.
- Inspector는 SDAD 편집기나 자율 수리 도구가 아닙니다.

## 라이선스와 후원

SDAD Inspector는 [MIT License](LICENSE)로 제공됩니다. 프로젝트가 도움이 되었다면
[GitHub Sponsors](https://github.com/sponsors/LiveTrack-X)에서 유지보수를 후원할 수
있습니다. 후원 여부는 라이선스, 지원 범위, 릴리스 근거를 바꾸지 않습니다.

문제를 제보할 때는 Inspector 버전, OS/아키텍처, SDAD 버전, Doctor exit code,
재현 순서를 적어 주세요. 비밀값, `.env`, 고객 원본 데이터, 비공개 저장소 내용은
첨부하지 마세요.
