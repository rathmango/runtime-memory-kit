# Codex Hook Integration

`runtime-memory-kit`의 core는 hook에 의존하지 않는다. 대신 아래 두 단계로 통합한다.

1. 대상 프로젝트에 `rmem` CLI를 설치한다.
2. pre-tool 또는 pre-push hook에서 아래 명령을 호출한다.

```bash
rmem discover --mode targeted --paths <changed-paths...>
rmem verify --mode minimal --paths <required-docs...>
```

## 권장 전략

- hook은 core toolkit을 import하지 말고 CLI만 호출한다.
- 어떤 문서를 mandatory로 요구할지는 대상 프로젝트의 `update_map.json`이 결정한다.
- hook의 역할은 `실행 순서 강제`이지 `규칙 하드코딩`이 아니다.
- deploy wrapper나 operation note 생성은 hook 바깥의 project integration layer에서 처리한다.

## Mixed Service 권장 패턴

- runtime truth는 repo `docs/flows/runtime/*`에 둔다.
- 외부 Obsidian, operation journal, deploy log는 별도 adapter 또는 wrapper에서 다룬다.
- hook은 최소한으로 유지하고, `rmem discover`/`rmem verify` 호출만 담당하게 한다.
- raw push/deploy/migration 차단과 journal 기록은 프로젝트별 wrapper에 맡긴다.
