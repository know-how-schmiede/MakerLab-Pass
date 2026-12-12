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
const setupSource = readFileSync(path.join(root, 'script/setupMakerLabPass'), 'utf8');
const setupDefinition = setupSource.slice(setupSource.indexOf('start_summary Installation'), setupSource.lastIndexOf('main "$@"'));
// Git Bash does not enforce Linux DAC. Record the permission transition there;
// on Linux also verify the resulting mode rather than relying on the shim alone.
const revisionPermissions = `
chmod() {
  command chmod "$@"
  if [[ $* == "0644 $RELEASE/REVISION" ]]; then
    printf '%s\\n' "$RELEASE/REVISION" > "$TEST_DIR/readable-revision"
  fi
}
assert_revision_readable() {
  [[ -f $TEST_DIR/readable-revision ]]
  [[ $(cat "$TEST_DIR/readable-revision") == "$RELEASE/REVISION" ]]
  if [[ $(uname -s) == Linux ]]; then
    [[ $(stat -c %a "$RELEASE/REVISION") == 644 ]]
  fi
}
`;

test('all shell entry points parse', () => {
  for (const filename of ['common.sh', 'setupMakerLabPass', 'setupMakerLabPassService', 'upDateMakerLabPassService', 'statusMakerLabPass']) {
    const result = spawnSync(bash, ['-n', `script/${filename}`], { cwd: root, encoding: 'utf8', windowsHide: true });
    assert.equal(result.status, 0, `${filename}: ${result.stderr}`);
  }
});

test('installation plan works without root and detects the available backend', () => {
  const result = run('bash script/setupMakerLabPass --plan');
  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /keine Zielaenderung/);
  assert.match(result.stdout, /Backend-Dateien vorhanden/);
  assert.match(result.stdout, /ZUSAMMEN|MAKERLAB PASS/);
});

test('missing backend rejects apply before host or package changes', () => {
  const dir = temp();
  const result = run(`${common}require_runtime "$TEST_DIR"`, { TEST_DIR: dir });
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

test('homeoffice allows private HTTP only and requires matching ports', () => {
  for (const address of ['10.0.0.2', '172.16.0.2', '192.168.10.20']) {
    const result = run(`${common}DEPLOY_MODE=homeoffice\nPUBLIC_URL=http://${address}:8080\nvalidate_settings\n`);
    assert.equal(result.status, 0, result.stderr);
  }
  for (const url of ['http://8.8.8.8:8080', 'http://192.168.0.999:8080', 'http://192.168.0.2:8081', 'http://user:pass@192.168.0.2:8080']) {
    const result = run(`${common}DEPLOY_MODE=homeoffice\nPUBLIC_URL='${url}'\nvalidate_settings\n`);
    assert.notEqual(result.status, 0, url);
  }
  const production = run(`${common}PUBLIC_URL=http://192.168.0.2:8080\nvalidate_settings\n`);
  assert.notEqual(production.status, 0);
});

test('homeoffice plan is read-only and does not change target paths', () => {
  const result = run('bash script/setupMakerLabPass --plan --homeoffice --public-url http://192.168.10.20:8080');
  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /keine Zielaenderung/);
  assert.match(result.stdout, /homeoffice/);
  assert.match(result.stdout, /192\.168\.10\.20:8080/);
});

test('new HTTP installation defaults to port 80 without a URL suffix', () => {
  const result = run('bash script/setupMakerLabPass --plan --homeoffice --public-url http://192.168.10.20');
  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /URL: http:\/\/192\.168\.10\.20 \| Webdienst-Port: 80/);
  assert.match(result.stdout, /keine Zielaenderung/);
  assert.doesNotMatch(result.stdout, /192\.168\.10\.20:8080/);
});

test('standard HTTP URLs validate on port 80 and reject mismatched or privileged alternatives', () => {
  for (const url of ['http://192.168.10.20', 'http://192.168.10.20:80']) {
    const result = run(`${common}DEPLOY_MODE=homeoffice\nPORT=80\nPUBLIC_URL=${url}\nvalidate_settings\n`);
    assert.equal(result.status, 0, result.stderr);
  }
  for (const [mode, port, url] of [
    ['homeoffice', '8080', 'http://192.168.10.20'],
    ['homeoffice', '80', 'http://192.168.10.20:8080'],
    ['homeoffice', '443', 'http://192.168.10.20:443'],
    ['homeoffice', '80', 'http://8.8.8.8'],
    ['production', '80', 'https://portal.example.edu'],
  ]) {
    const result = run(`${common}DEPLOY_MODE=${mode}\nPORT=${port}\nPUBLIC_URL=${url}\nvalidate_settings\n`);
    assert.notEqual(result.status, 0, `${mode} ${port} ${url}`);
  }
});

