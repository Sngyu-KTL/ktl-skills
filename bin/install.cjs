#!/usr/bin/env node
const { spawnSync } = require('node:child_process');

const repository = 'https://github.com/Sngyu-KTL/ktl-skills.git';
const marketplace = 'ktl-skills';
const plugins = {
  'meeting-minutes': { name: 'ktl-meeting-minutes', label: 'KTL 회의록' },
  'press-release': { name: 'ktl-press-release', label: 'KTL 보도자료' },
};
const clients = { codex: 'add', claude: 'install' };
const flags = new Set(['--codex', '--claude', '--all', '--list', '--dry-run', '--help', '-h']);

function showHelp() {
  console.log('npx --yes github:Sngyu-KTL/ktl-skills <meeting-minutes | press-release | --all> [--codex | --claude]');
  console.log('meeting-minutes  KTL 회의록');
  console.log('press-release    KTL 보도자료');
  console.log('--all            두 플러그인 설치');
  console.log('--list           설치할 수 있는 플러그인 표시');
  console.log('--dry-run        실행할 명령 미리보기');
  console.log('대상 옵션을 생략하면 실행 가능한 Codex와 Claude Code에 설치합니다.');
}

function runCommand(client, args, silent = false) {
  const config = { stdio: silent ? 'ignore' : 'inherit', windowsHide: true };
  if (process.platform === 'win32') {
    // Commands and arguments come only from the fixed maps and constants above.
    return spawnSync('cmd.exe', ['/d', '/c', [client, ...args].join(' ')], config);
  }
  return spawnSync(client, args, config);
}

function main(options, run = runCommand) {
  if (options.some(option => !flags.has(option) && !Object.hasOwn(plugins, option))) {
    console.error('알 수 없는 항목입니다. --help로 설치 가능한 항목을 확인해 주세요.');
    return 1;
  }
  if (!options.length || options.includes('--help') || options.includes('-h') || options.includes('--list')) {
    showHelp();
    return 0;
  }

  const selected = [...new Set(options.filter(option => Object.hasOwn(plugins, option)))];
  if (options.includes('--all')) {
    if (selected.length) {
      console.error('--all과 개별 플러그인 이름은 함께 사용할 수 없습니다.');
      return 1;
    }
    selected.push(...Object.keys(plugins));
  }
  if (!selected.length) {
    console.error('meeting-minutes, press-release 또는 --all을 지정해 주세요.');
    return 1;
  }

  const explicitClients = Object.keys(clients).filter(client => options.includes('--' + client));
  const targets = explicitClients.length ? explicitClients : Object.keys(clients);
  const dryRun = options.includes('--dry-run');
  let installed = 0;
  let failed = false;

  for (const client of targets) {
    const commands = [
      ['plugin', 'marketplace', 'add', repository],
      ...selected.map(key => ['plugin', clients[client], plugins[key].name + '@' + marketplace]),
    ];
    if (dryRun) {
      for (const args of commands) console.log([client, ...args].join(' '));
      continue;
    }
    if (run(client, ['--version'], true).status !== 0) {
      if (explicitClients.length) {
        console.error(client + ' 명령을 실행할 수 없습니다. CLI 설치와 PATH를 확인해 주세요.');
        failed = true;
      }
      continue;
    }
    if (run(client, commands[0]).status !== 0) {
      console.error(client + '의 KTL 플러그인 목록 등록에 실패했습니다. 위의 CLI 메시지를 확인해 주세요.');
      failed = true;
      continue;
    }
    for (let index = 0; index < selected.length; index++) {
      const plugin = plugins[selected[index]];
      if (run(client, commands[index + 1]).status !== 0) {
        console.error(client + '의 ' + plugin.label + ' 설치를 마치지 못했습니다.');
        failed = true;
        continue;
      }
      installed++;
      console.log(client + '의 ' + plugin.label + ' 설치 완료');
    }
  }
  if (dryRun) return 0;
  if (!installed && !failed) {
    console.error('실행 가능한 Codex 또는 Claude Code CLI를 찾지 못했습니다.');
    return 1;
  }
  return failed ? 1 : 0;
}

if (require.main === module) process.exitCode = main(process.argv.slice(2));
module.exports = { main };
