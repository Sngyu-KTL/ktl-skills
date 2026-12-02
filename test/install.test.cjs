const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { main } = require('../bin/install.cjs');

function invoke(t, options, status = () => 0) {
  const calls = [];
  const output = [];
  t.mock.method(console, 'log', (...args) => output.push(args.join(' ')));
  t.mock.method(console, 'error', (...args) => output.push(args.join(' ')));
  const code = main(options, (client, args) => {
    calls.push([client, ...args]);
    return { status: status(client, args) };
  });
  return { code, calls, output };
}

test('help and listing do not invoke a client', t => {
  for (const args of [[], ['--help'], ['--list']]) {
    const result = invoke(t, args);
    assert.equal(result.code, 0);
    assert.deepEqual(result.calls, []);
    assert.match(result.output.join('\n'), /press-release/);
  }
});

test('rejects unknown names and options before running commands', t => {
  for (const args of [['press-release&whoami'], ['toString'], ['--codex'], ['press-release', '--all'], ['--force']]) {
    const result = invoke(t, args);
    assert.equal(result.code, 1);
    assert.deepEqual(result.calls, []);
  }
});

test('selects only the press plugin for Codex', t => {
  const result = invoke(t, ['press-release', '--codex']);
  assert.equal(result.code, 0);
  assert.deepEqual(result.calls, [
    ['codex', '--version'],
    ['codex', 'plugin', 'marketplace', 'add', 'https://github.com/Sngyu-KTL/ktl-skills.git'],
    ['codex', 'plugin', 'add', 'ktl-press-release@ktl-skills'],
  ]);
});

test('uses Claude install with the selected minutes plugin', t => {
  const result = invoke(t, ['meeting-minutes', '--claude']);
  assert.equal(result.code, 0);
  assert.deepEqual(result.calls.at(-1), ['claude', 'plugin', 'install', 'ktl-meeting-minutes@ktl-skills']);
  assert.ok(result.calls.every(call => call[0] === 'claude'));
});

test('installs both plugins once for each available client', t => {
  const result = invoke(t, ['--all']);
  assert.equal(result.code, 0);
  assert.equal(result.calls.filter(call => call[2] === 'marketplace').length, 2);
  assert.deepEqual(result.calls.filter(call => call[2] === 'add' || call[2] === 'install'), [
    ['codex', 'plugin', 'add', 'ktl-meeting-minutes@ktl-skills'],
    ['codex', 'plugin', 'add', 'ktl-press-release@ktl-skills'],
    ['claude', 'plugin', 'install', 'ktl-meeting-minutes@ktl-skills'],
    ['claude', 'plugin', 'install', 'ktl-press-release@ktl-skills'],
  ]);
});

test('automatic detection skips absent clients but explicit missing clients fail', t => {
  const noClaude = (client, args) => client === 'claude' && args[0] === '--version' ? null : 0;
  assert.equal(invoke(t, ['press-release'], noClaude).code, 0);
  assert.equal(invoke(t, ['press-release', '--codex', '--claude'], noClaude).code, 1);
  assert.equal(invoke(t, ['press-release'], () => null).code, 1);
});

test('registration failure prevents installs on that client', t => {
  const result = invoke(t, ['--all', '--codex'], (client, args) => args[1] === 'marketplace' ? 1 : 0);
  assert.equal(result.code, 1);
  assert.equal(result.calls.length, 2);
});

test('partial failure is reported while independent installation continues', t => {
  const result = invoke(t, ['--all', '--codex'], (client, args) => args[2] === 'ktl-meeting-minutes@ktl-skills' ? 1 : 0);
  assert.equal(result.code, 1);
  assert.deepEqual(result.calls.at(-1), ['codex', 'plugin', 'add', 'ktl-press-release@ktl-skills']);
  assert.match(result.output.join('\n'), /보도자료 설치 완료/);
});

test('dry run prints commands without executing even version probes', t => {
  const result = invoke(t, ['--all', '--codex', '--dry-run']);
  assert.equal(result.code, 0);
  assert.deepEqual(result.calls, []);
  assert.equal(result.output.length, 3);
  assert.ok(result.output.every(line => line.startsWith('codex ')));
});

test('duplicate selections only install once', t => {
  const result = invoke(t, ['press-release', 'press-release', '--codex', '--codex']);
  assert.equal(result.code, 0);
  assert.equal(result.calls.length, 3);
});

test('catalogs resolve to complete plugins with matching names and versions', () => {
  const root = path.resolve(__dirname, '..');
  const read = relative => JSON.parse(fs.readFileSync(path.join(root, relative), 'utf8'));
  const codex = read('.agents/plugins/marketplace.json');
  const claude = read('.claude-plugin/marketplace.json');
  assert.equal(codex.name, 'ktl-skills');
  assert.equal(claude.name, 'ktl-skills');
  assert.deepEqual(codex.plugins.map(p => p.name).sort(), ['ktl-meeting-minutes', 'ktl-press-release']);
  assert.deepEqual(claude.plugins.map(p => p.name).sort(), ['ktl-meeting-minutes', 'ktl-press-release']);
  for (const plugin of codex.plugins) {
    const folder = plugin.source.path;
    assert.equal(claude.plugins.find(p => p.name === plugin.name).source, folder);
    const manifests = ['plugin.json', '.codex-plugin/plugin.json', '.claude-plugin/plugin.json'].map(file => read(folder + '/' + file));
    assert.ok(manifests.every(m => m.name === plugin.name && m.version === manifests[0].version));
    const skill = fs.readFileSync(path.join(root, folder, 'skills', plugin.name, 'SKILL.md'), 'utf8');
    assert.match(skill, new RegExp('name: ' + plugin.name));
    assert.doesNotMatch(skill, /[\u00b7\u318d\u2027\u30fb\u0387]/);
  }
  for (const asset of ['ktl-meeting-minutes.hwp', 'ktl-meeting-minutes.hwpx']) {
    assert.ok(fs.statSync(path.join(root, 'plugins/ktl-meeting-minutes/skills/ktl-meeting-minutes/assets', asset)).size > 0);
  }
});
