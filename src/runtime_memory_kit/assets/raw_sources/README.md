# Raw Source Library

이 디렉토리는 immutable input lane이다.
즉 raw source를 정리하거나 재인용할 수는 있지만, 이미 확보한 source 자체를 synthesis note처럼 덮어쓰는 곳은 아니다.

## Purpose

- 기사, 회의 메모, spec, transcript, 리서치 자료, customer call 같은 입력을 남긴다.
- knowledge wiki와 runtime docs가 어디서 왔는지 추적할 수 있게 provenance를 남긴다.
- "무엇이 사실인가"보다 "어떤 input이 들어왔는가"를 먼저 기록한다.

## Structure

- `inbox/`
  - 새로 들어온 source를 임시 적재하는 곳
- `sources/`
  - durable하게 보존할 source record
- `assets/`
  - 이미지, PDF, CSV, 녹취 첨부물 같은 binary/text attachment

## Rules

- raw source는 immutable input으로 취급한다.
- synthesis, opinion, 결론은 여기서 길게 쓰지 않는다.
- 같은 source를 여러 summary note에 복붙하지 않는다.
- source에서 durable rule이 생기면 knowledge wiki `areas/*`, `decisions/*`, `experiments/*`로 승격한다.
- runtime behavior가 바뀌는 사실이면 knowledge wiki만이 아니라 runtime docs도 같이 갱신한다.

## Recommended Flow

1. 새 자료가 들어오면 `inbox/`에 떨어뜨린다.
2. 재사용 가치가 있거나 provenance가 중요하면 `sources/`에 canonical record를 만든다.
3. 첨부 파일은 `assets/`에 두고 source record에서 링크한다.
4. source를 읽고 나온 synthesis는 knowledge wiki로 올린다.
5. 어떤 note가 갱신됐는지 knowledge wiki `log.md`에 남긴다.

## Naming Hints

- source record: `YYYY-MM-DD_short_title.md`
- attachment folder/file: source record basename과 맞춘다.
- source record는 `SOURCE_TEMPLATE.md`에서 시작해도 된다.
