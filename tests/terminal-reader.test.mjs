import test from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {mkdtempSync,mkdirSync,writeFileSync,readFileSync,existsSync,statSync} from 'node:fs';
import path from 'node:path';
const root=process.cwd();
mkdirSync(path.join(root,'.test-artifacts'),{recursive:true});
const bash='C:/Program Files/Git/bin/bash.exe';
const source=readFileSync('script/setupMakerLabPassTerminalReader','utf8');
const main=source.slice(source.indexOf('main() {'),source.lastIndexOf('main "$@"'));
const run=(input,env={})=>spawnSync(process.env.BASH_BIN || (process.platform==='win32'?bash:'bash'),['--noprofile','--norc','-s'],{
  cwd:root,input,encoding:'utf8',windowsHide:true,env:{...process.env,...env}});
const temporary=()=>mkdtempSync(path.join(root,'.test-artifacts','terminal-reader-')).replaceAll('\\','/');
const fixture=`source script/common.sh
source script/kiosk-common.sh
${main}
SCRIPT_DIR="$PWD/script"
KIOSK_DIR="$TEST_DIR/code"
KIOSK_CONFIG="$TEST_DIR/config"
KIOSK_UNITS="$TEST_DIR/units"
READER_DIR="$KIOSK_DIR/reader"
READER_CONFIG="$KIOSK_CONFIG/reader.toml"
POLKIT_DIR="$TEST_DIR/polkit"
APP_DIR="$TEST_DIR/server"
CONFIG_DIR="$TEST_DIR/server-config"
READER_NAME=''
require_host(){ :; }
id(){ return 0; }
`;
const fakeCommands=`
apt-get(){ printf 'packages\n' >> "$TEST_DIR/actions"; }
systemctl(){ printf '%s\n' "$*" >> "$TEST_DIR/actions"; }
systemd-analyze(){ :; }
chown(){ :; }
python3(){ "$TEST_PYTHON" "$@"; }
`;
test('terminal reader script parses and preview is read only',()=>{
  const parsed=run('bash -n script/setupMakerLabPassTerminalReader');assert.equal(parsed.status,0,parsed.stderr);
  const dir=temporary();
  const result=run(`${fixture}
main --plan --prepare --server-url http://192.168.10.20:8080`,{TEST_DIR:dir});
  assert.equal(result.status,0,result.stderr);assert.match(result.stdout,/keine Aenderung/);
  assert.equal(existsSync(dir+'/code'),false);assert.equal(existsSync(dir+'/config'),false);
});
test('declined or absent approval leaves packages and targets unchanged',()=>{
  for(const answer of ['', 'nein']){
    const dir=temporary();mkdirSync(dir+'/config');writeFileSync(dir+'/config/kiosk.env','KIOSK_URL=http://192.168.10.20:8080\n');
    const result=run(`${fixture}${fakeCommands}
main --apply --prepare --server-url http://192.168.10.20:8080 <<< "$TEST_ANSWER"`,{TEST_DIR:dir,TEST_ANSWER:answer});
    assert.equal(result.status,0,result.stderr);assert.equal(existsSync(dir+'/actions'),false);assert.equal(existsSync(dir+'/code'),false);
  }
});

test('real confirmation accepts JA for preparation without configuring the display',()=>{
  const dir=temporary();mkdirSync(dir+'/config');
  const original='KIOSK_URL=http://192.168.10.20:8080\nKIOSK_SIZE=1280x800\n';
  writeFileSync(dir+'/config/kiosk.env',original);
  const result=run(`${fixture}${fakeCommands}
umask 0077
main --apply --prepare --server-url http://192.168.10.20:8080 <<< 'JA'`,{TEST_DIR:dir});
  assert.equal(result.status,0,result.stderr);assert.match(result.stdout,/Vorbereitung abgeschlossen/);
  assert.match(readFileSync(dir+'/actions','utf8'),/packages/);
  assert.ok(existsSync(dir+'/code/reader/tools/nfc_reader.py'));
  if(process.platform!=='win32'){
    assert.equal(statSync(dir+'/polkit/49-makerlab-reader.rules').mode & 0o777,0o644);
  }
  assert.equal(readFileSync(dir+'/config/kiosk.env','utf8'),original);
  assert.equal(existsSync(dir+'/config/reader.toml'),false);
  assert.equal(existsSync(dir+'/units/makerlab-pass-reader.service'),false);
});

