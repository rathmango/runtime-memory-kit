# Runtime Schema

## 공통 원칙

- root map, current runtime, flow, entity를 분리한다.

## 문서 타입

- root_map
- current_runtime
- flow
- entity
- schema
- log
- playbook
- discovery_playbook

## 업데이트 규칙

- runtime-affecting change면 관련 flow/entity/current_runtime를 갱신한다.

## 검증 규칙

- `verify`는 registry와 문서 섹션을 함께 본다.

## 파일 배치 규칙

- `docs/flows/runtime/flows/*`
- `docs/flows/runtime/entities/*`
- `docs/flows/runtime/episodes/*`

