# Kiosk-Testterminal im separaten LXC

[README](../README.md) · [Betrieb](Betrieb.md) · [Arbeitsanweisung](Arbeitsanweisung-Codex.md) · [Roadmap](Roadmap.md) · [Timeline](Timeline.md)

**Version:** 0.6.16 · **Stand:** 15. Dezember 2026 · **Status:** Kiosk-Setup 0.1.1, RDP-Anzeige und Browser-Wiederanlauf bestätigt; einzelne Nachtests offen

Der Nutzer hat Chromium, Openbox und Windows-Remotedesktop (xrdp) ausgewählt. Der separate Debian-13-LXC bekommt einen virtuellen Bildschirm mit TigerVNC. Ein systemd-Dienst startet Bildschirm, Openbox und Chromium bereits beim Containerstart. xrdp verbindet Windows mit dieser laufenden Sitzung. Das Schließen der Remotedesktop-Verbindung beendet den Browser nicht. Sichtbar startet nur Chromium; ein Desktop-Panel oder Dateimanager wird nicht gestartet.

Version 0.1.1 öffnet die vorhandene Statusseite des separaten MakerLab-Pass-Servers. Das ist die Vorbereitung des Testterminals. Stationsregistrierung, mTLS, NFC, Mitarbeiteranmeldung und die eigentliche Terminaloberfläche folgen später. Es werden noch keine geschützten Terminalfunktionen freigeschaltet. Die ausgewählte RDP-Fernanzeige ersetzt die verbindliche spätere mTLS-Stationsidentität nicht.

## NFC-Anzeige auf dem vorhandenen Terminal ab 0.5.22

Bestätigte Umgebung vom 8. Dezember 2026: Host **proxmox01**, Proxmox **8.4.21** (Kernel **6.8.12-43-pve**), Server-LXC **130 / MakerLab-Pass01**, Terminal-LXC **131 / makerLab-Pass01T**. Bisherige Serveradresse **http://192.168.1.167:8080**, Terminaladresse **192.168.1.199**. USB am Host: **2ce3:9567 Generic EMV Smartcard Reader**, im übermittelten lsusb-Stand **/dev/bus/usb/001/003**. Das Modell des am Proxmox-Host angeschlossenen Readers hat der Nutzer anschließend ausdrücklich als **CR392AC-EU** bestätigt. Die Geräteadresse vor der Einrichtung erneut prüfen; bei Umstecken kann sie wechseln.

Die Erweiterung verwendet den vorhandenen Kiosk mit Chromium, Openbox, TigerVNC und xrdp weiter. Ein zusätzlicher Dienst liest im Terminal-LXC den durchgereichten Reader. Die lokale Browseranzeige unter **http://127.0.0.1:8765** zeigt das vorhandene MakerLab-Pass-Logo, solange keine zugeordnete nutzbare Karte erkannt wird. Bei aufgelegter bekannter Karte zeigt sie den Namen der Person; beim Abheben, unbekannter/gesperrter Karte, Readerfehler oder Verbindungsfehler wieder das Logo. Auch eine liegen bleibende Karte wird regelmäßig neu geprüft. Verspätete Antworten dürfen keinen bereits abgehobenen oder ausgetauschten Tag anzeigen.

![Logo ohne erkannte Karte, lokale synthetische Prüfung](screenshots/terminal-live-idle-desktop.png)

![Benutzeranzeige bei aufgelegter Karte, synthetische Person](screenshots/terminal-live-person-mobil.png)

Die Anzeige ist ein eigener, eng begrenzter **HTTP-Test-Stationszugang**. Sie benötigt keine Portal-Anmeldung auf dem Kiosk und bucht keine Anwesenheit. Der System-Admin erstellt für eine aktive Station einen eigenen 90 Tage gültigen Anzeigeschlüssel. Der Server speichert nur dessen Hash. Station sperren, Schlüssel sperren/ersetzen oder den HTTP-Testmodus ändern beendet seine Nutzbarkeit. Der Schlüssel erlaubt ausschließlich die Namensabfrage für aktuelle UIDs, keine Verwaltung, Mitarbeitersitzung oder Kommen-/Gehen-Buchung. UID und Name werden in dieser Anzeige nicht dauerhaft gespeichert; keine vollständige UID erscheint am Bildschirm oder in URLs/Protokollen. Das vorhandene mTLS-Terminal für spätere geschützte Vorgänge bleibt getrennt.

### 1. Serverstand und Stationsschlüssel vorbereiten

