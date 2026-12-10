import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, mkdirSync, writeFileSync, readFileSync, existsSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const bash = process.env.BASH_BIN || (process.platform === 'win32' ? 'C:/Program Files/Git/bin/bash.exe' : 'bash');
const testRoot = path.join(root, '.test-artifacts');
mkdirSync(testRoot, { recursive: true });
const temp = () => mkdtempSync(path.join(testRoot, 'kiosk-')).replaceAll('\\', '/');
const run = (input, env = {}) => spawnSync(bash, ['--noprofile', '--norc', '-s'], {
  cwd: root, input, encoding: 'utf8', env: { ...process.env, ...env }, windowsHide: true,
});
const common = 'source script/common.sh\nsource script/kiosk-common.sh\n';
const source = readFileSync(path.join(root, 'script/setupMakerLabPassKiosk'), 'utf8');
const main = source.slice(source.indexOf('main() {'), source.lastIndexOf('main "$@"'));
const fixture = `${common}${main}
SCRIPT_DIR="$PWD/script"
KIOSK_VERSION=test-version
KIOSK_DIR="$TEST_DIR/code"
KIOSK_CONFIG="$TEST_DIR/config"
KIOSK_DATA="$TEST_DIR/data"
KIOSK_UNITS="$TEST_DIR/units"
XRDP_CONFIG="$TEST_DIR/xrdp"
APP_DIR="$TEST_DIR/server"
CONFIG_DIR="$TEST_DIR/server-config"
require_host() { :; }
id() { return 1; }
`;
const installWithoutOwners = `
install() {
  local args=() directory=no
  while [[ $# -gt 0 ]]; do
    case $1 in -o|-g|-m) shift 2 ;; -d) directory=yes; shift ;; *) args+=("$1"); shift ;; esac
  done
  if [[ $directory == yes ]]; then mkdir -p "\${args[@]}"; else cp "\${args[@]}"; fi
}
`;

test('kiosk scripts parse and preview runs without installing', () => {
  for (const name of ['script/kiosk-common.sh', 'script/setupMakerLabPassKiosk', 'script/statusMakerLabPassKiosk', 'kiosk/browser.sh', 'kiosk/session.sh']) {
    const result = spawnSync(bash, ['-n', name], { cwd: root, encoding: 'utf8', windowsHide: true });
    assert.equal(result.status, 0, `${name}: ${result.stderr}`);
  }
  const result = run('bash script/setupMakerLabPassKiosk --plan --server-url http://192.168.10.20:8080');
  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /keine Zielaenderung/);
  assert.match(result.stdout, /Chromium \+ Openbox/);
});

test('kiosk rejects unsafe addresses and invalid display sizes', () => {
  for (const url of ['http://8.8.8.8:8080', 'http://127.0.0.1:8080', 'http://localhost:8080', 'http://192.168.1.999:8080', 'https://example.edu/;touch', 'https://u:p@example.edu', 'https://example.edu\nBAD=yes']) {
    const result = run(`${common}KIOSK_URL=$TEST_URL\nvalidate_kiosk`, { TEST_URL: url });
    assert.notEqual(result.status, 0, url);
  }
  for (const size of ['100x100', '9999x9999', '1280;touch', '1280x800\nBAD=yes']) {
    const result = run(`${common}KIOSK_URL=https://example.edu\nKIOSK_SIZE=$TEST_SIZE\nvalidate_kiosk`, { TEST_SIZE: size });
    assert.notEqual(result.status, 0, size);
  }
});

test('kiosk accepts a private standard HTTP address without a port suffix', () => {
  const result = run(`${common}KIOSK_URL=http://192.168.10.20\nvalidate_kiosk\n[[ $PORT == 80 ]]\n`);
  assert.equal(result.status, 0, result.stderr);
});

test('preview and declined or missing confirmation leave installation targets absent', () => {
  for (const mode of ['--plan', '--apply']) {
    for (const answer of ['', 'nein']) {
      const dir = temp();
      const result = run(`${fixture}
prompt() { printf -v "$1" '%s' "$TEST_ANSWER"; }
apt-get() { touch "$TEST_DIR/forbidden"; }
main ${mode} --server-url http://192.168.10.20:8080
`, { TEST_DIR: dir, TEST_ANSWER: answer });
      assert.equal(result.status, 0, result.stderr);
      for (const name of ['code', 'config', 'data', 'xrdp', 'forbidden']) assert.equal(existsSync(`${dir}/${name}`), false, name);
    }
  }
});

test('existing server or kiosk installation is rejected before package changes', () => {
  for (const name of ['server', 'server-config', 'config', 'xrdp', 'data']) {
    const dir = temp();
    mkdirSync(`${dir}/${name}`);
    const result = run(`${fixture}
prompt() { printf -v "$1" JA; }
apt-get() { touch "$TEST_DIR/forbidden"; }
main --apply --server-url https://example.edu
`, { TEST_DIR: dir });
    assert.notEqual(result.status, 0, name);
    assert.equal(existsSync(`${dir}/forbidden`), false);
  }
});

