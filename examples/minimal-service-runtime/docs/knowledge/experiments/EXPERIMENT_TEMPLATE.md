---
kind: experiment
status: active
# optional closeout metadata:
# delivery_status: implemented_local
# deployment_status: pending
# migration_status: pending
# delivery_updated_at: 2026-04-11T12:34:56+09:00
last_confirmed_at: YYYY-MM-DD
sources:
  - current_focus.md
# change_paths:
#   - api/main.py
# commits:
#   - <sha>
---

# Experiment Template

## Problem

- 무엇이 문제였는지 적는다.

## Hypothesis

- 어떤 변화가 도움이 될지 적는다.

## Change

- 실제로 바꾼 것과 본 것을 적는다.

## Evidence

- 로그, 테스트, UI observation 같은 근거를 적는다.

## Outcome

- 결과가 어땠는지 적는다.

## Delivery Lifecycle

- local only / committed / pushed / deployed / migrated 상태를 적는다.

## Promoted Rule Or Rejection

- durable rule로 승격할 것인지, 기각할 것인지 적는다.
