# Verification Playbook

## 목적

- runtime 문서 구조와 registry 연결, 검증 freshness를 확인한다.

## 검증 모드

- `minimal`
- `full`

## 운영 원칙

- 작은 변경에는 `minimal`, 전체 fixture 점검에는 `full`을 사용한다.
- integration layer 문서는 core runtime docs 검증과 별개로 둔다.

## 업데이트 프로토콜

1. runtime docs를 수정한다.
2. `verification_registry.json`의 `last_verified_at`를 갱신한다.
3. `verify`를 실행한다.

## 언제 어떤 모드를 쓰는가

- feature 추가 직후: `full`
- 문서 부분 수정: `minimal`
