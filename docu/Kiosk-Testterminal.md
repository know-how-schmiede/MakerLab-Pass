# Kiosk-Testterminal im separaten LXC

[README](../README.md) · [Betrieb](Betrieb.md) · [Arbeitsanweisung](Arbeitsanweisung-Codex.md) · [Roadmap](Roadmap.md) · [Timeline](Timeline.md)

**Version:** 0.1.1 · **Stand:** 2. Dezember 2026 · **Status:** Setup implementiert und lokal simuliert; LXC-Abnahme offen

Der Nutzer hat Chromium, Openbox und Windows-Remotedesktop (xrdp) ausgewählt. Der separate Debian-13-LXC bekommt einen virtuellen Bildschirm mit TigerVNC. Ein systemd-Dienst startet Bildschirm, Openbox und Chromium bereits beim Containerstart. xrdp verbindet Windows mit dieser laufenden Sitzung. Das Schließen der Remotedesktop-Verbindung beendet den Browser nicht. Sichtbar startet nur Chromium; ein Desktop-Panel oder Dateimanager wird nicht gestartet.

Version 0.1.1 öffnet die vorhandene Statusseite des separaten MakerLab-Pass-Servers. Das ist die Vorbereitung des Testterminals. Stationsregistrierung, mTLS, NFC, Mitarbeiteranmeldung und die eigentliche Terminaloberfläche folgen später. Es werden noch keine geschützten Terminalfunktionen freigeschaltet. Die ausgewählte RDP-Fernanzeige ersetzt die verbindliche spätere mTLS-Stationsidentität nicht.

## Container vorbereiten

In Proxmox einen **zusätzlichen unprivilegierten Debian-13-LXC** anlegen. Den bestehenden Server-LXC weiterlaufen lassen. Als unbestätigter Startwert für den Kiosk sind **2 vCPU, 2 GB RAM und 16 GB Disk** vorgesehen; Speicher und CPU im Test messen. Für diese virtuelle Anzeige werden keine GPU-/USB-Freigaben eingerichtet. Chromium behält seine Sandbox. Falls diese im konkreten LXC nicht funktioniert, Journal und Containerkonfiguration prüfen; `--no-sandbox` ist kein Bestandteil dieses Setups.

Für die Einrichtung die Konsole des neuen Kiosk-Containers als root öffnen. `cat /etc/os-release` muss Debian 13 und `systemd-detect-virt --container` den Wert `lxc` zeigen. Betriebssystempflege erfolgt wie beim Server separat mit `apt-get update` und `apt-get upgrade`. Die Skripte erstellen keinen Proxmox-Container und führen kein vollständiges Debian-Upgrade aus.

Der Kiosk muss den Server über dessen private Adresse erreichen. Für Remotedesktop TCP **3389** ausschließlich vom vorgesehenen Arbeitsplatz beziehungsweise Testnetz zum Kiosk erlauben. TCP **5901** bleibt an Loopback im Kiosk gebunden und benötigt keine Netzwerkfreigabe. Firewall und konkrete Netze werden außerhalb des Skripts festgelegt.

## Projekt laden und Vorschau ansehen

Im Kiosk-Container einzeln ausführen:

```bash
apt-get update
apt-get install -y git ca-certificates
git clone https://github.com/know-how-schmiede/MakerLab-Pass.git /root/MakerLab-Pass
cd /root/MakerLab-Pass
read -r -p "Adresse des separaten Servers, z.B. http://SERVER-IP:8080: " MAKERLAB_KIOSK_URL
bash script/setupMakerLabPassKiosk --plan --server-url "$MAKERLAB_KIOSK_URL"
```

