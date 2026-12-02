#!/usr/bin/env bash
# Dedicated test-terminal setup; server helpers supply validation and host checks.
set -Eeuo pipefail
KIOSK_USER=makerlab-kiosk
KIOSK_DIR=/opt/makerlab-pass-kiosk
KIOSK_CONFIG=/etc/makerlab-pass-kiosk
KIOSK_DATA=/var/lib/makerlab-pass-kiosk
KIOSK_UNITS=/etc/systemd/system
XRDP_CONFIG=/etc/xrdp
KIOSK_URL=''
KIOSK_SIZE=1280x800

validate_kiosk() {
  [[ -n $KIOSK_URL ]] || die '--server-url mit der Adresse des separaten Servers angeben.'
  PUBLIC_URL=$KIOSK_URL
  DEPLOY_MODE=production
  if [[ $KIOSK_URL == http://* ]]; then
    DEPLOY_MODE=homeoffice
    [[ $KIOSK_URL =~ :([0-9]{4,5})$ ]] || die 'HTTP-Testadresse mit Port angeben.'
    PORT=${BASH_REMATCH[1]}
  fi
  validate_settings
  [[ ! $KIOSK_URL =~ ^https?://(127\.|localhost([:/]|$)) ]] || die 'Separaten Server verwenden, nicht localhost.'
  [[ $KIOSK_SIZE =~ ^([0-9]{3,4})x([0-9]{3,4})$ ]] || die 'Bildgroesse als BreitexHoehe angeben.'
  local width=${BASH_REMATCH[1]} height=${BASH_REMATCH[2]}
  ((10#$width >= 800 && 10#$width <= 3840 && 10#$height >= 600 && 10#$height <= 2160)) || die 'Bildgroesse: 800x600 bis 3840x2160.'
}

kiosk_summary() {
  local status=$?
  trap - EXIT
  printf '\nMAKERLAB PASS KIOSK | Ergebnis: %s | Exit-Code: %s\n' "${RESULT:-Nicht abgeschlossen}" "$status"
  printf 'Server: %s | Bildschirm: %s | RDP: TCP 3389 | VNC: nur localhost:5901\n' "${KIOSK_URL:-nicht angegeben}" "$KIOSK_SIZE"
  printf 'Version der Quelle: %s\n' "$KIOSK_VERSION"
  exit "$status"
}

write_kiosk_files() {
  install -d -o root -g root -m 0755 "$KIOSK_DIR" "$KIOSK_CONFIG"
  install -d -o "$KIOSK_USER" -g "$KIOSK_USER" -m 0700 "$KIOSK_DATA"
  install -o root -g root -m 0755 "$SCRIPT_DIR/../kiosk/session.sh" "$SCRIPT_DIR/../kiosk/browser.sh" "$KIOSK_DIR/"
  install -o root -g root -m 0755 "$SCRIPT_DIR/statusMakerLabPassKiosk" "$KIOSK_DIR/"
  printf 'KIOSK_URL=%q\nKIOSK_SIZE=%q\n' "$KIOSK_URL" "$KIOSK_SIZE" > "$KIOSK_CONFIG/kiosk.env"
  printf '%s\n' "$KIOSK_VERSION" > "$KIOSK_DIR/VERSION"
  chmod 0644 "$KIOSK_CONFIG/kiosk.env" "$KIOSK_DIR/VERSION"
  cat > "$KIOSK_UNITS/makerlab-pass-kiosk.service" <<EOF
[Unit]
Description=MakerLab Pass persistent test screen and kiosk browser
Wants=network-online.target
After=network-online.target
StartLimitIntervalSec=0

[Service]
Type=simple
User=$KIOSK_USER
Group=$KIOSK_USER
WorkingDirectory=$KIOSK_DATA
Environment=XDG_RUNTIME_DIR=/run/makerlab-pass-kiosk
RuntimeDirectory=makerlab-pass-kiosk
RuntimeDirectoryMode=0700
UMask=0077
ExecStart=/usr/bin/tigervncserver :1 -fg -localhost yes -SecurityTypes VncAuth -PasswordFile $KIOSK_DATA/vnc.passwd -geometry $KIOSK_SIZE -depth 24 -AlwaysShared -AcceptCutText=0 -SendCutText=0 -xstartup $KIOSK_DIR/session.sh
Restart=always
RestartSec=5
KillMode=control-group
TimeoutStopSec=20

[Install]
WantedBy=multi-user.target
EOF
  # This is a fresh, dedicated container. Keep the vendor configuration for review.
  cp -p "$XRDP_CONFIG/xrdp.ini" "$XRDP_CONFIG/xrdp.ini.before-makerlab"
  cat > "$XRDP_CONFIG/xrdp.ini" <<EOF
[Globals]
ini_version=1
fork=true
port=3389
security_layer=tls
ssl_protocols=TLSv1.2, TLSv1.3
certificate=$KIOSK_CONFIG/rdp-cert.pem
key_file=$KIOSK_CONFIG/rdp-key.pem
autorun=kiosk
allow_channels=false
max_bpp=24
bitmap_cache=true
bitmap_compression=true
ls_title=MakerLab Pass Testkiosk

[Logging]
LogFile=xrdp.log
LogLevel=INFO
EnableSyslog=true

[kiosk]
name=MakerLab Pass Kiosk
lib=libvnc.so
ip=127.0.0.1
port=5901
username=na
password=ask
code=0
EOF
  chmod 0644 "$XRDP_CONFIG/xrdp.ini" "$KIOSK_UNITS/makerlab-pass-kiosk.service"
}