test('generated screen starts independently of RDP and keeps VNC on loopback', () => {
  const dir = temp();
  mkdirSync(`${dir}/units`);
  mkdirSync(`${dir}/xrdp`);
  writeFileSync(`${dir}/xrdp/xrdp.ini`, 'vendor-original\n');
  const result = run(`${fixture}
KIOSK_URL=https://example.edu
# Windows test host has no Linux accounts; keep real temporary file writes.
${installWithoutOwners}
write_kiosk_files
`, { TEST_DIR: dir });
  assert.equal(result.status, 0, result.stderr);
  const unit = readFileSync(`${dir}/units/makerlab-pass-kiosk.service`, 'utf8');
  assert.match(unit, /WantedBy=multi-user.target/);
  assert.match(unit, /-fg -localhost yes -SecurityTypes VncAuth/);
  assert.match(unit, /Restart=always/);
  assert.match(unit, /User=/);
  const rdp = readFileSync(`${dir}/xrdp/xrdp.ini`, 'utf8');
  assert.match(rdp, /security_layer=tls/);
  assert.match(rdp, /ip=127.0.0.1\nport=5901/);
  assert.match(rdp, /password=ask/);
  assert.doesNotMatch(rdp, /\[Xorg\]|\[vnc-any\]/);
  assert.equal(readFileSync(`${dir}/xrdp/xrdp.ini.before-makerlab`, 'utf8'), 'vendor-original\n');
  assert.match(readFileSync(`${dir}/config/kiosk.env`, 'utf8'), /KIOSK_URL=https:\/\/example.edu/);
  assert.equal(readFileSync(`${dir}/code/VERSION`, 'utf8'), 'test-version\n');
  assert.doesNotMatch(readFileSync(`${dir}/code/browser.sh`, 'utf8'), /--no-sandbox|--ignore-certificate-errors/);
});

test('confirmed setup creates files, requests a password and enables the persistent screen', () => {
  const dir = temp();
  mkdirSync(`${dir}/units`);
  const result = run(`${fixture}${installWithoutOwners}
prompt() { printf -v "$1" JA; }
apt-get() {
  printf 'packages %s\\n' "$*" >> "$TEST_DIR/steps"
  mkdir -p "$XRDP_CONFIG"
  printf 'vendor\\n' > "$XRDP_CONFIG/xrdp.ini"
}
systemctl() { printf 'service %s\\n' "$*" >> "$TEST_DIR/steps"; }
useradd() { printf 'account\\n' >> "$TEST_DIR/steps"; }
runuser() {
  [[ $* == *'tigervncpasswd'* ]]
  printf 'interactive-password\\n' >> "$TEST_DIR/steps"
  printf 'fixture' > "$KIOSK_DATA/vnc.passwd"
}
openssl() {
  while [[ $# -gt 0 ]]; do
    case $1 in -keyout|-out) touch "$2"; shift 2 ;; *) shift ;; esac
  done
}
chown() { :; }
systemd-analyze() { :; }
main --apply --server-url http://192.168.10.20:8080
printf '%s\\n' "$RESULT"
`, { TEST_DIR: dir });
  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /Kiosk eingerichtet/);
  const steps = readFileSync(`${dir}/steps`, 'utf8');
  assert.match(steps, /interactive-password/);
  assert.match(steps, /enable --now makerlab-pass-kiosk.service xrdp.service/);
  assert.ok(steps.indexOf('interactive-password') < steps.indexOf('enable --now'));
});

test('browser restarts after exit and network outage/recovery', () => {
  const dir = temp();
  writeFileSync(`${dir}/kiosk.env`, 'KIOSK_URL=https://example.edu\n');
  const browser = readFileSync(path.join(root, 'kiosk/browser.sh'), 'utf8')
    .replace('/etc/makerlab-pass-kiosk/kiosk.env', `${dir}/kiosk.env`);
  writeFileSync(`${dir}/browser.sh`, browser);
  const result = run(`set -Eeuo pipefail
curl() {
  local n=0
  [[ ! -f $TEST_DIR/probes ]] || read -r n < "$TEST_DIR/probes"
  n=$((n + 1))
  printf '%s\\n' "$n" > "$TEST_DIR/probes"
  [[ $n != 2 && $n != 3 ]]
}
chromium() {
  printf 'start\\n' >> "$TEST_DIR/starts"
  # First process crashes. Subsequent processes live until the supervisor stops them.
  [[ $(wc -l < "$TEST_DIR/starts") != 1 ]] || return 12
  trap 'exit 0' TERM INT
  while true; do command sleep 0.02; done
}
sleep() { command sleep 0.02; }
export -f curl chromium sleep
bash "$TEST_DIR/browser.sh" &
supervisor=$!
command sleep 0.8
kill "$supervisor"
wait "$supervisor"
`, { TEST_DIR: dir });
  assert.equal(result.status, 0, result.stderr);
  const starts = readFileSync(`${dir}/starts`, 'utf8').trim().split('\n').length;
  assert.ok(starts >= 3, `Expected crash and connection recovery, got ${starts} starts`);
});