Zuerst den **Server-LXC 130** über den bestehenden Updateweg auf den bereitgestellten Stand **0.5.22 / Schema 0019** bringen. Die Migration ergänzt lediglich die Stations-Anzeigeschlüssel; Konten, Karten und Besuche bleiben erhalten. Bereits bestätigten HTTP-Testbetrieb unter **Einstellungen → Allgemein** eingeschaltet lassen. Unter **Einstellungen → Stationen** eine aktive Station verwenden oder anlegen, beispielsweise Code `terminal-131` und Anzeigename `MakerLab Terminal`. Im Abschnitt **Terminalanzeige im HTTP-Testbetrieb** die Erzeugung bestätigen und **Anzeigeschlüssel erzeugen** wählen. Er wird nur einmal angezeigt; lokal für den späteren Einrichtungsdialog bereithalten. Nicht hier im Chat, in Git oder in Screenshots ablegen.

Diese Anleitung setzt voraus, dass der aktualisierte Projektcheckout mit den neuen Skripten auf Host und Terminal verfügbar ist. Pfade zu einem vorhandenen Checkout vor Ort prüfen; nachfolgende Befehle gelten **im jeweiligen Projektverzeichnis**. Kein bereits installiertes Kiosk-Erstsetup erneut ausführen.

### 2. Bestehenden Terminal-LXC vorbereiten

Auf dem Proxmox-Host in den vorhandenen Terminalcontainer wechseln:

```bash
pct enter 131
```

Im aktualisierten Projektcheckout innerhalb von **131**, zuerst Vorschau und danach bewusste Installation bestätigen:

```bash
bash script/setupMakerLabPassTerminalReader --plan --prepare --server-url http://192.168.1.167:8080
bash script/setupMakerLabPassTerminalReader --apply --prepare --server-url http://192.168.1.167:8080
```

Der schreibende Lauf verlangt **JA**. Er installiert PC/SC, CCID, Python-Smartcard-Anbindung und die Readerdateien samt auf das Kioskkonto begrenzter PC/SC-Polkit-Regel. Vorhandene xrdp-/VNC-Einstellungen bleiben erhalten. Im Vorbereitungsmodus werden noch kein Schlüssel und kein Readername geraten, die Browseradresse bleibt unverändert. Mit `exit` zurück zur Proxmox-Konsole wechseln.

**Echter Teilnachweis vom 8. Dezember 2026:** Nach den nachfolgenden Reparaturen meldet der Nutzer erfolgreiche Paketinstallation und **Vorbereitung abgeschlossen** in CT131. Vorbereitung damit bestätigt. Die Ausgabe `pcscd.service is a disabled or a static unit, not starting it` ist hier kein Fehler: Der Installer aktiviert den Socket `pcscd.socket`, der den Dienst bei Bedarf startet. USB-Freigabe und tatsächliche Readererkennung folgen erst danach.

**Abbruch `answer: unbound variable` nach JA:** Der erste bereitgestellte Stand 0.5.22 hatte eine Namenskollision in `script/common.sh`. Diese ist lokal korrigiert; die beiden gemeldeten Läufe endeten vor der Paketinstallation. Falls der vorhandene Checkout noch betroffen ist, kann genau diese Funktion im Terminal-LXC repariert werden, ohne auf eine Veröffentlichung zu warten:

```bash
cd /root/MakerLab-Pass
sed -i '/^prompt() {$/,/^}$/s/answer/_makerlab_prompt_input/g' script/common.sh
bash -n script/common.sh
bash script/setupMakerLabPassTerminalReader --apply --prepare --server-url http://192.168.1.167:8080
```

Erneut **JA** eingeben. Die Reparatur umgeht keine Bestätigung. Sie ändert nur den internen Variablennamen der Eingabefunktion; `git diff -- script/common.sh` zeigt diese lokale Änderung. Nutzer hat den reparierten Dialog inzwischen bestätigt: Der folgende Lauf erreicht erfolgreich die Paketphase, scheitert dann jedoch am nachfolgend beschriebenen Paketnamen. Erst nach **Vorbereitung abgeschlossen** mit der USB-Freigabe fortfahren.