test('HTTP port 80 grants only the web service the limited bind capability', () => {
  const dir = temp();
  mkdirSync(`${dir}/units`);
  const source = readFileSync(path.join(root, 'script/common.sh'), 'utf8');
  const declaration = 'local units=/etc/systemd/system unit portal_bind="0.0.0.0:$PORT" terminal_bind=\'\'';
  assert.ok(source.includes(declaration));
  const isolated = source.replace(declaration, 'local units="$TEST_DIR/units" unit portal_bind="0.0.0.0:$PORT" terminal_bind=\'\'');
  const result = run(`${isolated}
DEPLOY_MODE=homeoffice
PORT=80
AUTO_UPDATE=no
runtime_at() { return 1; }
systemctl() { :; }
systemd-analyze() { :; }
write_units
`, { TEST_DIR: dir });
  assert.equal(result.status, 0, result.stderr);
  const web = readFileSync(`${dir}/units/makerlab-pass.service`, 'utf8');
  assert.match(web, /User=makerlab-pass/);
  assert.match(web, /--bind 0\.0\.0\.0:80 /);
  assert.match(web, /CapabilityBoundingSet=CAP_NET_BIND_SERVICE/);
  assert.match(web, /AmbientCapabilities=CAP_NET_BIND_SERVICE/);
  assert.match(web, /NoNewPrivileges=true/);
  for (const worker of ['mail', 'reminders', 'logs', 'update']) {
    const unit = readFileSync(`${dir}/units/makerlab-pass-${worker}.service`, 'utf8');
    assert.doesNotMatch(unit, /AmbientCapabilities|CAP_NET_BIND_SERVICE/);
  }
});

test('empty installation confirmation aborts before package or target changes', () => {
  const dir = temp();
  const result = run(`${common}${setupDefinition}
APP_DIR="$TEST_DIR/app"
CONFIG_DIR="$TEST_DIR/config"
DATA_DIR="$TEST_DIR/data"
SCRIPT_DIR="$PWD/script"
require_runtime() { :; }
require_host() { :; }
id() { return 1; }
prompt() { printf -v "$1" '%s' "$3"; }
git() {
  case "$*" in
    *'status --porcelain'*) return 0 ;;
    *'ls-remote'*) printf 'test-revision\\trefs/heads/main\\n' ;;
    *'rev-parse HEAD'*) printf test-revision ;;
    *) return 0 ;;
  esac
}
apt-get() { touch "$TEST_DIR/packages"; }
useradd() { touch "$TEST_DIR/account"; }
main --apply --homeoffice --public-url http://192.168.10.20:8080
`, { TEST_DIR: dir });
  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /Installation abgebrochen/);
  for (const name of ['app', 'config', 'data', 'packages', 'account']) {
    assert.equal(existsSync(`${dir}/${name}`), false, name);
  }
});

test('web startup enables workers after readiness even when delivery is disabled', () => {
  const result = run(`${common}
systemctl() { printf 'SYSTEMCTL %s\\n' "$*"; }
wait_ready() { printf 'READY_CHECKED\\n'; }
runtime_at() { return 1; }
start_runtime
`);
  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /start makerlab-pass.service/);
  assert.match(result.stdout, /READY_CHECKED/);
  assert.match(result.stdout, /enable --now makerlab-pass-reminders.timer makerlab-pass-mail.timer/);
  assert.match(result.stdout, /enable --now makerlab-pass-logs.timer/);
  assert.doesNotMatch(result.stdout, /disable --now/);
  assert.ok(result.stdout.indexOf('READY_CHECKED') < result.stdout.indexOf('enable --now'));
});

