import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync, mkdirSync, writeFileSync, existsSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const bash = process.env.BASH_BIN || (process.platform === 'win32' ? 'C:/Program Files/Git/bin/bash.exe' : 'bash');
const run = (script, env = {}) => spawnSync(bash, ['--noprofile', '--norc', '-s'], {
  cwd: root, input: script, encoding: 'utf8', env: { ...process.env, ...env }, windowsHide: true,
});
const shellPath = (filename) => filename.replaceAll('\\', '/');
const testRoot = path.join(root, '.test-artifacts');
mkdirSync(testRoot, { recursive: true });
const temp = () => shellPath(mkdtempSync(path.join(testRoot, 'operations-')));
const common = 'source script/common.sh\n';
const updateSource = readFileSync(path.join(root, 'script/upDateMakerLabPassService'), 'utf8');
const updateDefinition = updateSource.slice(updateSource.indexOf('start_summary Update'), updateSource.lastIndexOf('main "$@"'));

test('all shell entry points parse', () => {
  for (const filename of ['common.sh', 'setupMakerLabPass', 'setupMakerLabPassService', 'upDateMakerLabPassService', 'statusMakerLabPass']) {
    const result = spawnSync(bash, ['-n', `script/${filename}`], { cwd: root, encoding: 'utf8', windowsHide: true });
    assert.equal(result.status, 0, `${filename}: ${result.stderr}`);
  }
});

test('installation plan works without root, dependencies or a backend', () => {
  const result = run('bash script/setupMakerLabPass --plan');
  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /keine Zielaenderung/);
  assert.match(result.stdout, /Backend fehlt noch/);
  assert.match(result.stdout, /ZUSAMMEN|MAKERLAB PASS/);
});

test('missing backend rejects apply before host or package changes', () => {
  const result = run('bash script/setupMakerLabPass --apply');
  assert.notEqual(result.status, 0);
  assert.match(result.stderr, /Backend noch nicht installationsfaehig/);
  assert.doesNotMatch(result.stderr, /Als root|Debian 13 erforderlich/);
});

test('invalid deployment settings are rejected', () => {
  const result = run(`${common}PUBLIC_URL=https://example.edu\nPORT=99999\nvalidate_settings\nprintf 'UNREACHABLE'\n`);
  assert.notEqual(result.status, 0);
  assert.match(result.stderr, /Port 1024 bis 65535/);
  assert.doesNotMatch(result.stdout, /UNREACHABLE/);
});

test('noninteractive unchanged update verifies readiness without stopping service', () => {
  const dir = temp();
  mkdirSync(`${dir}/current`, { recursive: true });
  writeFileSync(`${dir}/current/REVISION`, 'old\n');
  const result = run(`${common}${updateDefinition}
APP_DIR="$TEST_DIR"
require_host() { :; }
load_settings() { :; }
require_install() { :; }
git() {
  case "$*" in
    *'remote get-url origin'*) printf '%s' "$REPO_URL" ;;
    *'rev-parse --verify'*) printf old ;;
    *) return 0 ;;
  esac
}
systemctl() { return 0; }
wait_ready() { [[ $EXPECTED_REVISION == old ]]; }
stop_runtime() { printf forbidden > "$TEST_DIR/stopped"; }
main
`, { TEST_DIR: dir });
  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /Bereits aktuell und bereit/);
  assert.equal(existsSync(`${dir}/stopped`), false);
});

test('divergent Git history aborts without building or stopping production', () => {
  const dir = temp();
  mkdirSync(`${dir}/current`, { recursive: true });
  writeFileSync(`${dir}/current/REVISION`, 'old\n');
  const result = run(`${common}${updateDefinition}
APP_DIR="$TEST_DIR"
require_host() { :; }
load_settings() { :; }
require_install() { :; }
git() {
  case "$*" in
    *'remote get-url origin'*) printf '%s' "$REPO_URL" ;;
    *'rev-parse --verify'*) printf target ;;
    *'merge-base --is-ancestor'*) return 1 ;;
    *) return 0 ;;
  esac
}
build_release() { touch "$TEST_DIR/built"; }
stop_runtime() { touch "$TEST_DIR/stopped"; }
main
`, { TEST_DIR: dir });
  assert.notEqual(result.status, 0);
  assert.match(result.stderr, /Kein Fast-Forward/);
  assert.equal(existsSync(`${dir}/built`), false);
  assert.equal(existsSync(`${dir}/stopped`), false);
});

test('release build failure leaves the existing service untouched', () => {
  const dir = temp();
  mkdirSync(`${dir}/current`, { recursive: true });
  writeFileSync(`${dir}/current/REVISION`, 'old\n');
  const result = run(`${common}${updateDefinition}
APP_DIR="$TEST_DIR"
require_host() { :; }
load_settings() { :; }
require_install() { :; }
git() {
  case "$*" in
    *'remote get-url origin'*) printf '%s' "$REPO_URL" ;;
    *'rev-parse --verify'*) printf target ;;
    *) return 0 ;;
  esac
}
build_release() { return 23; }
stop_runtime() { touch "$TEST_DIR/stopped"; }
main
`, { TEST_DIR: dir });
  assert.equal(result.status, 23, result.stderr);
  assert.equal(existsSync(`${dir}/stopped`), false);
});

test('migration failure stops application processes and preserves the backup', () => {
  const dir = temp();
  mkdirSync(`${dir}/current`, { recursive: true });
  writeFileSync(`${dir}/current/REVISION`, 'old\n');
  const result = run(`${common}${updateDefinition}
APP_DIR="$TEST_DIR"
BACKUP_ROOT="$TEST_DIR/backups"
require_host() { :; }
load_settings() { :; }
require_install() { :; }
git() {
  case "$*" in
    *'remote get-url origin'*) printf '%s' "$REPO_URL" ;;
    *'rev-parse --verify'*) printf target ;;
    *) return 0 ;;
  esac
}
build_release() { RELEASE="$TEST_DIR/candidate"; mkdir -p "$RELEASE"; }
install() { while [[ $# -gt 1 ]]; do shift; done; mkdir -p "$1"; }
stop_runtime() { printf 'stopped\n' >> "$TEST_DIR/stops"; }
tar() { :; }
cp() { :; }
readlink() { printf '%s/current\n' "$TEST_DIR"; }
runtime_at() { return 42; }
select_release() { touch "$TEST_DIR/switched"; }
main
`, { TEST_DIR: dir });
  assert.equal(result.status, 42, result.stderr);
  assert.equal(readFileSync(`${dir}/stops`, 'utf8').trim().split('\n').length, 2);
  assert.equal(existsSync(`${dir}/switched`), false);
  assert.match(result.stdout, /Anwendung angehalten/);
  assert.match(result.stdout, /vollstaendig/);
});

test('failed readiness also invokes the update failure handler', () => {
  const result = run(`${common}
start_summary Test
stop_runtime() { printf 'CLEANUP_RAN\n'; }
failed() { local status=$?; trap - ERR; stop_runtime; exit "$status"; }
trap failed ERR
die 'Simulierter Bereitschaftsfehler'
printf UNREACHABLE
`);
  assert.notEqual(result.status, 0);
  assert.match(result.stdout, /CLEANUP_RAN/);
  assert.doesNotMatch(result.stdout, /UNREACHABLE/);
});
