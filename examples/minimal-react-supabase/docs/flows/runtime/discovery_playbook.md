# Discovery Playbook

## 목적

- 코드와 live inventory 기준으로 아직 feature에 등록되지 않은 runtime surface를 찾는다.

## runtime surface 정의

- page
- admin component
- inventory 기반 live surface

## discovery 모드

- `targeted`
- `full`

## 운영 원칙

- 새 surface는 feature registry에 먼저 등록한다.
- parked surface는 inventory에 남기되 runtime include에서는 제외한다.

## 새 feature 등록 프로토콜

1. `feature_registry.json`에 feature를 추가한다.
2. `update_map.json`에 대응 rule을 추가한다.
3. 필요하면 `scaffold`로 flow/entity 문서를 만든다.