test('end of confirmation input aborts before installation',()=>{
  const dir=temporary();mkdirSync(dir+'/config');writeFileSync(dir+'/config/kiosk.env','KIOSK_URL=http://192.168.10.20:8080\n');
  const result=run(`${fixture}${fakeCommands}
main --apply --prepare --server-url http://192.168.10.20:8080 < /dev/null`,{TEST_DIR:dir});
  assert.notEqual(result.status,0);assert.match(result.stderr,/Eingabe abgebrochen/);
  assert.equal(existsSync(dir+'/actions'),false);assert.equal(existsSync(dir+'/code'),false);
});

test('package installation failure leaves reader files and kiosk settings untouched',()=>{
  const dir=temporary();mkdirSync(dir+'/config');
  const original='KIOSK_URL=http://192.168.10.20:8080\nKIOSK_SIZE=1280x800\n';
  writeFileSync(dir+'/config/kiosk.env',original);
  const result=run(`${fixture}${fakeCommands}
apt-get(){ if [[ $1 == install ]]; then return 100; fi; }
main --apply --prepare --server-url http://192.168.10.20:8080 <<< 'JA'`,{TEST_DIR:dir});
  assert.equal(result.status,100,result.stderr);
  assert.equal(readFileSync(dir+'/config/kiosk.env','utf8'),original);
  for(const target of ['code','polkit','units','config/reader.toml','actions']){
    assert.equal(existsSync(dir+'/'+target),false,target);
  }
});

test('invalid targets and unknown reader fail before mutation',()=>{
  for(const args of ['--server-url http://8.8.8.8:8080 --prepare','--server-url http://192.168.10.20:8080']){
    const dir=temporary();const result=run(`${fixture}${fakeCommands}
main --apply ${args}`,{TEST_DIR:dir});assert.notEqual(result.status,0);assert.equal(existsSync(dir+'/actions'),false);
  }
});
test('confirmed reader install preserves screen settings and writes isolated local service',()=>{
  const dir=temporary();mkdirSync(dir+'/config');mkdirSync(dir+'/units');
  writeFileSync(dir+'/config/kiosk.env','KIOSK_URL=http://192.168.10.20:8080\nKIOSK_SIZE=1280x800\nCUSTOM_KEEP=yes\n');
  const key='S'.repeat(43);
  const result=run(`${fixture}${fakeCommands}
main --apply --server-url http://192.168.10.20:8080 --reader 'Synthetic Contactless Reader' <<< "$TEST_ANSWER
$TEST_KEY"`,{
    TEST_DIR:dir,TEST_ANSWER:'JA',TEST_KEY:key,TEST_PYTHON:process.env.TEST_PYTHON || (process.platform==='win32'?path.join(root,'.venv','Scripts','python.exe').replaceAll('\\','/'):'/usr/bin/python3')});
  assert.equal(result.status,0,result.stderr);assert.ok(!result.stdout.includes(key));
  const env=readFileSync(dir+'/config/kiosk.env','utf8');assert.match(env,/KIOSK_URL=http:\/\/127.0.0.1:8765/);assert.match(env,/CUSTOM_KEEP=yes/);assert.match(env,/KIOSK_SIZE=1280x800/);
  const unit=readFileSync(dir+'/units/makerlab-pass-reader.service','utf8');assert.match(unit,/User=makerlab-kiosk/);assert.match(unit,/Restart=always/);assert.ok(!unit.includes(key));
  const config=readFileSync(dir+'/config/reader.toml','utf8');assert.ok(config.includes(key));assert.match(config,/http_test = true/);
  assert.ok(existsSync(dir+'/code/reader/tools/nfc_errors.py'));
});