test('both notification workers resume after checked web startup', () => {
  const result = run(`${common}
systemctl() { printf 'SYSTEMCTL %s\\n' "$*"; }
wait_ready() { :; }
runtime_at() { [[ $2 == account-mail-enabled ]]; }
start_runtime
`);
  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /enable --now makerlab-pass-reminders.timer makerlab-pass-mail.timer/);
  assert.match(result.stdout, /enable --now makerlab-pass-reminders.timer makerlab-pass-mail.timer/);
});

test('configured terminal starts only after portal readiness', () => {
  const result = run(`${common}
systemctl() { printf 'SYSTEMCTL %s\\n' "$*"; }
wait_ready() { printf 'READY_CHECKED\\n'; }
runtime_at() { [[ $2 == terminal-enabled ]]; }
start_runtime
`);
  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /enable --now makerlab-pass-terminal.service/);
  assert.ok(result.stdout.indexOf('READY_CHECKED') < result.stdout.indexOf('enable --now makerlab-pass-terminal.service'));
});

test('terminal units bind both backends to loopback in an isolated output directory', () => {
  const dir = temp();
  mkdirSync(`${dir}/units`);
  const source = readFileSync(path.join(root, 'script/common.sh'), 'utf8');
  const declaration = 'local units=/etc/systemd/system unit portal_bind="0.0.0.0:$PORT" terminal_bind=\'\'';
  assert.ok(source.includes(declaration));
  const isolated = source.replace(declaration, 'local units="$TEST_DIR/units" unit portal_bind="0.0.0.0:$PORT" terminal_bind=\'\'');
  const result = run(`${isolated}
runtime_at() { case "$2" in terminal-enabled) return 0;; terminal-bind) printf '127.0.0.1:8081';; *) return 1;; esac; }
systemctl() { :; }
systemd-analyze() { :; }
AUTO_UPDATE=no
write_units
`, { TEST_DIR: dir });
  assert.equal(result.status, 0, result.stderr);
  const portal = readFileSync(`${dir}/units/makerlab-pass.service`, 'utf8');
  const terminal = readFileSync(`${dir}/units/makerlab-pass-terminal.service`, 'utf8');
  assert.match(portal, /--bind 127\.0\.0\.1:8080/);
  assert.match(terminal, /--bind 127\.0\.0\.1:8081/);
  assert.match(terminal, /wsgi_terminal:app/);
  assert.doesNotMatch(terminal, /0\.0\.0\.0/);
});

test('service reconfiguration stops the old listener before replacing units', () => {
  const source = readFileSync(path.join(root, 'script/setupMakerLabPassService'), 'utf8');
  const definition = source.slice(source.indexOf('start_summary Dienste'), source.lastIndexOf('main "$@"'));
  const dir = temp();
  mkdirSync(`${dir}/current`);writeFileSync(`${dir}/current/REVISION`, 'synthetic');
  const result = run(`${common}${definition}
APP_DIR="$TEST_DIR"
require_host() { :; }
load_settings() { :; }
require_install() { :; }
runtime_at() { :; }
stop_runtime() { printf 'STOP_OLD\\n'; }
write_units() { printf 'WRITE_UNITS\\n'; }
start_runtime() { printf 'START_NEW\\n'; }
main
`, { TEST_DIR: dir });
  assert.equal(result.status, 0, result.stderr);
  assert.ok(result.stdout.indexOf('STOP_OLD') < result.stdout.indexOf('WRITE_UNITS'));
  assert.ok(result.stdout.indexOf('WRITE_UNITS') < result.stdout.indexOf('START_NEW'));
});

test('service access logs omit request URLs containing bearer links', () => {
  const source = readFileSync(path.join(root, 'script/common.sh'), 'utf8');
  assert.match(source, /--access-logformat '%%\(m\)s %%\(s\)s %%\(L\)s'/);
});

