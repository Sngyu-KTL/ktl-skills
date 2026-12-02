# KTL 회의록 플러그인

회의 메모나 녹취를 한국산업기술시험원 별지 제3호서식에 맞춘 한 쪽짜리 한글 회의록으로 정리합니다. Codex와 Claude Code는 같은 작성 지침과 서식을 사용합니다.

## 한 줄 설치

Node.js와 Git이 설치된 컴퓨터의 터미널에 다음 한 줄을 붙여 넣습니다. 실행 가능한 Codex와 Claude Code를 찾아 각각의 플러그인 목록에 등록합니다.

```sh
npx --yes github:Sngyu-KTL/ktl-meeting-minutes
```

한쪽에만 설치하려면 명령 끝에 `--codex` 또는 `--claude`를 붙입니다. 설치한 뒤 새 채팅에서 “KTL 회의록 작성해 줘”라고 요청합니다.

[Codex 직접 설치](#codex-설치) | [Claude Code 직접 설치](#claude-code-설치) | [배포 파일](https://github.com/Sngyu-KTL/ktl-meeting-minutes/releases/latest)

## 사용 방법

설치한 뒤 “첨부한 메모로 KTL 회의록을 작성해 줘”라고 요청합니다. 회의명, 회의 날짜와 시간, 장소, 참석자별 소속과 성명 가운데 빠진 정보가 있으면 한 번에 묻습니다. 이미 제공한 정보는 다시 입력할 필요가 없습니다. 시간을 모르면 “날짜만 기재”, 참석자를 나중에 입력하려면 “참석자는 공란”이라고 답할 수 있습니다.

기본 결과물은 편집 가능한 HWPX입니다. HWP 원본 서식도 함께 제공합니다. 실제 한 쪽 조판과 PDF 출력은 한글을 사용할 수 있는 환경에서 확인합니다.

두 배포본에 [작성 지침](plugins/ktl-meeting-minutes/skills/ktl-meeting-minutes/SKILL.md), [한글 서식 두 종](plugins/ktl-meeting-minutes/skills/ktl-meeting-minutes/assets), [Python 구조 검사기](plugins/ktl-meeting-minutes/skills/ktl-meeting-minutes/scripts/check_hwpx.py)를 포함합니다. 검사기는 Python 표준 라이브러리로 실행합니다.

## Codex 설치

터미널에서 다음 두 명령을 실행한 뒤 새 채팅에서 사용합니다.

```sh
codex plugin marketplace add Sngyu-KTL/ktl-meeting-minutes
codex plugin add ktl-meeting-minutes@ktl-minutes
```

파일로 설치하려면 [Codex용 ZIP](https://github.com/Sngyu-KTL/ktl-meeting-minutes/releases/latest/download/ktl-meeting-minutes-codex.zip)을 풀고 그 폴더에서 `codex plugin marketplace add .`를 실행한 뒤 위의 두 번째 명령을 실행합니다.

## Claude Code 설치

터미널에서 다음 두 명령을 실행한 뒤 새 세션에서 사용합니다.

```sh
claude plugin marketplace add Sngyu-KTL/ktl-meeting-minutes
claude plugin install ktl-meeting-minutes@ktl-minutes
```

Claude Code에서 직접 호출하려면 `/ktl-meeting-minutes:ktl-meeting-minutes`를 입력합니다. 한 세션에서 사용하려면 [Claude용 ZIP](https://github.com/Sngyu-KTL/ktl-meeting-minutes/releases/latest/download/ktl-meeting-minutes-claude.zip)을 풀고 그 폴더에서 `claude --plugin-dir .`를 실행합니다. [Claude Code 플러그인 배포 안내](https://code.claude.com/docs/en/plugins/publish)

## 유지 관리

두 플랫폼이 공유하는 작성 규칙은 [회의록 스킬](plugins/ktl-meeting-minutes/skills/ktl-meeting-minutes/SKILL.md)에서 수정합니다. 배포할 때는 플러그인 폴더의 Codex, Claude 및 공통 매니페스트 버전을 함께 올립니다. 서식이나 검수 기준이 바뀌면 빈 서식과 가상 회의 메모로 확인한 뒤 배포합니다.
