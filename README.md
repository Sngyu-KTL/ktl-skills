# KTL Skills

한국산업기술시험원의 회의록과 보도자료를 작성하는 플러그인 모음입니다. Codex와 Claude Code에서 필요한 플러그인을 골라 설치할 수 있습니다.

| 설치 항목 | 제공 내용 |
|---|---|
| `meeting-minutes` | 회의 정보를 확인한 뒤 별지 제3호서식으로 한 쪽짜리 HWPX 회의록 작성. HWPX와 HWP 서식, Python 구조 검사기 포함 |
| `press-release` | 초안 파일을 받아 유형을 분류하고 제목, 부제, 본문, 행사 개요 작성. 성과와 독자가 얻을 정보를 쉬운 한국어로 설명 |

## 명령어로 설치

Node.js 18 이상, Git, 사용할 Codex 또는 Claude Code CLI가 필요합니다. 명령 끝의 항목을 바꿔 원하는 플러그인을 설치합니다.

회의록

```sh
npx --yes github:Sngyu-KTL/ktl-skills meeting-minutes
```

보도자료

```sh
npx --yes github:Sngyu-KTL/ktl-skills press-release
```

두 플러그인 모두

```sh
npx --yes github:Sngyu-KTL/ktl-skills --all
```

기본값은 터미널에서 실행 가능한 Codex와 Claude Code입니다. 한 도구를 지정하려면 다음처럼 옵션을 붙입니다.

```sh
npx --yes github:Sngyu-KTL/ktl-skills press-release --codex
npx --yes github:Sngyu-KTL/ktl-skills meeting-minutes --claude
```

목록과 설치 명령 미리보기

```sh
npx --yes github:Sngyu-KTL/ktl-skills --list
npx --yes github:Sngyu-KTL/ktl-skills --all --codex --dry-run
```

입력한 항목이 없으면 사용 방법을 표시합니다. 일부 설치가 실패하면 해당 도구의 오류를 표시하고 실패 상태로 종료합니다. 원인을 해결한 뒤 같은 항목으로 다시 실행할 수 있습니다.

## 설치 후 사용

설치를 마친 뒤 새 채팅에서 요청합니다.

- 회의록은 “첨부한 회의 메모로 KTL 회의록을 작성해 줘”라고 요청합니다. 회의명, 일시, 장소, 참석자의 소속과 성명 가운데 빠진 항목을 먼저 확인합니다.
- 보도자료는 “이 계획안을 행사 사전 안내용 보도자료로 작성해 줘”라고 요청합니다. 초안이 없으면 파일을 요청합니다. 사전 안내의 일시와 장소는 행사 개요에 모으고, 본문은 참가 기업이 얻을 정보에 집중합니다.

Claude Code에서는 `/ktl-meeting-minutes:ktl-meeting-minutes`와 `/ktl-press-release:ktl-press-release`로 호출할 수 있습니다.

회의록의 구조 검사기는 Python 3 표준 라이브러리를 사용합니다. 실제 한글 조판과 PDF 출력은 해당 문서를 열고 인쇄할 수 있는 환경에서 확인합니다. 보도자료 지침은 한 파일 안에 필요한 규칙을 모두 담았습니다.

## 플러그인 목록을 직접 등록

Codex

```sh
codex plugin marketplace add Sngyu-KTL/ktl-skills
codex plugin add ktl-meeting-minutes@ktl-skills
codex plugin add ktl-press-release@ktl-skills
```

Claude Code

```sh
claude plugin marketplace add Sngyu-KTL/ktl-skills
claude plugin install ktl-meeting-minutes@ktl-skills
claude plugin install ktl-press-release@ktl-skills
```

필요한 플러그인의 설치 줄만 실행할 수 있습니다. 플러그인 목록 한 곳에서 개별 플러그인을 선택하는 공식 배포 방식을 사용합니다. [Codex 플러그인 배포](https://developers.openai.com/plugins/build/plugins) [Claude Code 플러그인 목록 만들기](https://code.claude.com/docs/en/plugins/create-marketplace)

## 다른 AI 도구에 스킬 설치

Skills CLI를 지원하는 환경에서는 스킬 이름으로 선택할 수 있습니다. 이 방식은 각 스킬 폴더를 대상 도구에 설치합니다. 앞의 플러그인 설치와 원하는 방식을 선택해 사용합니다.

```sh
npx skills add Sngyu-KTL/ktl-skills --skill ktl-meeting-minutes
npx skills add Sngyu-KTL/ktl-skills --skill ktl-press-release
```

Skills CLI의 Node.js 요구 버전과 설치 대상 옵션은 공식 문서에서 확인할 수 있습니다. [Skills CLI 설치 안내](https://github.com/vercel-labs/skills#install-a-skill)

## 파일 구성

```text
ktl-skills/
  package.json
  bin/install.cjs
  .agents/plugins/marketplace.json
  .claude-plugin/marketplace.json
  plugins/
    ktl-meeting-minutes/
      plugin.json
      .codex-plugin/plugin.json
      .claude-plugin/plugin.json
      skills/ktl-meeting-minutes/
        SKILL.md
        agents/openai.yaml
        assets/
        scripts/check_hwpx.py
    ktl-press-release/
      plugin.json
      .codex-plugin/plugin.json
      .claude-plugin/plugin.json
      skills/ktl-press-release/
        SKILL.md
        agents/openai.yaml
        references/
```

각 플러그인은 자기 폴더 안의 지침, 서식, 참고 자료로 작동합니다. 작성 지침을 수정하면 해당 플러그인의 세 매니페스트 버전을 함께 올립니다. 설치기의 버전은 루트 `package.json`에서 따로 관리합니다.

기존 `ktl-meeting-minutes` 저장소와 `ktl-minutes` 목록을 통해 설치한 회의록은 그 출처를 사용합니다. 통합 목록으로 옮기려면 새 플러그인의 동작을 확인한 뒤 이전 출처의 플러그인을 사용 중인 도구에서 해제합니다.

## 개발 확인

```sh
npm test
node bin/install.cjs --all --codex --dry-run
npm pack --dry-run
```

자동 검사는 실제 사용자 설정을 바꾸지 않고 설치 항목 선택, 도구별 명령, 오류 처리와 배포 구조를 확인합니다.