**Abbruch `Unable to locate package python3-smartcard`:** Der ursprüngliche Installer verwendete einen falschen Paketnamen. In Debian 13/Trixie heißt die Python-PC/SC-Anbindung [python3-pyscard](https://packages.debian.org/trixie/python3-pyscard). Im vorhandenen Checkout von Terminal-LXC 131 gezielt ersetzen und Vorbereitung wiederholen:

```bash
cd /root/MakerLab-Pass
sed -i 's/python3-smartcard/python3-pyscard/g' script/setupMakerLabPassTerminalReader
bash script/setupMakerLabPassTerminalReader --apply --prepare --server-url http://192.168.1.167:8080
```

Mit **JA** bestätigen. Der gemeldete Paketfehler tritt vor dem Kopieren der Readerdateien und vor Änderungen der Kioskadresse auf; die Vorbereitung kann nach der Korrektur wiederholt werden. Nach erfolgreichem Abschluss lässt sich der Import ohne Karte prüfen: `python3 -c "import smartcard; print('PC/SC-Python OK')"`. Ein erfolgreicher Import bestätigt noch keine USB-Freigabe oder Hardwareerkennung. Die gezielten Reparaturen sind lokale Änderungen im Container-Checkout und mit `git diff` sichtbar.

### 3. Genau den Reader am Proxmox-Host freigeben

Auf **proxmox01**, im aktualisierten Checkout:

```bash
lsusb
python3 tools/proxmox_nfc.py --ctid 131 --device /dev/bus/usb/001/003 --usb-id 2ce3:9567
```

Die Vorschau prüft den realen USB-Zeichengeräteknoten, Vendor/Product, den belegten Proxmox-Geräteslot und die PC/SC-Gruppen-ID im laufenden Container. Falls sich Bus/Device geändert hat, den aktuellen Knoten aus lsusb verwenden. Sie schreibt nichts. Den gedruckten Gruppenwert notieren; **nicht** ungeprüft einen Wert aus einem anderen Rechner verwenden. Ist `dev0` belegt, einen freien Slot ausdrücklich mit `--slot N` auswählen. Vorhandene manuelle breite USB-Freigaben werden zur Klärung abgewiesen.

**Echte Vorschau vom 8. Dezember 2026 bestätigt:** Helper unter `/root/makerlab-pass-0.5.22/proxmox_nfc.py`, aktueller USB-Knoten `/dev/bus/usb/001/003`, Port `1-1`, Slot `dev0`, Gruppen-ID **0**, Modus **0660**. Die 0 ist der Helper-Fallback, wenn keine eigene pcscd-Gruppe vorhanden ist; kein zusätzlicher Gruppenbeitritt für makerlab-kiosk nötig. Für genau diese bestätigte Umgebung `GID_AUS_VORSCHAU` unten durch **0** ersetzen. Nicht auf andere Installationen übertragen. Die schreibende Anwendung ist noch nicht bestätigt.

Die Freigabe erfordert einen gestoppten Zielcontainer; das trennt auch eine bestehende RDP-Anzeige. Anschließend den tatsächlich von der Vorschau gemeldeten Gruppenwert für `GID_AUS_VORSCHAU` einsetzen:

```bash
pct shutdown 131 --timeout 60
python3 tools/proxmox_nfc.py --ctid 131 --device /dev/bus/usb/001/003 --usb-id 2ce3:9567 --device-gid GID_AUS_VORSCHAU --apply
pct start 131
```

Der konkrete schreibende Lauf fragt **JA** und sichert die bisherige Containerkonfiguration. Er legt eine gezielte udev-Zuordnung für Vendor/Product und physischen USB-Port an, zusätzlich Seriennummer, sofern verwendbar. Der Name `/dev/makerlab-nfc-131` dient nur zum Wiederfinden des Hostgeräts. Proxmox erhält den **echten aktuellen USB-Pfad**, beispielsweise **devN: path=/dev/bus/usb/001/003,uid=0,gid=…,mode=0660**, damit libusb/PCSC den Standardpfad im Container öffnen kann. Ein bloßer Alias im Container reicht dafür nicht. Die zuletzt verwaltete Zuordnung wird lokal unter `/etc/makerlab-pass-nfc/131.json` festgehalten; fremde Geräteslots bleiben geschützt.

Keine Freigabe von `/dev/bus/usb` insgesamt, keine `189:*`-Freigabe, keine Privilegien-/AppArmor-/Chromium-Sandbox-Abschaltung. Reader am selben physischen USB-Port lassen. Nach Abziehen/Wiederanschließen oder Hostneustart kann sich die USB-Gerätenummer ändern: Terminal stoppen, `readlink -f /dev/makerlab-nfc-131` und lsusb prüfen, den Helper mit dem aktuellen echten Knoten zunächst als Vorschau und dann mit --apply/JA erneut ausführen, anschließend Container starten. Eine bereits gespeicherte Zuordnung erlaubt nur die Aktualisierung desselben verwalteten Geräteslots und passenden Vendor/Product/Port. Eine Live-Hotplug- oder automatische Hostboot-Reparatur wird nicht zugesagt. Diese Wiederanlauffälle sind an der echten Hardware separat zu prüfen. Grundlage: [Proxmox-Geräteoptionen](https://github.com/proxmox/pve-docs/blob/master/generated/pct.conf.5-opts.adoc), [Proxmox-Passthrough-Pfad im Container](https://github.com/proxmox/pve-container/blob/master/src/PVE/LXC.pm) und [PC/SC-Zugriff über Polkit](https://github.com/LudovicRousseau/PCSC/blob/master/doc/README.polkit).

### 4. Kontaktlose Schnittstelle auswählen und Anzeige starten

Wieder innerhalb von **131**:

```bash
pct enter 131
runuser -u makerlab-kiosk -- python3 /opt/makerlab-pass-kiosk/reader/tools/nfc_reader.py --list-readers
```

Den **vollständigen kontaktlosen PC/SC-Namen aus dieser Ausgabe** verwenden. Der Windows-Name ist kein bestätigter Linux-Name. Ein Kombireader kann Kontakt- und Kontaktlos-Schnittstelle anbieten; der erste Eintrag wird nicht automatisch gewählt. Wird keine Schnittstelle angezeigt, noch nicht konfigurieren: USB-Freigabe, Gerätetreiber und `pcscd` prüfen. Bei Konkurrenz durch einen PC/SC-Dienst auf dem Host dessen Nutzung für dieses Gerät gezielt klären, keine anderen Hostdienste pauschal abschalten.

**Access denied beim PC/SC-Kontext (0x8010006A):** Am 8. Dezember 2026 vom Nutzer für makerlab-kiosk gemeldet und anschließend behoben bestätigt. Regel war 0640 root:root und für polkitd nicht lesbar; nach chmod 0644 und Dienstneustarts lädt Polkit vier statt drei Regeln und das Kioskkonto kann beide Reader auflisten. Die Regel ist auf genau dieses Konto und die beiden PC/SC-Aktionen begrenzt; [PC/SC dokumentiert diese Freigaben](https://raw.githubusercontent.com/LudovicRousseau/PCSC/2.3.3/doc/README.polkit). Reparaturweg bei demselben Fehler:

```bash
ls -l /etc/polkit-1/rules.d/49-makerlab-reader.rules
cat /etc/polkit-1/rules.d/49-makerlab-reader.rules
chmod 0644 /etc/polkit-1/rules.d/49-makerlab-reader.rules
systemctl restart polkit.service
systemctl restart pcscd.service
runuser -u makerlab-kiosk -- python3 /opt/makerlab-pass-kiosk/reader/tools/nfc_reader.py --list-readers
```

Wenn weiterhin abgewiesen, als root dieselbe Readerliste ausführen und Journal prüfen:

```bash
python3 /opt/makerlab-pass-kiosk/reader/tools/nfc_reader.py --list-readers
journalctl -u polkit.service -u pcscd.service -n 60 --no-pager
```

Fehlt die Regel oder passt ihr Inhalt nicht zum Installer, diesen Befund auswerten, bevor die Freigabe erweitert wird. Lokaler Installer setzt die Regel inzwischen explizit auf 0644; Diagnosecode behandelt auch die separate PC/SC-Kontextfehlerklasse ohne Traceback. Der ältere installierte Diagnosecode kann bis zur gezielten Aktualisierung weiter den Traceback zeigen.

**Bestätigter Linux-Readername:** `Alcor Link AK9567 [Contactless Card Reader] 01 00`. Die andere Schnittstelle `Alcor Link AK9567 00 00` nicht für den NFC-Test auswählen. Nächster lokaler Lesetest innerhalb von CT131: Tag auflegen und als makerlab-kiosk genau die kontaktlose Schnittstelle testen:

```bash
runuser -u makerlab-kiosk -- python3 /opt/makerlab-pass-kiosk/reader/tools/nfc_reader.py --diagnose --once --reader 'Alcor Link AK9567 [Contactless Card Reader] 01 00'
```

Erwartet wird `Karte erkannt` mit UID-Länge; ohne --show-uid keine vollständige UID ausgeben. Keine Serververbindung oder Buchung. **Echter Test bestätigt:** Nutzer übermittelt `Karte erkannt (7 Byte UID). Lokal gelesen; keine Buchung.` aus genau diesem einmaligen Lauf als makerlab-kiosk. Damit ist das reale UID-Lesen am CR392AC-EU nachgewiesen. Vorangestellter beendeter Lauf meldet beim pyscard-Destruktor ein fehlendes Attribut hcontext; genauer Auslöser offen, erneuter Einzeltest erfolgreich. Abbruch/Wiederanlauf gesondert nachprüfen, keine ungeprüfte Paket-/System-Python-Änderung vornehmen.

Im bestehenden Checkout des bestätigten Terminalcontainers jetzt ohne --prepare konfigurieren. Anzeigeschlüssel gemäß Schritt 1 bereithalten; für diese Umgebung den bereits bestätigten vollständigen Readernamen verwenden:

```bash
cd /root/MakerLab-Pass
bash script/setupMakerLabPassTerminalReader --plan --server-url http://192.168.1.167:8080 --reader 'Alcor Link AK9567 [Contactless Card Reader] 01 00'
bash script/setupMakerLabPassTerminalReader --apply --server-url http://192.168.1.167:8080 --reader 'Alcor Link AK9567 [Contactless Card Reader] 01 00'
```

Nach **JA** wird der eigene Stationsschlüssel verdeckt eingelesen, ohne ihn in Kommandozeile/Prozessliste auszugeben. Konfiguration unter `/etc/makerlab-pass-kiosk/reader.toml`, nur root und Kioskkonto lesbar. Vorherige Readerkonfiguration und `kiosk.env` werden lokal gesichert. Der Installer startet `makerlab-pass-reader.service` sowie den bestehenden Bildschirm neu und ändert ausschließlich dessen URL auf die lokale Anzeige; Bildschirmgröße und übrige Kioskeinstellungen bleiben erhalten.

**Echte Installation bestätigt:** Nutzer übermittelt erfolgreichen Konfigurationslauf vom 8. Dezember 2026 mit akzeptierter verdeckter Schlüsseleingabe, aktiviertem Readerdienst und Abschlussadresse http://127.0.0.1:8765. Sicherung **/etc/makerlab-pass-kiosk/reader-backup-35sbRtUQ**. Die unsichtbare Schlüsseleingabe ist beabsichtigt; keine Zeichen oder Sternchen erscheinen. Installerabschluss bestätigt noch keine erfolgreiche Namensabfrage oder sichtbare Anzeige. Für die folgenden Prüfungen vorhandene Konfiguration verwenden; nicht erneut installieren oder einen weiteren Schlüssel erzeugen.

### 5. Tatsächlichen Betrieb prüfen

```bash
bash /opt/makerlab-pass-kiosk/statusMakerLabPassKiosk
systemctl status makerlab-pass-reader.service pcscd.socket --no-pager
journalctl -u makerlab-pass-reader.service -n 40 --no-pager
curl --fail http://127.0.0.1:8765/health
```

`reader_ready` meldet die PC/SC-Schnittstelle. `server_ready` wird erst nach einer Kartenauflage geprüft; ein anfängliches false ohne Karte ist kein Nachweis eines Serverfehlers. Im RDP-Bildschirm ohne Karte Logo prüfen, bekannte Karte auflegen (richtiger Name), liegen lassen, abheben (Logo), andere bekannte/gesperrte/unbekannte Karte prüfen. Reader-/Serverausfall muss Namen entfernen. Anzeige hat ein kurzes Drei-Sekunden-Kontrollfenster; Personeninformationen bleiben bei ausbleibender Erneuerung nicht unbegrenzt stehen. Es wird keine Anwesenheit gebucht. Neustart von Container/Host und Abziehen/Wiederanschließen separat prüfen und Ergebnisse dokumentieren.

**Nachweisstand:** lokal synthetische Backend-/Reader-/Installationsprüfungen und Desktop-/Mobilbrowser erfolgreich. Nutzer bestätigt echte Vorbereitung im Terminal-LXC 131, Python-Importtest, nach Regelreparatur Linux-Readererkennung und Kartenlesen mit 7 Byte UID als makerlab-kiosk. Anschließende echte Readerkonfiguration mit Stations-Anzeigeschlüssel und aktiviertem Dienst durch erfolgreichen Installerabschluss bestätigt. USB-Helper-Vorschau liegt vor, separate Host-Apply-Ausgabe/Sicherung nicht übermittelt. Serverbereitschaft read-only mit Revision 4dc1cc6 und zugehöriger Version 0.5.22 bestätigt. Unabhängiger Dienst-/Healthstatus, tatsächliche Namensabfrage, sichtbare Logo-/Namensanzeige und Wiederanlauffälle einschließlich der einmaligen pyscard-hcontext-Meldung beim Beenden bleiben offen. Direkter SSH-Zugang war mangels bereits verifiziertem Hostschlüssel nicht nutzbar; keine echten Host-/Containeränderungen durch Codex. Die bestätigten Installations-/Hardware-Schritte hat der Nutzer über die Konsole ausgeführt.

## Terminalanwendung ab 0.5.0

Der bisher bestätigte Kiosk-Setupstand bleibt 0.1.1. Die neue Terminalanwendung ist lokal vorbereitet und hat keine echte Kioskinstallation geändert. Sie benötigt den getrennten HTTPS-/mTLS-Zugang, ein registriertes Stationszertifikat und Browservertrauen in die gewählte CA. Im Ruhezustand nur Logo; nach Scan ausdrückliche Kommen-/Gehen-Schaltflächen; Mitarbeiterkarte plus Kontopasswort für den begrenzten Bereich. Neue Scans beenden eine vorherige Mitarbeiterinteraktion. Timeout oder Abmeldung schließen keine Besuche.

Das Browserskript kann für seine HTTPS-Erreichbarkeitsprüfung Client-Zertifikat, Schlüssel und CA-Datei über die geschützten Kioskvariablen `KIOSK_CLIENT_CERT`, `KIOSK_CLIENT_KEY` und `KIOSK_CA_BUNDLE` verwenden. Der Browserimport und die automatische Zertifikatsauswahl sind davon getrennt einzurichten. UID-/Tasterereignisse nimmt der vorbereitete mTLS-Readeradapter entgegen; echte PC/SC-/USB-/GPIO-Treiber und Gerätefreigaben folgen nach Hardwareauswahl. Vorbereiten und prüfen gemäß [NFC und Anwesenheit](NFC-und-Anwesenheit.md); keine synthetischen Adressen oder Schlüssel produktiv übernehmen.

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

## Fernanzeige-Passwort vergessen

Im bestehenden Terminal-LXC **131**, als root an der Proxmox-Konsole, das Fernanzeige-Passwort für den festen Kioskbildschirm neu setzen:

```bash
runuser -u makerlab-kiosk -- tigervncpasswd /var/lib/makerlab-pass-kiosk/vnc.passwd
chmod 0600 /var/lib/makerlab-pass-kiosk/vnc.passwd
systemctl restart makerlab-pass-kiosk.service xrdp.service
```

Der erste Befehl fragt das neue Passwort und die Wiederholung verdeckt ab. Ein eigenes Passwort wählen; mindestens sechs Zeichen, nur die ersten acht sind wirksam ([Debian-Handbuch](https://manpages.debian.org/trixie/tigervnc-tools/tigervncpasswd.1.en.html)). Ein zusätzliches View-only-Passwort mit **n** ablehnen. Nach erfolgreicher Passwortänderung die beiden folgenden Befehle ausführen. Der Neustart trennt gegebenenfalls eine vorhandene Fernanzeige und lädt Bildschirm/Browser neu. Kein Kiosk-Erstsetup wiederholen oder den Stations-Anzeigeschlüssel neu erzeugen.

Danach unter Windows `mstsc /v:192.168.1.199` öffnen, bei Bedarf Benutzername **na** und das neu gewählte Fernanzeige-Passwort eingeben. Bei zusätzlicher xrdp-Maske die Sitzung **MakerLab Pass Kiosk** verwenden. Dieses Passwort ist das Fernanzeige-Passwort; Portalzugang und Stationsschlüssel haben andere Aufgaben. Nutzer meldet am 8. Dezember 2026 vergessenes Fernanzeige-Passwort und bestätigt anschließend, dass der Zugang wieder funktioniert. Separate Abnahme der Logo-/Personenanzeige daraus nicht ableiten. Keine Passwörter im Chat oder Repository dokumentieren. Als vereinfachter Testaufbau ist ab 0.6.0 die [Desktop-App für Windows und Linux](Desktop-Terminal.md) umgesetzt; Reader dort direkt am App-Rechner anschließen. Bestehenden LXC nicht ungefragt entfernen oder neu einrichten.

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

Lokal sind Shell-Syntax, schreibfreie Vorschau, Bestätigungsabbruch, Zielkonflikte, URL-/Auflösungsprüfung, ein simulierter Installationslauf, erzeugte Konfiguration und Browser-Wiederanlauf mit simulierten Netzwerkzuständen geprüft. Linux-Konten, Dateibesitz/-rechte, Debian-Paketinstallation, Chromium-Sandbox, systemd und xrdp wurden dabei auf dem Windows-Entwicklungsrechner simuliert.

Am 2. Dezember 2026 hat der Nutzer aus dem Container `makerLab-Pass01T` die Abschlussmeldung „Kiosk eingerichtet; sichtbare Anzeige, Neustart und Wiederanlauf noch im LXC pruefen“ mit Exit-Code 0 und Quellversion 0.1.1 übermittelt. Gemeldet werden Server `http://192.168.1.167:8080`, Bildschirm `1280x800`, RDP TCP 3389 und VNC auf localhost:5901. Die anschließende Vorschau war ebenfalls erfolgreich und meldete keine Zieländerung. Das belegt den erfolgreichen Setupabschluss laut Skript; die genannten Portbindungen sind darin Konfigurationsangaben und noch kein unabhängiger Listenernachweis. Die anschließende Nutzeraufnahme zeigt die RDP-Verbindung zu 192.168.1.199 mit der MakerLab-Pass-Seite ohne Browserleisten. Der Server zeigt weiterhin Version 0.1.0 und „Setup needs attention“. Damit ist die sichtbare Fernanzeige bestätigt; Serverbereitschaft, separate Status-/Listenerprüfung, TLS-/Passwortprüfung, Neustart und Wiederanlauf bleiben offen. Die äußere RDP-Fensterleiste und Scrollbalken sind sichtbar; eine optimale Auflösungsanpassung ist noch nicht abgenommen. Der anschließende Serverbefund bestätigt erfolgreiche Datenbankprüfung und einen aktiven Dienst, aber `640 root:root` für `REVISION`: Das Dienstkonto kann die Revisionskennung nicht lesen. Die [gezielte Serverreparatur](Installation-und-Updates.md#revisionsdatei-ist-für-den-webdienst-nicht-lesbar) ist inzwischen mit Status-Exit-Code 0, Antwortrevision 5a1ee6fb00074d0cd20a07bacfaaa640f5803ad2 und einer Aufnahme mit „Application ready“ bestätigt. Die manuelle Reparatur lässt den Server auf 0.1.0; die lokal vorbereitete Skriptkorrektur ab 0.1.2 und der Versionswechsel sind noch nicht installiert. Das Kiosk-Setup nicht erneut ausführen.

| Prüfung im separaten Kiosk-LXC | Erwartung | Stand |
|---|---|---|
| Installation und Passwortabfrage | Erfolg ohne Änderung am Server-LXC; keine Passwörter im Repository | Setupabschluss mit Exit-Code 0 vom Nutzer übermittelt; Passwortdialog und Serverunverändertheit nicht separat nachgewiesen |
| Fernanzeige | Richtiger TLS-Fingerabdruck, falsches Passwort verweigert, richtiges Passwort zeigt Chromium | Sichtbare Seite über RDP zu 192.168.1.199 durch Nutzeraufnahme belegt; TLS- und Negativtest offen |
| Netzwerkports | RDP erreichbar; VNC 5901 ausschließlich auf Loopback | Nutzerstatus bestätigt RDP auf *:3389 sowie VNC ausschließlich auf 127.0.0.1:5901 und [::1]:5901; Firewallregeln nicht separat geprüft |
| Vollbild | Nur Chromium sichtbar, Statusseite und Version lesbar | Neue RDP-Aufnahme zeigt Seite ohne Browserleisten mit „Application ready“, Serverversion 0.1.0. RDP-Verbindungsleiste sichtbar; keine vollständige Auflösungsabnahme |
| Container neu starten | Bildschirm und Browser starten ohne vorherige RDP-Anmeldung; anschließend per RDP sichtbar | Konsolenanmeldung, RDP-Aufnahme mit „Application ready“, aktive Units, Serververbindung OK und vollständige Browser-Prozesskette belegt. Genauer Startzeitpunkt vor RDP-Anmeldung nicht separat protokolliert |
| RDP schließen und erneut verbinden | Dieselbe laufende Anzeige bleibt erhalten | Offen |
| Browser beenden | Chromium öffnet die konfigurierte Seite automatisch wieder | Erfolgreich: Nutzer beendet Chromium gezielt, nach 15 Sekunden neue PIDs ab 826 statt zuvor 465 und erneut sichtbare Seite über RDP bestätigt |
| Serververbindung unterbrechen und wiederherstellen | Verbindungsfehler und anschließende erneute Seitenanzeige; keine erfundene Buchung | Nutzer meldet im Anschluss an die Testanleitung wieder funktionierende Remote-Anzeige; Stop-/Start- und Statusausgabe sowie genaue Fehleranzeige nicht übermittelt |
| Browser/Unit/Logs | Sandbox aktiv; keine dauerhaft wiederholten Startfehler | Offen |
| Spätere Terminalanbindung | mTLS einschließlich Zertifikatssperre, simulierte UIDs und reale Hardware separat abnehmen | Noch nicht implementiert |

Das erfolgreiche Server-Erstsetup in Version 0.1.0 hat der Nutzer am 2. Dezember 2026 bestätigt. Danach ist auch der echte Serverupdateweg auf 0.1.2 mit Dienstneustart und passender Bereitschaftsrevision nachgewiesen. Der Kiosk bleibt auf Setupversion 0.1.1; die vom Server gelieferte Webanzeige mit Version 0.1.2 und „Application ready“ hat der Nutzer nach dem Neuladen bestätigt. Datenerhalt anhand befüllter Testdatensätze sowie die vertiefte Wiederherstellung bleiben gesondert offen.

Nach der Aufforderung zum Kiosk-Neustart hat der Nutzer die Anmeldung an `makerLab-Pass01T` und eine neue RDP-Aufnahme zu `192.168.1.199` übermittelt. Die Seite zeigt nun auch innerhalb der Fernanzeige „Application ready“. Die zwei angeforderten Status-/Prozessausgaben wurden noch nicht mitgeliefert; der Startzeitpunkt des Browsers vor der RDP-Verbindung ist damit noch nicht separat nachgewiesen. Die Aufnahme wurde im Chat geprüft; keine neue Bilddatei angelegt.

Die anschließend übermittelte Statusausgabe bestätigt Kioskversion 0.1.1, aktive Dienste `makerlab-pass-kiosk.service` und `xrdp.service`, erfolgreiche Verbindung zum Server und die vorgesehenen Listener: VNC nur auf IPv4-/IPv6-Loopback, RDP auf Port 3389. In der Kopie des Aufrufs `pgrep -u makerlab-kiosk -x chromium` sind keine Prozessnummern enthalten. Daraus allein wird kein Browserabsturz abgeleitet: Die exakte Namensprüfung erfasst nur Prozesse mit genau diesem Namen; zunächst die vollständige Prozessliste des Kioskkontos prüfen.

Die nachgereichte vollständige Ausgabe bestätigt Chromium unter `makerlab-kiosk`: Hauptprozess PID 465 als Kind von `browser.sh` PID 183, gestartet innerhalb der D-Bus-/Openbox-Sitzung unter `tigervncserver` PID 88. Renderer-, GPU- und Hilfsprozesse sind ebenfalls sichtbar. Auch die exakte `pgrep`-Abfrage liefert nun PIDs; der zuvor unvollständige Auszug ist kein offener Browserfehler mehr. Die Prozesskette ist bestätigt, eine zeitliche Gegenüberstellung von Boot und erster RDP-Anmeldung liegt nicht vor.

Für die noch offene Wiederanlaufprüfung im Kiosk-Container ausschließlich die Chromium-Prozesse des Kioskkontos beenden, etwa 15 Sekunden warten und prüfen:

```bash
pkill -TERM -u makerlab-kiosk -x chromium
sleep 15
pgrep -u makerlab-kiosk -x chromium
```

In der RDP-Anzeige soll nach einer kurzen Unterbrechung dieselbe Serverseite wieder erscheinen; neue PIDs belegen den neu gestarteten Browser. Der Nutzer hat die Befehle inzwischen ausgeführt und nach 15 Sekunden neue Chromium-PIDs ab 826 statt zuvor 465 übermittelt. Anschließend bestätigt er, dass die Seite auch über Remote wieder funktioniert. Automatischer Prozessneustart und sichtbare Seitenwiederherstellung sind damit im realen Kiosk-LXC nachgewiesen.

Für die noch offene Serverunterbrechungsprüfung die RDP-Anzeige geöffnet lassen und in der **Server-Konsole** den Webdienst gezielt kurz stoppen und wieder starten. Dieser Test unterbricht die Webseite für etwa 15 Sekunden; es werden keine Daten gelöscht und kein Anwendungsupdate ausgeführt:

```bash
systemctl stop makerlab-pass.service
sleep 15
systemctl start makerlab-pass.service
bash /opt/makerlab-pass/current/script/statusMakerLabPass
```

Während der Unterbrechung soll der Kiosk den Verbindungsfehler zeigen und nach dem Dienststart ohne manuellen Browserstart wieder „Application ready“ anzeigen. Im Anschluss an diese Anleitung meldet der Nutzer, dass es über Remote ebenfalls funktioniert. Dies ist als Rückmeldung zur funktionierenden Anzeige dokumentiert; die Stop-/Start- und abschließende Statusausgabe sowie die konkrete Anzeige während des Ausfalls wurden nicht mitgeliefert. Eine vollständige unabhängige Abnahme dieses Fehlerpfads bleibt damit offen.

Technische Grundlagen: [Debian: tigervncserver](https://manpages.debian.org/trixie/tigervnc-standalone-server/tigervncserver.1.en.html), [Debian: xrdp-Konfiguration](https://manpages.debian.org/trixie/xrdp/xrdp.ini.5.en.html), [Debian: Chromium](https://manpages.debian.org/trixie/chromium/chromium.1.en.html). Fester VNC-Zielport und `libvnc.so` verbinden xrdp mit dem beim Boot gestarteten Bildschirm; eine erst bei RDP-Anmeldung erzeugte Sitzung würde den gewünschten Browserstart beim Containerboot nicht erfüllen.
