# Discovery Playbook

## 목적

- custom scan root와 inventory surface가 feature registry에 모두 매핑되는지 확인한다.

## runtime surface 정의

- next page
- UI shell
- API surface
- worker runtime
- ops entrypoint
- inventory surface

## discovery 모드

- `targeted`
- `full`

## 운영 원칙

- broad preset으로 시작해도 실제 프로젝트에는 precise scan root로 좁힌다.
- 외부 queue/db는 inventory surface로 남기고 feature registry로 커버한다.

## 새 feature 등록 프로토콜

1. `feature_registry.json`에 feature를 추가한다.
2. `update_map.json`에 대응 rule을 추가한다.
3. 필요하면 `scaffold`로 flow/entity 초안을 만든다.
