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