test('confirmed first install configures homeoffice and starts the checked homepage', () => {
  const dir = temp();
  const result = run(`${common}${setupDefinition}${revisionPermissions}
APP_DIR="$TEST_DIR/app"
CONFIG_DIR="$TEST_DIR/config"
DATA_DIR="$TEST_DIR/data"
CONFIG_FILE="$CONFIG_DIR/config.toml"
DEPLOY_FILE="$CONFIG_DIR/deployment.env"
SCRIPT_DIR="$PWD/script"
require_runtime() { :; }
require_host() { umask 027; }
id() { return 1; }
prompt() {
  if [[ $1 == confirm ]]; then printf -v "$1" JA; else printf -v "$1" '%s' "$3"; fi
}
git() {
  case "$*" in
    *'status --porcelain'*) return 0 ;;
    *'ls-remote'*) printf 'test-revision\\trefs/heads/main\\n' ;;
    *'rev-parse HEAD'*) printf test-revision ;;
    *) return 0 ;;
  esac
}
apt-get() { printf 'packages\\n' >> "$TEST_DIR/steps"; }
useradd() { printf 'account\\n' >> "$TEST_DIR/steps"; }
install() {
  if [[ $1 == -d ]]; then
    shift
    while [[ $# -gt 0 ]]; do
      case $1 in -o|-g|-m) shift 2 ;; *) mkdir -p "$1"; shift ;; esac
    done
  else
    local previous='' last='' value
    for value in "$@"; do previous=$last; last=$value; done
    cp "$previous" "$last"
  fi
}
build_release() { RELEASE="$APP_DIR/releases/test-revision"; mkdir -p "$RELEASE"; }
runtime_at() {
  assert_revision_readable
  local release=$1 command=$2
  printf '%s\\n' "$command" >> "$TEST_DIR/steps"
  if [[ $command == init-config ]]; then
    printf 'mode = "homeoffice"\\n' > "$DATA_DIR/initial-config.toml"
    [[ "$*" == *'--mode homeoffice'* ]]
  fi
}
select_release() { printf 'selected\\n' >> "$TEST_DIR/steps"; }
write_units() { printf 'units\\n' >> "$TEST_DIR/steps"; }
start_runtime() { assert_revision_readable; [[ $EXPECTED_REVISION == test-revision ]]; printf 'ready\\n' >> "$TEST_DIR/steps"; }
curl() { [[ "$*" == *'http://127.0.0.1:80/'* ]]; printf 'homepage\\n' >> "$TEST_DIR/steps"; }
main --apply --homeoffice --public-url http://192.168.10.20
`, { TEST_DIR: dir });
  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /Installation abgeschlossen/);
  assert.match(readFileSync(`${dir}/config/deployment.env`, 'utf8'), /DEPLOY_MODE=homeoffice/);
  assert.match(readFileSync(`${dir}/config/deployment.env`, 'utf8'), /AUTO_UPDATE=no/);
  assert.match(readFileSync(`${dir}/config/deployment.env`, 'utf8'), /^PORT=80$/m);
  assert.match(readFileSync(`${dir}/config/deployment.env`, 'utf8'), /PUBLIC_URL=http:\/\/192\.168\.10\.20\n/);
  assert.equal(readFileSync(`${dir}/app/releases/test-revision/REVISION`, 'utf8'), 'test-revision\n');
  assert.match(readFileSync(`${dir}/steps`, 'utf8'), /init-config\nmigrate\ncheck\nselected\nunits\nready\nhomepage/);
});

test('new update makes revision readable before migration and readiness under umask 027', () => {
  const dir = temp();
  mkdirSync(`${dir}/current`, { recursive: true });
  writeFileSync(`${dir}/current/REVISION`, 'old\n');
  const result = run(`${common}${updateDefinition}${revisionPermissions}
APP_DIR="$TEST_DIR"
BACKUP_ROOT="$TEST_DIR/backups"
require_host() { umask 027; }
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
tar() { :; }
cp() { :; }
readlink() { printf '%s/current\\n' "$TEST_DIR"; }
stop_runtime() { printf 'stopped\\n' >> "$TEST_DIR/steps"; }
runtime_at() {
  assert_revision_readable
  printf '%s\\n' "$2" >> "$TEST_DIR/steps"
}
select_release() { printf 'selected\\n' >> "$TEST_DIR/steps"; }
write_units() { :; }
start_runtime() {
  assert_revision_readable
  [[ $EXPECTED_REVISION == target ]]
  printf 'ready\\n' >> "$TEST_DIR/steps"
}
main
`, { TEST_DIR: dir });
  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /Update erfolgreich/);
  assert.equal(readFileSync(`${dir}/candidate/REVISION`, 'utf8'), 'target\n');
  assert.match(readFileSync(`${dir}/steps`, 'utf8'), /stopped\nmigrate\ncheck\nselected\nready/);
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
