# Entity: console shell

## Entity Type

- ui_shell

## Role

local operator console을 렌더링한다.

## Upstream

- `web/src/app/page.tsx`

## Downstream

- operator actions

## Reads

- local shell state

## Writes

- none

## Emits / Side Effects

- UI rendering

## Canonical Notes

- shell은 local service runtime의 entry UI다.

## Known Gaps

- real action wiring은 생략했다.

## Verification Sources

- `web/src/components/operator-console.tsx`
