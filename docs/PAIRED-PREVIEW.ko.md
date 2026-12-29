# SDAD Protocol과 Inspector 3.3.2 연동 확인

Inspector 3.3.2에는 [SDAD Protocol 3.3.2](https://github.com/LiveTrack-X/spec-driven-ai-development/releases/tag/v3.3.2)의 Doctor가 들어 있다. [포터블 앱](https://github.com/LiveTrack-X/sdad-inspector/releases/tag/v3.3.2)에서 프로젝트를 열면 내장 엔진으로 검사한다. 별도로 Protocol을 내려받거나 프로젝트를 변환할 필요가 없다.

## 앱에서 판단 결과 확인

1. [실측 기준과 실행 기록](VERIFICATION_RECEIPTS.md#measured-criteria)이 연결된 프로젝트를 연다.
2. **검증 기록 읽기 → 기록 검사**에서 해당 기록을 선택한다. 실행 결과와 SPEC의 판단 원칙, 목표, 필수 조건, 기준값과 실측값을 확인한다.
3. 예를 들어 출력이 9바이트에서 5바이트로 줄어 7바이트 이하라는 목표를 달성했어도, 한 행을 잃으면 `lost = 0`을 위반한다. 명령 결과는 `passed`로 남고 측정 결과는 `guard_failed`다. 해당 SPEC이나 로그가 바뀌면 현재 판정은 `unverified`가 된다.

Inspector는 선택한 기록을 읽는다. 등록된 명령을 다시 실행하거나 작업 상태와 승인 여부를 변경하지 않는다.

## 소스에서 두 구현 대조

[소스 실행 준비](../README.ko.md#소스에서-실행하기)를 마친 뒤 Inspector 저장소 루트에서 실행한다. 아래 경로를 신뢰하는 Protocol 3.3.2 소스와 검사할 프로젝트로 바꾼다. 일반 검사에는 내장 엔진을 쓰고, 두 저장소를 대조할 때만 Protocol 소스 전체가 필요하다.

```powershell
$protocol = 'C:\work\spec-driven-ai-development'
$project = 'C:\work\my-project'
python -B -X utf8 -m sdad_inspector inspect $project
python -B -X utf8 scripts/validate_receipt_compatibility.py --protocol-checkout $protocol --check-reviews --check-evaluations
```

비교 도구는 임시 프로젝트에서 실행 기록 47건을 대조하고 그중 19건의 검토 결과를 확인한다. 별도의 실측 시나리오 8건에서는 목표 달성, 목표 미달, 필수 조건 위반, 미확인 판정을 두 구현에서 비교한다. 이 결과만으로 실제 세션의 토큰 절감이나 사용자 수락을 판단할 수 없다.

이전 엔진을 비교하려면 소스 검사 명령에 `--sdad-checkout`과 인증 가능한 [이전 버전](VERSIONING.md)의 경로를 지정한다. 스냅샷은 실제로 실행한 Doctor 버전을 표시한다. 선택한 기록의 비교에는 앱에 내장된 3.3.2 판정 함수를 사용한다.

## 과거 3.3.x 미리보기

이전에 쓰던 `prepare_protocol_preview.py`와 `validate_protocol_preview.py`는 별도 해시로 고정한 개발용 런타임만 다룬다. 당시 18개 사례는 비표준 글머리, 현재 작업과 이력의 경계, 검증 계획 불일치, 간결한 JSON 출력 등을 점검했다. 현재 릴리스의 연동 확인에는 위 명령을 쓴다. 미리보기 해시와 [공식 엔진 해시](SDAD_INTEGRATION_CONTRACT.md)는 용도가 다르다.
