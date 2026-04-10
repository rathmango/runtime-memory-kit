# Runtime Schema

## 공통 원칙

- root map, current runtime, flow, entity를 분리한다.
- runtime truth와 external operation memory를 섞지 않는다.

## 문서 타입

- root_map
- index
- current_runtime
- flow
- entity
- schema
- log
- playbook
- discovery_playbook

## 업데이트 규칙

- runtime-affecting change면 관련 flow/entity/current_runtime를 갱신한다.
- deploy wrapper 같은 integration layer를 추가해도 core runtime docs는 현재 서비스 구조 위주로 유지한다.

## 검증 규칙

- `verify`는 registry 연결, section, stale 상태를 본다.
- `discover`는 custom scan root와 inventory surface coverage를 본다.

## 파일 배치 규칙

- `docs/flows/runtime/flows/*`
- `docs/flows/runtime/entities/*`
- `docs/flows/runtime/episodes/*`
