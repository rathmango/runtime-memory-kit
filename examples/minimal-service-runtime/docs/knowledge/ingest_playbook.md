# Ingest Playbook

## Goal

- 새 source나 새 질문을 wiki에 반영하되 page sprawl과 중복을 줄인다.

## When To Use

- 새로운 기사, call note, spec, user interview, 실험 결과가 들어왔을 때

## Recommended Steps

1. 가능하면 repo `raw/*` 또는 별도 source library에 raw input을 먼저 남긴다.
2. source에서 새로운 claim, constraint, contradiction을 추린다.
3. 관련 hub (`product/*`, `algorithms/*`, `decisions/*`, `experiments/*`)와 `areas/*`를 먼저 찾는다.
4. 기존 page를 업데이트할지, 새 page가 필요한지 판단한다.
5. durable note를 갱신했다면 `status`, `last_confirmed_at`, `sources` metadata도 같이 갱신한다.
6. 큰 investigation이면 `experiments/*`에 별도 note를 만든다.
7. 중요한 runtime/product/algorithm change면 `rmem closeout open --target <wiki-root> ...` 또는 직접 `experiments/*` note를 만들어 closeout record를 남긴다.
8. 어떤 page가 바뀌었는지 `log.md`에 남긴다.

## Guardrails

- raw source는 immutable input으로 남긴다.
- repo 안 raw lane이 비어 있으면 `rmem source-init --target raw`로 먼저 scaffold를 만든다.
- 같은 내용을 여러 summary page에 복붙하지 않는다.
- runtime change가 섞여 있으면 runtime docs를 별도 정본으로 같이 갱신한다.
- important change note를 만들었다면 commit/push/deploy/migration 여부도 같은 note의 delivery metadata에 이어서 남긴다.
- legacy deep archive를 옮기는 중이면 `areas/legacy_deep_notes.md`에 먼저 migration map을 만든다.
- note가 `knowledge.legacy_roots`에 등록된 archive root 아래에 있으면 그 note에 새 판단을 계속 append하지 말고, current canon note를 갱신한 뒤 archive header의 `Read first` / `Current canon link`만 유지한다.
- 관련 note를 찾기 어렵다면 `rmem knowledge-search --target <wiki-root> --query "<topic>"`로 먼저 living canon을 찾는다.
