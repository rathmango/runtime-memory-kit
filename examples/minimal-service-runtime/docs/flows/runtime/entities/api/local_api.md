# Entity: local api

## Entity Type

- api_surface

## Role

local health endpoint를 노출한다.

## Upstream

- operator console

## Downstream

- health caller

## Reads

- process state

## Writes

- response body

## Emits / Side Effects

- health JSON response

## Canonical Notes

- fixture에서는 `/health` 하나만 둔다.

## Known Gaps

- domain endpoint는 생략했다.

## Verification Sources

- `api/main.py`
