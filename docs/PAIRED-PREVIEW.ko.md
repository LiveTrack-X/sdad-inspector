# SDAD 3.3.x와 Inspector 공동 미리보기

이 문서는 두 저장소에서 개발 중인 변경을 함께 확인하는 방법을 다룬다. 공개된 앱은 그대로 사용할 수 있다.
기본 엔진은 3.3.0이다. 소스에서 별도 경로를 선택해야 새 Doctor가 실행된다.

## 실행

Inspector 소스의 Python 의존성과 웹 의존성을 설치한 환경에서 Inspector 루트를 작업 폴더로 쓴다.
아래 PowerShell 예시에서 두 저장소 밖에 있는 기존 상위 폴더와 아직 없는 출력 폴더를 사용한다.

```powershell
$protocol = 'C:\work\spec-driven-ai-development'
$runtime = 'C:\work\sdad-33-preview'
$project = 'C:\work\my-project'
python -B -X utf8 scripts/prepare_protocol_preview.py --protocol-checkout $protocol --output $runtime
python -B -X utf8 scripts/validate_protocol_preview.py --preview $runtime
python -B -X utf8 -m sdad_inspector inspect $project --sdad-checkout $runtime
npm --prefix web run build
python -B -X utf8 -m sdad_inspector serve $project --sdad-checkout $runtime --web-root web/dist
```

브라우저 상단의 엔진 표시에서 `SDAD 3.3.x preview`를 확인한다. 서버는 로컬 주소에서 열리며 터미널의 Ctrl+C로 종료한다.
프로젝트를 읽어 진단하며 등록된 검증 명령을 실행하지 않는다. 일반 실행에서는 최근 프로젝트 등 앱 설정을 사용자 프로필에 기록할 수 있다.
공개 엔진으로 돌아갈 때는 `--sdad-checkout` 옵션을 생략한다.

[준비 스크립트](../scripts/prepare_protocol_preview.py)는 내장 엔진의 파일 목록에서 Python 파일과 LICENSE를 골라 복사한다.
[엔진 확인 코드](../sdad_inspector/engine.py)가 미리 고정한 SHA-256과 일치해야 실행된다.
이 후보의 런타임 해시는 `f79919f2d34b98cf1f154104a95706153fee22bb5e0c43d00f1fad596fd8b8c5`이다.
배포용 해시와 독립적이며, 수정한 후보가 거부되면 먼저 소스 변경을 검토한다. 배포 패키지에는 이 후보를 넣을 수 없다.
이전 미리보기를 덮어쓰지 않는다. 이미 준비한 런타임은 검증 단계부터 다시 쓸 수 있다.

## 함께 검증하는 내용

- **P0**에서 비표준 글머리 네 종류를 TODO와 Critical 검토 항목에 각각 적용한다.
  Doctor가 형식 문제를 진단하고 Inspector가 해당 합계를 미확인으로 취급하는지 본다.
  상위·동급 제목 뒤의 이력과 코드 블록의 예시는 현재 작업에서 제외한다.
  상태 경로와 내용이 읽는 중 바뀌는 경우는 [별도 회귀 검사](../tests/test_ledger_integrity.py)에서 다룬다.
- **P1**에서 현재 작업과 `validation_for`가 다르면 명령이 성공했어도 두 ID와 경고를 보인다.
  같은 ID라는 사실만으로 새 요구까지 검증됐다고 판단할 수 없다.
  [공동 검사](../scripts/validate_protocol_preview.py)는 위의 표기·경계 사례와 함께
  완료된 TODO와 근거를 활성 절에서 이력으로 옮기기 전후, 경고 25개에 중대한 오류 1개가 섞인 경우,
  검증 계획 불일치, `routed_docs` 및 `docs/INDEX.md` 비대화 예산 경고까지 총 18건을 검사한다.
  원래 JSON과 `--compact-json`을 복원한 값의 필드·순서 및 strict 종료 코드를 비교하고, 검사 전후 프로젝트 경로와 파일 내용을 대조한다.
- **P2**는 실제 작업의 정정·취소·재개에 관한 비교다. 이 검사는 사용자 수락이나 실제 세션 비용 절감의 근거로 쓰지 않는다.

실행 기록을 두 구현으로 대조할 때는 전체 Protocol 소스 경로를 쓴다.

```powershell
python -B -X utf8 scripts/validate_receipt_compatibility.py --protocol-checkout $protocol --check-reviews
```

정식 전환은 [버전 정책](VERSIONING.md)을 따른다. 미리보기에서 사용한 해시를 공개 릴리스의 해시로 재사용하지 않는다.