Ein bestehender sauberer Download-Ordner wird mit `git pull --ff-only` aktualisiert, wie in der [Einsteigeranleitung](Installation-und-Updates.md#falls-der-projektordner-schon-existiert). Der neue Kiosk-Code muss dafür auf dem gewählten GitHub-Stand verfügbar sein; lokal vorbereitete Änderungen sind noch kein veröffentlichter Stand.

Die Eingabe bezeichnet die **Serveradresse**, nicht die Adresse des Kiosk-Containers. Die bestätigte Homeoffice-Serveradresse ist `http://192.168.1.167:8080`; nur in dieser Testumgebung verwenden und bei einer geänderten Server-IP anpassen. `localhost` würde auf den Kiosk selbst zeigen und wird abgewiesen. Unterstützt sind eine HTTPS-Adresse ohne Pfad oder eine private HTTP-IPv4-Adresse mit Port von 1024 bis 65535. Zugangsdaten gehören nicht in die URL.

### Falls das Kiosk-Skript fehlt

`bash: script/setupMakerLabPassKiosk: No such file or directory` bedeutet, dass die Skriptdatei im Download-Ordner fehlt. Beim ersten gemeldeten Versuch war Version 0.1.1 nur lokal vorbereitet und noch nicht auf GitHub verfügbar. Dieser Fehler entsteht vor dem Skriptstart; eine Kioskinstallation hat dadurch nicht begonnen.

Nach Bereitstellung des neuen Stands im bestehenden Ordner aktualisieren, nicht erneut klonen:

```bash
cd /root/MakerLab-Pass
git status --short
git pull --ff-only
ls -l script/setupMakerLabPassKiosk
bash script/setupMakerLabPassKiosk --plan --server-url http://192.168.1.167:8080
```

Nur bei leerer Ausgabe von `git status --short` mit `git pull` fortfahren. Bei lokalen Änderungen oder einem Fehler anhalten und die Meldung prüfen. Der letzte Befehl verwendet die bestätigte Homeoffice-Serveradresse und ist eine schreibfreie Vorschau. Die Adresse vollständig mit **`http://`** angeben; `192.168.1.167:8080` allein ist keine gültige URL. Die direkte Angabe im Befehl ersetzt eine zuvor unvollständig gesetzte Eingabevariable.

Die Vorschau zeigt Quelle, Version, Zielpfade, Anzeige und Netzwerkports. Sie legt keine Installationsziele an und benötigt keine root-Rechte. Die Hostprüfung erfolgt bei `--apply` vor der Bestätigung. Eine andere Bildschirmgröße kann ausdrücklich mit `--display-size 1920x1080` gewählt werden; Standard ist `1280x800`.

## Kiosk installieren

Wenn die Vorschau stimmt, im gleichen Download-Ordner ausführen:

```bash
bash script/setupMakerLabPassKiosk --apply --server-url "$MAKERLAB_KIOSK_URL"
```

Das Skript prüft Debian 13, LXC und systemd und verweigert die Installation neben einem MakerLab-Pass-Server sowie bei vorhandenen Kioskpfaden, einem vorhandenen Kioskkonto oder bereits eingerichtetem xrdp. Es ist für den ersten Lauf in einem separaten Container vorgesehen. Bei einem abgebrochenen Teillauf die konkrete Ursache prüfen; das Setup überschreibt keine bestehende Einrichtung.

Vor Paket-, Konto- und Installationsänderungen fragt es **„Kiosk mit diesen Werten installieren? JA/nein“**. Nur `JA` startet die Installation. Enter oder eine andere Antwort bricht ab. Danach werden Pakete installiert, das Konto `makerlab-kiosk` und die Dateien eingerichtet. Es werden keine Serverdaten oder Serverdienste verändert.

Anschließend fragt `tigervncpasswd` interaktiv nach einem **eigenen Passwort für die Fernanzeige** und dessen Wiederholung. Die Eingabe ist unsichtbar. Mindestens sechs Zeichen sind erforderlich; **nur die ersten acht Zeichen sind wirksam**. Kein Hochschul- oder Portalpasswort verwenden. Die Frage nach einem zusätzlichen View-only-Passwort mit `n` beantworten. Das Skript setzt oder beantwortet dieses Passwort nicht automatisch. Die Passwortdatei liegt beim Kioskkonto mit Modus `0600`; VNC-Passwortdateien sind nur verschleiert gespeichert. [Debian: tigervncpasswd](https://manpages.debian.org/trixie/tigervnc-tools/tigervncpasswd.1.en.html)

Das Setup erstellt ein eigenes, selbstsigniertes TLS-Zertifikat für RDP und zeigt dessen SHA-256-Fingerabdruck. Der private Schlüssel verbleibt lokal. Das Zertifikat gilt ein Jahr; seine Erneuerung ist ein späterer Wartungsschritt. Danach startet das Skript die Bildschirm- und RDP-Dienste und prüft ihren Aktivstatus. Eine aktive Unit allein belegt noch keine sichtbare Browseranzeige.

## Bildschirm unter Windows öffnen

Die IPv4-Adresse des **Kiosk-Containers** in dessen Konsole mit `ip -brief -4 address` ermitteln. Unter Windows die Anwendung **Remotedesktopverbindung** öffnen, beispielsweise mit `mstsc`. Als Computer die Kiosk-IP eingeben. Falls Windows nach einem Benutzernamen fragt, `na` verwenden; das Kennwort ist das gerade gewählte Fernanzeige-Passwort. Bei einer zusätzlichen xrdp-Anmeldemaske die Sitzung **MakerLab Pass Kiosk** wählen und dasselbe Passwort eingeben. Die Anmeldung verbindet mit dem festen lokalen Bildschirm; sie ist keine MakerLab-Pass-Kontoanmeldung.

Die Zertifikatsmeldung mit dem lokal angezeigten Fingerabdruck abgleichen. Nach dem Verbinden soll Chromium die Server-Statusseite im Vollbild zeigen. Auflösung ist die beim Setup gewählte Bildschirmgröße; automatische Anpassung an die Größe des Windows-Fensters ist nicht zugesagt.

## Status und Fehler prüfen

Im Kiosk-Container:

```bash
bash /opt/makerlab-pass-kiosk/statusMakerLabPassKiosk
journalctl -u makerlab-pass-kiosk.service -n 80 --no-pager
journalctl -u xrdp.service -n 80 --no-pager
```

Der Status zeigt die installierte Kioskversion, die konfigurierte Serveradresse, aktive Dienste, die HTTP-Erreichbarkeit und TCP-Listener. Browsermeldungen stehen zusätzlich in den TigerVNC-Logs unter `/var/lib/makerlab-pass-kiosk/.config/tigervnc/`. HTTP 503 ist im Status ein Fehler; im Browser bleibt die erklärende Statusseite sichtbar. Browser-/Sitzungsprobleme können trotz aktiver Unit bestehen und müssen über Anzeige und Logs geprüft werden.

Bei einem Browserende startet der Supervisor Chromium neu. Wenn sich die Server-Erreichbarkeit ändert, startet er den Browser ebenfalls neu: bei Ausfall erscheint dessen Verbindungsfehler, nach Rückkehr wird die Seite erneut geladen. Die Prüfung erfolgt etwa alle fünf Sekunden mit bis zu drei Sekunden Netzwerkzeitlimit; der Neustart wartet zusätzlich zwei Sekunden. Es wird keine Anwesenheit gebucht und kein Erfolg ohne Server bestätigt.

Dateien und Dienste:

| Ort | Inhalt |
|---|---|
| `/opt/makerlab-pass-kiosk` | Sitzung, Browser-Supervisor, Statusskript und installierte Version |
| `/etc/makerlab-pass-kiosk/kiosk.env` | Serveradresse und Bildschirmgröße |
| `/etc/makerlab-pass-kiosk/rdp-*.pem` | Zertifikat und geschützter privater Schlüssel |
| `/var/lib/makerlab-pass-kiosk` | Kioskkonto, Browserprofil und Fernanzeige-Passwortdatei |
| `/etc/xrdp/xrdp.ini` | TLS und genau eine Verbindung zum lokalen Kioskbildschirm |
| `/etc/xrdp/xrdp.ini.before-makerlab` | Ursprüngliche Paketkonfiguration |
| `makerlab-pass-kiosk.service` | Dauerhafter Bildschirm und Browser mit automatischem Wiederanlauf |
| `xrdp.service` | Windows-Fernanzeige; Paketdienst `xrdp-sesman` kann ebenfalls aktiv sein |

Serverupdates verwenden weiterhin das Server-Updateskript. Dieses kopiert keine Kioskdateien auf den anderen Container. Das Kiosk-Erstsetup ist kein Updateskript und wird nicht erneut über eine bestehende Einrichtung ausgeführt. Änderungen an URL oder Bildschirmgröße müssen in Konfiguration beziehungsweise Bildschirm-Unit gezielt vorgenommen, mit der Setup-Vorschau validiert und nach Dienstneustart erneut geprüft werden.

## Prüfplan und tatsächlicher Stand

Lokal sind Shell-Syntax, schreibfreie Vorschau, Bestätigungsabbruch, Zielkonflikte, URL-/Auflösungsprüfung, ein simulierter Installationslauf, erzeugte Konfiguration und Browser-Wiederanlauf mit simulierten Netzwerkzuständen geprüft. Linux-Konten, Dateibesitz/-rechte, Debian-Paketinstallation, Chromium-Sandbox, systemd und xrdp wurden dabei auf dem Windows-Entwicklungsrechner simuliert. Eine reale LXC-Installation oder sichtbare RDP-Abnahme wurde nicht durchgeführt.

| Prüfung im separaten Kiosk-LXC | Erwartung | Stand |
|---|---|---|
| Installation und Passwortabfrage | Erfolg ohne Änderung am Server-LXC; keine Passwörter im Repository | Offen |
| Fernanzeige | Richtiger TLS-Fingerabdruck, falsches Passwort verweigert, richtiges Passwort zeigt Chromium | Offen |
| Netzwerkports | RDP erreichbar; VNC 5901 ausschließlich auf Loopback | Offen |
| Vollbild | Nur Chromium sichtbar, Statusseite und Version lesbar | Offen |
| Container neu starten | Bildschirm und Browser starten ohne vorherige RDP-Anmeldung; anschließend per RDP sichtbar | Offen |
| RDP schließen und erneut verbinden | Dieselbe laufende Anzeige bleibt erhalten | Offen |
| Browser beenden | Chromium öffnet die konfigurierte Seite automatisch wieder | Offen |
| Serververbindung unterbrechen und wiederherstellen | Verbindungsfehler und anschließende erneute Seitenanzeige; keine erfundene Buchung | Offen |
| Browser/Unit/Logs | Sandbox aktiv; keine dauerhaft wiederholten Startfehler | Offen |
| Spätere Terminalanbindung | mTLS einschließlich Zertifikatssperre, simulierte UIDs und reale Hardware separat abnehmen | Noch nicht implementiert |

Das erfolgreiche Server-Erstsetup in Version 0.1.0 hat der Nutzer am 2. Dezember 2026 bestätigt. Ein tatsächlich neuer Serverstand mit Datenerhalt und Neustart sowie die vertiefte Wiederherstellung bleiben gesondert offen.

Technische Grundlagen: [Debian: tigervncserver](https://manpages.debian.org/trixie/tigervnc-standalone-server/tigervncserver.1.en.html), [Debian: xrdp-Konfiguration](https://manpages.debian.org/trixie/xrdp/xrdp.ini.5.en.html), [Debian: Chromium](https://manpages.debian.org/trixie/chromium/chromium.1.en.html). Fester VNC-Zielport und `libvnc.so` verbinden xrdp mit dem beim Boot gestarteten Bildschirm; eine erst bei RDP-Anmeldung erzeugte Sitzung würde den gewünschten Browserstart beim Containerboot nicht erfüllen.
