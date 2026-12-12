#!/usr/bin/env bash
# Shared operations for Debian 13 LXC. See docu/Betrieb.md for runtime contract.
set -Eeuo pipefail

APP_USER=makerlab-pass
APP_DIR=/opt/makerlab-pass
CONFIG_DIR=/etc/makerlab-pass
DATA_DIR=/var/lib/makerlab-pass
BACKUP_ROOT=/var/backups/makerlab-pass
CONFIG_FILE=$CONFIG_DIR/config.toml
DEPLOY_FILE=$CONFIG_DIR/deployment.env
SERVICE=makerlab-pass.service
REPO_URL=https://github.com/know-how-schmiede/MakerLab-Pass.git
BRANCH=main
PORT=8080
WORKERS=2
PUBLIC_URL=''
AUTO_UPDATE=yes
DEPLOY_MODE=production
export GIT_TERMINAL_PROMPT=0 GIT_ASKPASS=/bin/false SSH_ASKPASS=/bin/false

die() { printf 'FEHLER: %s\n' "$*" >&2; return 1; }
prompt() {
  local _makerlab_prompt_input
  read -r -p "$2 [${3:-}]: " _makerlab_prompt_input || die 'Eingabe abgebrochen.'
  printf -v "$1" '%s' "${_makerlab_prompt_input:-${3:-}}"
}
summary() {
  local status=$?
  trap - EXIT
  set +e
  printf '\n============================================================\n'
  printf ' MAKERLAB PASS – %s\n' "${ACTION:-Betrieb}"
  printf ' Ergebnis: %s | Exit-Code: %s\n' "${RESULT:-Nicht abgeschlossen}" "$status"
  printf ' Code: %s/current\n Daten: %s\n Konfiguration: %s\n' "$APP_DIR" "$DATA_DIR" "$CONFIG_FILE"
  printf ' Web-Worker: %s | Port: %s | Auto-Update: %s\n' "$WORKERS" "$PORT" "$AUTO_UPDATE"
  printf ' Portal: %s\n' "${PUBLIC_URL:-Noch nicht konfiguriert}"
  if [[ -r $APP_DIR/current/version.py ]]; then
    printf ' Version: '
    sed -n 's/^__version__ = "\([^"]*\)"/\1/p' "$APP_DIR/current/version.py"
  fi
  [[ -z ${BACKUP:-} ]] || printf ' Sicherung: %s (%s)\n' "$BACKUP" "${BACKUP_STATE:-unvollstaendig}"
  if [[ -d /run/systemd/system ]]; then
    printf ' Webdienst: '; systemctl is-active "$SERVICE"
    printf ' Timer:\n'; systemctl list-timers 'makerlab-pass-*' --no-pager
  fi
  printf '\n Befehle:\n  bash %s/current/script/statusMakerLabPass\n' "$APP_DIR"
  printf '  bash %s/current/script/upDateMakerLabPassService\n' "$APP_DIR"
  printf '  journalctl -u %s -n 80 --no-pager\n' "$SERVICE"
  printf ' Details/Wiederherstellung: docu/Betrieb.md\n'
  printf ' Ersten Admin einrichten: docu/Installation-und-Updates.md (Nach der Installation).\n'
  printf ' SMTP und Erinnerungen: im Backend unter Settings > Email einrichten.\n'
  printf ' Terminal: getrennten HTTPS-/mTLS-Zugang gemaess docu/NFC-und-Anwesenheit.md einrichten.\n'
  printf '============================================================\n'
  exit "$status"
}
start_summary() { ACTION=$1; RESULT='Abgebrochen oder fehlgeschlagen'; trap summary EXIT; }
require_runtime() {
  local base=$1 file
  for file in requirements.lock wsgi.py tools/runtime.py version.py; do
    [[ -s $base/$file ]] || die "Backend noch nicht installationsfaehig: $file fehlt; siehe docu/Betrieb.md."
  done
}
require_host() {
  [[ $EUID -eq 0 ]] || die 'Als root im Debian-13-LXC ausfuehren.'
  # Trusted operating system metadata, never repository configuration.
  . /etc/os-release
  [[ $ID == debian && $VERSION_ID == 13 ]] || die 'Debian 13 erforderlich.'
  [[ $(systemd-detect-virt --container) == lxc ]] || die 'Im LXC-Container ausfuehren, nicht auf dem Proxmox-Host.'
  [[ -d /run/systemd/system ]] || die 'systemd muss im Container laufen.'
  umask 027
  exec 9>/run/lock/makerlab-pass-maintenance.lock
  flock -n 9 || die 'Eine andere Wartung laeuft bereits.'
}
validate_settings() {
  [[ $REPO_URL == https://github.com/know-how-schmiede/MakerLab-Pass.git ]] || die 'Nur das Projekt-Repository ist zugelassen.'
  git check-ref-format --branch "$BRANCH" >/dev/null
  if [[ $DEPLOY_MODE == homeoffice && $PORT == 80 ]]; then
    : # Standard HTTP port; the web unit receives only the required bind capability.
  else
    [[ $PORT =~ ^[0-9]{4,5}$ ]] && ((10#$PORT >= 1024 && 10#$PORT <= 65535)) || die 'Port 1024 bis 65535 erforderlich; im HTTP-Testbetrieb auch Port 80.'
  fi
  [[ $WORKERS =~ ^[1-8]$ ]] || die '1 bis 8 Web-Worker erforderlich.'
  [[ $DEPLOY_MODE == production || $DEPLOY_MODE == homeoffice ]] || die 'Betriebsmodus: production oder homeoffice.'
  if [[ $DEPLOY_MODE == production ]]; then
    [[ $PUBLIC_URL =~ ^https://[a-zA-Z0-9.-]+(:[0-9]{1,5})?$ ]] || die 'Oeffentliche HTTPS-Adresse ohne Pfad angeben.'
  else
    [[ $PUBLIC_URL =~ ^http://([0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3})(:([0-9]{1,5}))?$ ]] || die 'Homeoffice: http://private-IPv4 oder http://private-IPv4:Port angeben.'
    local address=${BASH_REMATCH[1]} url_port=${BASH_REMATCH[3]:-80} a b c d octet
    IFS=. read -r a b c d <<< "$address"
    for octet in "$a" "$b" "$c" "$d"; do
      ((10#$octet <= 255)) || die 'Ungueltige IPv4-Adresse.'
    done
    ((10#$a == 10 || 10#$a == 127 || (10#$a == 192 && 10#$b == 168) || (10#$a == 172 && 10#$b >= 16 && 10#$b <= 31))) || die 'Homeoffice: private IPv4-Adresse erforderlich.'
    ((10#$url_port == 10#$PORT)) || die 'Homeoffice: URL-Port muss dem HTTP-Port entsprechen.'
  fi
  [[ $AUTO_UPDATE == yes || $AUTO_UPDATE == no ]] || die 'Auto-Update: yes oder no.'
}
load_settings() {
  [[ -f $DEPLOY_FILE && ! -L $DEPLOY_FILE ]] || die 'Installationskonfiguration fehlt.'
  [[ $(stat -c %u "$DEPLOY_FILE") == 0 ]] || die 'Installationskonfiguration muss root gehoeren.'
  local mode
  mode=$(stat -c %a "$DEPLOY_FILE")
  (( (8#$mode & 8#022) == 0 )) || die 'Installationskonfiguration darf nicht gruppen-/weltbeschreibbar sein.'
  # Root-owned local file generated with printf %q, not a file from GitHub.
  source "$DEPLOY_FILE"
  validate_settings
}
as_app() { runuser -u "$APP_USER" -- "$@"; }
runtime_at() {
  local release=$1
  shift
  (cd -- "$release" && as_app env MAKERLAB_PASS_CONFIG="$CONFIG_FILE" PYTHONDONTWRITEBYTECODE=1 "$release/.venv/bin/python" "$release/tools/runtime.py" "$@")
}
require_install() {
  [[ -L $APP_DIR/current && -d $APP_DIR/repository/.git && -f $CONFIG_FILE ]] || die 'Zuerst setupMakerLabPass ausfuehren.'
  require_runtime "$APP_DIR/current"
}
build_release() {
  local revision=$1
  RELEASE=$APP_DIR/releases/$revision
  [[ ! -e $RELEASE ]] || die "Release-Verzeichnis existiert bereits: $RELEASE (unvollstaendigen Versuch manuell pruefen)."
  install -d -m 0755 "$RELEASE"
  git -C "$APP_DIR/repository" archive "$revision" | tar -x -C "$RELEASE"
  require_runtime "$RELEASE"
  chown -R root:root "$RELEASE"
  chmod -R go-w "$RELEASE"
  chmod -R a+rX "$RELEASE"
  install -d -o "$APP_USER" -g "$APP_USER" -m 0755 "$RELEASE/.venv"
  as_app python3 -m venv "$RELEASE/.venv"
  as_app "$RELEASE/.venv/bin/python" -m pip install --no-input --require-hashes -r "$RELEASE/requirements.lock"
  [[ -x $RELEASE/.venv/bin/gunicorn ]] || die 'Gunicorn fehlt im Dependency-Lock.'
  chown -R root:root "$RELEASE/.venv"
  chmod -R go-w "$RELEASE/.venv"
  # venv directories created under umask 027 must remain traversable after chown.
  chmod -R a+rX "$RELEASE/.venv"
}
select_release() {
  ln -s "$1" "$APP_DIR/current.next"
  mv -Tf "$APP_DIR/current.next" "$APP_DIR/current"
}
wait_ready() {
  local attempt response
  for attempt in {1..20}; do
    if systemctl is-active --quiet "$SERVICE"; then
      response=$(curl --fail --silent --max-time 2 "http://127.0.0.1:$PORT/health/ready") || response=''
      # Endpoint must return the running release commit, not just HTTP 200.
      if [[ $response == "$EXPECTED_REVISION" ]]; then return 0; fi
    fi
    sleep 1
  done
  die 'Bereitschaftspruefung fehlgeschlagen; Journal und Sicherung pruefen.'
}
stop_runtime() {
  if systemctl list-unit-files makerlab-pass-terminal.service --no-legend | grep -q '^makerlab-pass-terminal.service'; then
    systemctl stop makerlab-pass-terminal.service
  fi
  systemctl stop makerlab-pass-reminders.timer makerlab-pass-mail.timer
  if systemctl list-unit-files makerlab-pass-logs.timer --no-legend | grep -q '^makerlab-pass-logs.timer'; then
    systemctl stop makerlab-pass-logs.timer makerlab-pass-logs.service
  fi
  systemctl stop makerlab-pass-reminders.service makerlab-pass-mail.service "$SERVICE"
}
start_runtime() {
  systemctl start "$SERVICE"
  wait_ready
  # Workers check current database settings on every run. This also processes
  # test messages while delivery is disabled; the web app needs no systemd rights.
  systemctl enable --now makerlab-pass-reminders.timer makerlab-pass-mail.timer
  systemctl enable --now makerlab-pass-logs.timer
  if runtime_at "$APP_DIR/current" terminal-enabled; then
    systemctl enable --now makerlab-pass-terminal.service
    systemctl is-active --quiet makerlab-pass-terminal.service || die 'Terminaldienst nicht aktiv.'
  elif [[ -f /etc/systemd/system/makerlab-pass-terminal.service ]]; then
    systemctl disable --now makerlab-pass-terminal.service
  fi
}
write_units() {
  local units=/etc/systemd/system unit portal_bind="0.0.0.0:$PORT" terminal_bind=''
  local web_bind_capabilities=''
  if [[ $DEPLOY_MODE == homeoffice && $PORT == 80 ]]; then
    web_bind_capabilities=$'CapabilityBoundingSet=CAP_NET_BIND_SERVICE\nAmbientCapabilities=CAP_NET_BIND_SERVICE'
  fi
  if runtime_at "$APP_DIR/current" terminal-enabled; then
    portal_bind="127.0.0.1:$PORT"
    terminal_bind=$(runtime_at "$APP_DIR/current" terminal-bind)
    [[ $terminal_bind == 127.0.0.1:* && ${terminal_bind##*:} != "$PORT" ]] || die 'Terminalport kollidiert mit Webport.'
  fi
  cat > "$units/$SERVICE" <<EOF
[Unit]
Description=MakerLab Pass web
After=network.target

[Service]
User=$APP_USER
Group=$APP_USER
WorkingDirectory=$APP_DIR/current
Environment=MAKERLAB_PASS_CONFIG=$CONFIG_FILE
Environment=PYTHONDONTWRITEBYTECODE=1
ExecStart=$APP_DIR/current/.venv/bin/gunicorn --bind $portal_bind --workers $WORKERS --worker-class sync --timeout 300 --access-logfile - --access-logformat '%%(m)s %%(s)s %%(L)s' --error-logfile - wsgi:app
Restart=on-failure
RestartSec=5
TimeoutStopSec=90
UMask=0027
$web_bind_capabilities
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=$DATA_DIR

[Install]
WantedBy=multi-user.target
EOF
  if [[ -n $terminal_bind ]]; then
    # Same sandbox and secrets as the portal, but a separate app and cookie.
    sed "s/--bind $portal_bind/--bind $terminal_bind/; s/wsgi:app/wsgi_terminal:app/; s/Description=MakerLab Pass web/Description=MakerLab Pass restricted terminal/" \
      "$units/$SERVICE" > "$units/makerlab-pass-terminal.service"
    chmod 0644 "$units/makerlab-pass-terminal.service"
    systemd-analyze verify "$units/makerlab-pass-terminal.service"
  fi
  for unit in reminders mail logs; do
    local command='prepare-reminders'
    [[ $unit != mail ]] || command='send-mail --limit 20'
    [[ $unit != logs ]] || command='process-logs'
    cat > "$units/makerlab-pass-$unit.service" <<EOF
[Unit]
Description=MakerLab Pass $unit
After=network.target

[Service]
Type=oneshot
User=$APP_USER
Group=$APP_USER
WorkingDirectory=$APP_DIR/current
Environment=MAKERLAB_PASS_CONFIG=$CONFIG_FILE
Environment=PYTHONDONTWRITEBYTECODE=1
ExecStart=$APP_DIR/current/.venv/bin/python $APP_DIR/current/tools/runtime.py $command
TimeoutStartSec=240
TimeoutStopSec=90
UMask=0027
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=$DATA_DIR
EOF
  done
  cat > "$units/makerlab-pass-reminders.timer" <<EOF
[Unit]
Description=MakerLab Pass expiry check (hourly)
[Timer]
OnCalendar=hourly
Persistent=true
RandomizedDelaySec=120
Unit=makerlab-pass-reminders.service
[Install]
WantedBy=timers.target
EOF
  cat > "$units/makerlab-pass-mail.timer" <<EOF
[Unit]
Description=MakerLab Pass outbox
[Timer]
OnActiveSec=15s
OnUnitInactiveSec=30s
Unit=makerlab-pass-mail.service
[Install]
WantedBy=timers.target
EOF
  cat > "$units/makerlab-pass-logs.timer" <<EOF
[Unit]
Description=MakerLab Pass daily log export and retention
[Timer]
OnActiveSec=15s
OnUnitInactiveSec=60s
Unit=makerlab-pass-logs.service
[Install]
WantedBy=timers.target
EOF
  cat > "$units/makerlab-pass-update.service" <<EOF
[Unit]
Description=MakerLab Pass unattended GitHub update
After=network-online.target
Wants=network-online.target
[Service]
Type=oneshot
WorkingDirectory=$APP_DIR/current
ExecStart=/bin/bash $APP_DIR/current/script/upDateMakerLabPassService
TimeoutStartSec=1800
UMask=0077
EOF
  cat > "$units/makerlab-pass-update.timer" <<EOF
[Unit]
Description=MakerLab Pass daily update
[Timer]
OnCalendar=*-*-* 03:30:00 Europe/Berlin
RandomizedDelaySec=15m
Persistent=true
Unit=makerlab-pass-update.service
[Install]
WantedBy=timers.target
EOF
  for unit in "$SERVICE" makerlab-pass-{reminders,mail,logs,update}.{service,timer}; do
    [[ -f $units/$unit ]] || continue
    chmod 0644 "$units/$unit"
    systemd-analyze verify "$units/$unit"
  done
  systemctl daemon-reload
  systemctl enable "$SERVICE"
  if [[ $AUTO_UPDATE == yes ]]; then
    systemctl enable --now makerlab-pass-update.timer
  else
    systemctl disable --now makerlab-pass-update.timer
  fi
}
