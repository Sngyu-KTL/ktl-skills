#!/usr/bin/env node
const { spawnSync } = require('node:child_process');

const repository = 'https://github.com/Sngyu-KTL/ktl-meeting-minutes.git';
const plugin = 'ktl-meeting-minutes@ktl-minutes';
const clients = { codex: 'add', claude: 'install' };
const options = process.argv.slice(2);

if (options.includes('--help') || options.includes('-h')) {
  console.log('npx --yes github:Sngyu-KTL/ktl-meeting-minutes [--codex | --claude]');
  console.log('옵션을 생략하면 사용 가능한 Codex와 Claude Code에 설치합니다.');
  process.exit(0);
}
if (options.some(option => !['--codex', '--claude'].includes(option))) {
  console.error('지원하는 옵션은 --codex, --claude, --help입니다.');
  process.exit(1);
}

function run(client, args, silent = false) {
  const config = { stdio: silent ? 'ignore' : 'inherit', windowsHide: true };
  if (process.platform === 'win32') {
    // Use cmd to resolve CLI launchers installed as either .exe or .cmd.
    // The command contains only the fixed client names and arguments below.
    return spawnSync('cmd.exe', ['/d', '/c', [client, ...args].join(' ')], config);
  }
  return spawnSync(client, args, config);
}

let installed = 0;
for (const [client, installCommand] of Object.entries(clients)) {
  if (options.length && !options.includes('--' + client)) continue;
  if (run(client, ['--version'], true).status !== 0) {
    if (options.length) {
      console.error(client + ' 명령을 실행할 수 없습니다. CLI 설치와 PATH를 확인해 주세요.');
      process.exitCode = 1;
    }
    continue;
  }
  console.log(client + '에 KTL 회의록 플러그인을 설치합니다.');
  const registered = run(client, ['plugin', 'marketplace', 'add', repository]);
  if (registered.status !== 0 || run(client, ['plugin', installCommand, plugin]).status !== 0) {
    console.error(client + ' 설치를 마치지 못했습니다. 위의 CLI 메시지를 확인해 주세요.');
    process.exitCode = 1;
    continue;
  }
  installed++;
  console.log(client + ' 설치 완료');
}
if (!installed && !process.exitCode) {
  console.error('설치할 CLI를 찾지 못했습니다. Codex 또는 Claude Code가 터미널에서 실행되는지 확인해 주세요.');
  process.exitCode = 1;
}
