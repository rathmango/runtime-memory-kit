# Verification Playbook

## 목적

- runtime 문서가 구조적으로 유효한지와 검증 freshness를 점검한다.

## 검증 모드

- `minimal`
- `full`

## 운영 원칙

- 작은 변경에는 `minimal`, 전체 drift 점검에는 `full`을 사용한다.

## 업데이트 프로토콜

1. 문서를 수정한다.
2. `verification_registry.json`의 `last_verified_at`를 갱신한다.
3. `verify`를 실행한다.

## 언제 어떤 모드를 쓰는가

- pre-commit 또는 pre-push: `minimal`
- 전체 stale audit: `full`

