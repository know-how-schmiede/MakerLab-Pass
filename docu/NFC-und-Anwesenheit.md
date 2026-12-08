# NFC-Terminal, Stationszugang und Anwesenheit

[README](../README.md) · [Roadmap](Roadmap.md) · [Installation](Installation-und-Updates.md) · [Betrieb](Betrieb.md) · [Kiosk](Kiosk-Testterminal.md) · [E-Mail und Zertifikate](E-Mail-und-Zertifikate.md)

**Version:** 0.5.20 · **Stand:** 8. Dezember 2026

0.5.0 ergänzt NFC-Kartenzuordnung, Stationszertifikate, eine getrennte Terminalanwendung, explizite Anwesenheitsbuchungen und geschützte Besuchsauswertungen. Die folgenden Aufnahmen verwenden ausschließlich synthetische Personen und Testkarten. Die Browser-Testumgebung setzt eine synthetische Geräteidentität; echte mTLS-Handshakes werden separat mit einer lokalen Test-CA geprüft. Eine produktive LXC-/NGINX-/Reader-Abnahme ist damit nicht erfolgt.

## Festgelegter Ablauf

Der Nutzer hat ausdrücklich gewählt:

- Nach dem Kartenscan **Kommen** oder **Gehen** bewusst auswählen; kein automatisches Umschalten.
- Zunächst große Web-Schaltflächen für den LXC-Test, mit Schnittstelle für spätere physische Taster.
- Mitarbeitende melden sich nach Scan ihrer eigenen Karte zusätzlich mit dem vorhandenen Kontopasswort an.
- Berechtigte Mitarbeitende dürfen persönliche Einweisung/Praxis und externe PDF-Zertifikate bestätigen. Die zentrale Rechtematrix bleibt maßgeblich.

Im Testcontainer genügt die Maus über die Fernanzeige. Ein späterer Touchscreen benötigt für die Buchung keine Tastatur. Zwei physische Taster können dieselbe ausdrückliche Auswahl an den lokalen Lesedienst melden, etwa über [GPIO am Raspberry Pi](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html#gpio). Konkretes Terminal, Reader, Anschlusspunkt und Tasterverdrahtung sind noch auszuwählen. Die Passwortanmeldung benötigt eine Tastatur oder eine passende Bildschirmtastatur.

## Station und Client-Zertifikat registrieren

Als System-Admin **Settings → Stations** öffnen. Stationscode und Anzeigenamen festlegen. Vorschläge: 15 Sekunden Anzeige nach Scan, 120 Sekunden Mitarbeiter-Inaktivität und maximal 900 Sekunden Mitarbeitersitzung. Werte sind je Station einstellbar. Der Browser-Poll hält eine Mitarbeitersitzung nicht künstlich aktiv.

![Stationen und zeitliche Grenzen, synthetischer Test](screenshots/nfc-stationen-desktop.png)

![Stationseinstellungen mobil, synthetischer Test](screenshots/nfc-stationen-mobil.png)

Unter **Client certificates** ein öffentliches PEM-Zertifikat mit `clientAuth` registrieren. Die App speichert SHA-256-Fingerabdruck und Gültigkeit; private Schlüssel bleiben lokal auf dem Gerät. CA-Zertifikate und private Schlüssel werden hier abgewiesen. Für Rotation zuerst ein neues Zertifikat registrieren und auf dem Gerät prüfen, danach das alte mit **Revoke certificate** sperren. Mehrere Zertifikate je Station sind möglich.

Ein gültiges TLS-Zertifikat allein reicht nicht: Bei jedem Aufruf müssen Zertifikat, registrierte Station, Gültigkeit und Sperrstatus stimmen. Eine gesperrte Station oder ein widerrufenes Zertifikat sperrt auch bestehende Mitarbeitersitzungen. Der Gerätezugang enthält keine allgemeinen Verwaltungsrechte.

## Karten zuordnen und sperren

Unter **Accounts → Open account → Manage NFC cards** die 4, 7 oder 10 Byte lange UID in Hexadezimalform eingeben und eine verständliche Kartenbezeichnung vergeben. Leerzeichen, Doppelpunkte und Bindestriche sind als Formatierung zulässig. Die UID wird zweckgetrennt per HMAC gespeichert und nach dem Speichern nicht mehr angezeigt. Der lokale Anwendungsschlüssel muss deshalb ebenso wie für die verschlüsselten Mailsettings mitgesichert werden.

![NFC-Kartenzuordnung und Sperre, synthetischer Test](screenshots/nfc-karten-desktop.png)

**Block card** sperrt eine verlorene Karte. **Activate card** ist eine ausdrückliche Reaktivierung. Mehrere Karten pro Person sind möglich. Eine Übertragung auf ein anderes Konto erfordert zunächst eine Sperre am bisherigen Konto und danach die ausdrückliche Transferbestätigung. Leserechte auf beide Konten sind nötig; geschützte System-Admin-Konten bleiben geschützt. Blockieren beziehungsweise Übertragen beendet die alte Nutzbarkeit von Scans und betroffenen Sitzungen. Frühere Besuche behalten ihre ursprüngliche Personenzuordnung.

Die UID identifiziert eine Karte und ist kein persönliches Passwort. Der Kartenlesedienst meldet keine selbst gewählten Kontorechte; diese werden serverseitig geprüft. Zuordnungsrechte stehen als **Assign, block and transfer NFC cards** in der Matrix. Bei bereits gespeicherter Matrix beginnen neue konfigurierbare Rechte ausgeschaltet.

## Kommen und Gehen buchen

Im Ruhezustand zeigt das Terminal ausschließlich das bestehende MakerLab-Pass-Logo. Ein Scan über den authentifizierten Lesedienst öffnet vorübergehend den Kartenstatus, anerkannte Einweisungen und Tätigkeitsfreigaben. Unbekannte oder gesperrte Karten sowie nicht nutzbare Konten zeigen eine gemeinsame Meldung ohne Personendetails.

![Reine Logoanzeige im Ruhezustand, synthetischer Test](screenshots/nfc-ruhezustand-desktop.png)

![Scananzeige mit ausdrücklicher Richtung, synthetischer Test](screenshots/nfc-scan-desktop.png)

![Scananzeige mobil, synthetischer Test](screenshots/nfc-scan-mobil.png)

Nach dem Scan:

1. **Kommen / Check in** legt einen offenen Besuch mit Person, Station und serverseitiger Ankunftszeit an.
2. **Gehen / Check out** schließt einen vorhandenen offenen Besuch mit Gehen-Zeit und Ausgangsstation.
3. **Kommen** bei vorhandenem offenen Besuch erzeugt keinen zweiten Besuch. **Gehen** ohne offenen Besuch erzeugt keine erfundene Ankunft; die Anzeige verweist zur Klärung an das Team.

![Erfolgreiche Ankunftsbuchung, synthetischer Test](screenshots/nfc-kommen-desktop.png)

Wiederholte Scans schalten nichts um. Wiederholte Anfragen derselben Scanaktion verändern den Besuch nicht erneut; eine Gegenrichtung benötigt einen neuen frischen Scan. Parallele Prozesse können höchstens einen offenen Besuch je Person erzeugen. Mehrere abgeschlossene Besuche am selben Tag sind zulässig. Ein anderer Stationsausgang kann einen offenen Besuch schließen.

Bei Serverausfall werden Personendaten lokal entfernt und keine Buchungen als bestätigt angezeigt. Der Lesedienst sammelt keine Offline-Buchungen zum späteren Nachtragen. Nach einer unsicheren Antwort erneut scannen und den aktuellen Status lesen. Automatische Wiederholung verwendet ausschließlich dieselbe noch gültige Aktion, nie einen Richtungswechsel.

## Beschränkte Mitarbeiteranmeldung

Eigene Mitarbeiterkarte scannen, **Staff sign-in** öffnen und das vorhandene Kontopasswort eingeben. Die Rolle benötigt **Sign in to the restricted staff terminal** sowie die jeweiligen Lese-/Bestätigungsrechte. Die Anmeldung ist an Station, Client-Zertifikat, Karte und eine eigene serverseitige Terminalsitzung gebunden. Eine Arbeitsplatzsitzung kann diese Anmeldung nicht ersetzen.

![Benutzersuche im beschränkten Mitarbeiterbereich, synthetischer Test](screenshots/nfc-teamsuche-desktop.png)

Die Suche zeigt bis zu 50 erlaubte Treffer. Nach Auswahl sind anerkannte Nachweise, Tätigkeitsstatus und berechtigte Bestätigungen verfügbar. Selbstbestätigungen bleiben ausgeschlossen. Für Praxis gelten dieselben Voraussetzungen wie am Arbeitsplatz: Online-Teil vollständig, gegebenenfalls Quiz bestanden, aktive Freigabe und unveränderte konkrete Inhaltsversion. Eine zusätzlich erforderliche Team-Bestätigung bleibt unabhängig.

![Nachweise und Bestätigungsmöglichkeiten am Terminal, synthetischer Test](screenshots/nfc-team-nachweise-desktop.png)

PDF-Zertifikate erscheinen als seitenweise gerenderte Bilder in der geschützten Terminalansicht; es wird kein Originaldownload angeboten. Während des Renderns bleibt keine SQLite-Schreibsperre offen. Danach werden Station, Sitzung, Matrix und Dateizugriff erneut geprüft. Bei Anerkennung Abschluss-/Ablaufdatum und bewusste Bestätigung angeben; zusätzliche Praxis wird separat bestätigt.

![Geschützte PDF-Vorschau, synthetischer Test](screenshots/nfc-pdf-pruefung-desktop.png)

![Nach Bestätigung der Nachweise, synthetischer Test](screenshots/nfc-team-bestaetigt-desktop.png)

Die Terminalanwendung enthält keine Routen für Benutzeranlage, Profil-/Rollenänderung, Kontofreischaltung, Kartenzuordnung, Modulverwaltung, Auditansicht, Chat oder Settings. Das gilt auch für System-Admins. Diese Aufgaben bleiben am Arbeitsplatz. Bei Abmeldung oder Inaktivität endet die Mitarbeitersitzung und die Anzeige kehrt zum Logo zurück. Ein neuer Kartenscan beendet die bisherige Mitarbeiterinteraktion und zeigt den neuen Scan; es erfolgt kein stiller Wechsel des angemeldeten Mitarbeiters. Besuchszeiten werden durch Abmeldung oder Timeout nicht geschlossen.

## Anwesenheit und Auslastung ansehen

Unter **Attendance** sieht jede aktive Person ihre eigenen Besuche. Mit **View participants** und dem Matrixrecht **View participant attendance and occupancy** erscheint die geschützte Teamübersicht. Zeitraum und Person sind filterbar. Die Übersicht zeigt offene Besuche, Ankünfte, abgeschlossene Stunden und tägliche Spitzenauslastung aus abgeschlossenen Intervallen. Offene Intervalle bleiben separat ungelöst und werden nicht als unbegrenzt laufende Stunden gewertet.

![Geschützte Anwesenheitsübersicht, synthetischer Test](screenshots/nfc-anwesenheit-desktop.png)

![Anwesenheit mobil, synthetischer Test](screenshots/nfc-anwesenheit-mobil.png)

Zeitpunkte werden als UTC-Epochsekunden gespeichert und in `Europe/Berlin` mit Offset angezeigt. Tagesgrenzen und Sommer-/Winterzeit werden bei der Aufteilung berücksichtigt. Die Tabelle zeigt höchstens 500 Besuche; die Tagesübersicht verwendet alle passenden Intervalle. Ein vergessenes Gehen bleibt ausdrücklich offen, bis es geklärt wird.

Mit **Correct attendance with a reason** lassen sich bestehende Zeiten korrigieren oder fehlende Besuche mit Begründung nachtragen. Zeitangaben benötigen eine explizite Zeitzone, beispielsweise `2026-12-04T10:00:00+01:00`. Zukunftszeiten, Ende vor Beginn, überlappende Besuche und veraltete Bearbeitungsstände werden abgewiesen. Ursprüngliche/neue Werte, Akteur, Begründung und Zeitpunkt bleiben im Korrekturverlauf und Audit erhalten. Fachliche Änderung und Audit werden gemeinsam gespeichert.

Es gibt keine öffentliche Personenliste am Kiosk. Zweck, Aufbewahrung, Löschung und Nutzung personenbezogener Besuchsnachweise müssen vor dem Pilot mit echten Personen abgestimmt werden. Die Daten sind keine Zusage über eine Anerkennung durch Versicherer. Dashboard, Monats-Challenge und Anwesenheitslevel sind weiterhin spätere, separat festzulegende Erweiterungen.

## Server und Proxy für den echten Betrieb vorbereiten

Das normale Update führt Migration **0008** aus. Bestehende Konten, Nachweise, Zertifikate und Warteschlangen bleiben erhalten. Ohne Terminalaktivierung in der lokalen Konfiguration bleibt der bisherige Portalbetrieb bestehen. Der echte Mailtest bleibt auf Nutzerwunsch auf später verschoben.

Ein echtes Terminal benötigt zwei getrennte HTTPS-Hostnamen und einen lokal vorgeschalteten, vertrauenswürdigen Reverse-Proxy. Das Portal darf aus dem Terminalnetz auch ohne Client-Zertifikat nicht erreichbar sein. Beide Gunicorn-Backends binden bei aktivierter Terminalkonfiguration nur an Loopback; Firewall-/VLAN-Regeln und die Portal-Proxyregel ergänzen diese Trennung. Alle möglichen IPv4-/IPv6-Quellnetze der Stationen erfassen; bei IP-Änderungen innerhalb dieser Netze bleibt der Arbeitsplatzzugang gesperrt. Die Netzregel ersetzt nicht die mTLS-Geräteprüfung.

In der geschützten lokalen Konfiguration `/etc/makerlab-pass/config.toml` unter bestehenden globalen Einstellungen den Produktionsmodus und die tatsächliche Portal-HTTPS-Adresse verwenden. Beispiel für den zusätzlichen Abschnitt; Hostnamen, Port und Netze ausdrücklich durch die eigenen bestätigten Werte ersetzen:

```toml
[terminal]
enabled = true
public_url = "https://terminal.example.edu"
trusted_proxy_ips = ["127.0.0.1"]
client_networks = ["10.20.0.0/24"]
backend_port = 8081
```

`example.edu` und `10.20.0.0/24` sind nur Beispiele, keine bestätigten LXC-Adressen. Homeoffice-HTTP genügt für den bestehenden Portaltest; die Terminalaktivierung verlangt Produktions-HTTPS. Nicht einfach eine HTTP-Installation ohne passenden Proxy auf diesen Modus umschalten.

Die [NGINX-Vorlage](../deployment/nginx-makerlab-pass.conf.example) setzt `ssl_verify_client on`, entfernt fremde Identitätsheader und übermittelt das verifizierte Client-Zertifikat. Die App berechnet dessen SHA-256-Fingerabdruck selbst; [NGINX](https://nginx.org/en/docs/http/ngx_http_ssl_module.html#embedded_variables) liefert beim eingebauten Fingerprint SHA-1. Die Vorlage ist vor Aktivierung vollständig auf die tatsächlichen Server-/CA-Dateien, Hostnamen, Netze und Ports anzupassen und mit `nginx -t` zu prüfen. CA und Serverzertifikate stammen aus der festzulegenden eigenen Vertrauenskette; die App registriert Client-Zertifikate, betreibt aber keine allgemeine Zertifizierungsstelle.

Nach vollständiger Konfiguration das neue Service-Skript einmal ausführen:

```bash
bash /opt/makerlab-pass/current/script/setupMakerLabPassService
```

Es stoppt die Anwendung, schreibt die Dienste und startet sie mit den neuen Bindeadressen. Dadurch bleibt beim Aktivieren kein zuvor öffentlicher Listener unverändert aktiv. `makerlab-pass-terminal.service` verwendet ausschließlich `wsgi_terminal.py`; der Portalprozess `wsgi.py`. Beim ersten Versionswechsel lädt ein älterer Updater noch seine bisherigen Servicefunktionen; der zusätzliche neue Serviceschritt bleibt deshalb erforderlich. Konfiguration und Dienstwechsel zuerst in der vorgesehenen Testumgebung abnehmen.

## PC/SC-Reader unter Windows und Linux (0.5.20)

Am 8. Dezember 2026 meldet der Nutzer die vorhandenen Reader **CR393** und **CR392AC**. Der CR393 ist am Windows-11-PC angeschlossen. Ohne selbst installierten Spezialtreiber hat der Nutzer mit **NFC Tools** die IDs zweier Tags gelesen. URL-Schreiben scheiterte; Tagtyp und genaue Fehlermeldung sind noch unbekannt. Das belegt keine Treiberursache. Für die bestehende MakerPass-Kartenzuordnung wird ausschließlich die UID gelesen; eine URL oder andere Daten müssen nicht auf die Karte geschrieben werden.

Für die Entwicklung empfiehlt Codex zunächst den bestehenden Windows-Anschluss. Der Nutzer hat den ersten lokalen Test durch Schließen von NFC Tools und Auflegen eines Tags ermöglicht. Der neue Lesedienst hat den Tag erfolgreich mit **7 Byte UID** gelesen, ohne die UID auszugeben oder den Server zu kontaktieren. Die Halteprüfung über drei Sekunden ergab genau einen Scan. Der zweite Tag, der CR392AC und der endgültige Terminalanschluss sind damit noch nicht abgenommen.

Die lokale PC/SC-Auflistung zeigt `Generic Contactless Card Reader 0`, `Generic EMV Smartcard Reader 0` und eine separate YubiKey-Schnittstelle. Für den CR393-Test wurde ausdrücklich die kontaktlose Schnittstelle verwendet; ein generischer Name allein identifiziert das Modell nicht dauerhaft. Beim Wechsel der Hardware die Namen erneut auflisten. Es wird niemals automatisch der erste Reader gewählt.

`tools/nfc_reader.py` ergänzt die direkte PC/SC-Anbindung über [pyscard](https://pyscard.sourceforge.io/user-guide.html). Unterstützte Plattformen der Bibliothek sind Windows, Linux und macOS; praktisch geprüft wurde dieser Projektstand nur unter Windows 11. Die optionale Reader-Abhängigkeit steht getrennt in [tools/requirements-reader.txt](../tools/requirements-reader.txt); der Portalserver benötigt sie nicht. In der vorhandenen lokalen Projektumgebung ist `pyscard==2.3.2` installiert. Keine Treiber oder Windows-Dienste wurden durch Codex verändert.

PowerShell im Projektverzeichnis, mit der bereits vorhandenen Projektumgebung:

```powershell
.\.venv\Scripts\python.exe tools/nfc_reader.py --list-readers
.\.venv\Scripts\python.exe tools/nfc_reader.py --diagnose --reader "Generic Contactless Card Reader 0" --once --timeout 30
```

Auf einem frischen Rechner Python ab 3.11 und eine eigene lokale Umgebung einrichten, beispielsweise `py -3 -m venv .local/reader-venv`, dann `.\.local\reader-venv\Scripts\python.exe -m pip install -r tools/requirements-reader.txt`. Anschließend diesen Interpreter für die Aufrufe verwenden. Unter Linux sind zusätzlich der passende PC/SC-/CCID-Treiber und `pcscd` auf dem Rechner nötig, an dem der Reader tatsächlich angeschlossen ist; USB-Durchreichung in einen LXC bleibt separat einzurichten und zu prüfen.

Andere NFC-Anwendungen vor dem Test schließen. Ohne `--once` läuft die Diagnose bis **Strg+C**. Ein dauerhaft aufgelegter Tag löst nur einen Scan aus; bestätigtes Abheben erlaubt einen neuen Scan. Ein direkt erkannter Tagwechsel wird ebenfalls verarbeitet. Lese-/Readerfehler setzen diese Sperre nicht zurück. Abziehen und Wiederanschließen desselben Readernamens wird im laufenden Dienst erneut versucht, ohne denselben liegen gebliebenen Tag automatisch neu zu senden. Mehrere gleichzeitig aufgelegte Tags sind kein unterstützter Anwendungsfall; einzeln auflegen.

Die Diagnose zeigt standardmäßig nur die UID-Länge. Zur bewussten lokalen Kontozuordnung darf zusätzlich `--show-uid` verwendet werden, ausschließlich zusammen mit `--diagnose`. Diese Ausgabe nicht in Screenshots, Logs oder Git übernehmen. Die UID-Abfrage verwendet nur `FF CA 00 00 00`; Erfolg verlangt Status `9000` und 4, 7 oder 10 Byte UID. Nicht unterstützte Kommandos oder Längen werden abgewiesen. Es gibt keine Schreib- oder Sperrbefehle. Eine UID allein belegt keinen bestimmten Tagchip und ist kein Passwort.

Nach Einrichtung der eigenen Station, HTTPS-/mTLS-Verbindung und Karte dieselbe Anbindung mit der unten beschriebenen lokalen TOML-Konfiguration starten:

```powershell
.\.venv\Scripts\python.exe tools/nfc_reader.py --config .local/reader.toml --reader "Generic Contactless Card Reader 0"
```

`--diagnose` und `--config` schließen einander aus. Die Konfigurationsdatei und privaten Zertifikate gehören in einen lokal geschützten, von Git ausgeschlossenen Ort. Die vorhandene [mTLS-Übermittlung](../tools/terminal_reader.py) wird direkt wiederverwendet; keine lokale HTTP-Brücke oder zusätzliche Freigabe am Portal. Der Windows-PC muss den Terminal-HTTPS-Host erreichen und ein registriertes Stationszertifikat besitzen; RDP überträgt den USB-Reader nicht automatisch an den Kiosk-LXC.

Der Lesedienst übermittelt ausschließlich Scans, niemals eine Richtung. **Kommen/Gehen** erfolgt weiterhin bewusst in der Terminaloberfläche; der Browser benötigt dieselbe Stationszuordnung. Eine angenommene Scananfrage ist noch keine Anwesenheitsbuchung. Bei Fehlern gibt es keine Offline-Warteschlange und keine spätere Wiedergabe. Erneut auflegen ist erforderlich; innerhalb einer laufenden Anfrage wiederholt der bestehende Adapter nur dieselbe Request-ID. Die echte Verbindung Windows → Terminal → Buchung ist noch offen. Der Nutzer bestätigt am 8. Dezember ausdrücklich, dass bisher nur die HTTP-Testinstallation läuft. Nächster abhängiger Schritt ist deshalb die getrennte HTTPS-Terminalverbindung mit registriertem Stationszertifikat, vor dem echten Buchungstest; keine mTLS-Umgehung über die HTTP-Testadresse.

## Reader- und Taster-Schnittstelle

`tools/terminal_reader.py` nimmt lokale JSON-Ereignisse über stdin entgegen und verwendet ein eigenes geprüftes HTTPS-/Client-Zertifikat. Beispielereignisse:

```json
{"uid":"01020304"}
{"action":"in"}
{"action":"out"}
```

Ein Scan allein bucht nichts. Die ausdrückliche Tasteraktion verwendet die kurzlebige Scanbindung derselben Station. Eine andere Richtung benötigt nach verarbeiteter Aktion einen neuen Scan. Der Adapter speichert weder UID-Ereignisse noch eine Offline-Warteschlange und gibt keine UIDs oder Passwörter aus. Die PC/SC-Anbindung ist seit 0.5.20 oben beschrieben; physische GPIO-Taster und USB-Durchreichung sind dadurch nicht eingerichtet.

Lokale Readerkonfiguration, außerhalb von Git:

```toml
terminal_url = "https://terminal.example.edu"
ca_bundle = "/eigener/pfad/ca.pem"
client_certificate = "/eigener/pfad/station.pem"
client_key = "/eigener/pfad/station.key"
```

Aufruf: `python3 tools/terminal_reader.py --config /eigener/pfad/reader.toml`. Der Browser benötigt ebenfalls sein Client-Zertifikat und CA-Vertrauen; Import und automatische Zertifikatsauswahl sind für den gewählten Kioskbrowser einzurichten. Das vorhandene Kiosk-Browserskript unterstützt für seinen HTTPS-Erreichbarkeitstest zusätzlich `KIOSK_CLIENT_CERT`, `KIOSK_CLIENT_KEY` und `KIOSK_CA_BUNDLE` in der geschützten Kioskkonfiguration. Diese Variablen importieren kein Zertifikat in Chromium.

## Prüfplan und tatsächlicher Stand

| Prüfung | Lokaler Nachweis | Echter LXC / Hardware |
|---|---|---|
| Direkte PC/SC-Anbindung 0.5.20 | 16 synthetische Prüfungen für APDU/Status/Länge, Freigabe der Verbindung, Readerwahl, CLI, Datenschutz, Scan-Deduplizierung, Fehler und mTLS-Übergabe | CR393 am Windows-11-PC: PC/SC erkannt, aufgelegter Tag mit 7 Byte UID gelesen, über 3 Sekunden genau ein Scan; zweiter Tag, CR392AC, echte Wiederansteck-/Neustarttests und Ende-zu-Ende-Buchung offen |
| Kommen/Gehen, Wiederholung, fehlende Ankunft und parallele Buchung | Automatisiert und im Browser; kein Flipflop und höchstens ein offener Besuch | Nutzerabnahme offen |
| Karten, Sperre, Transfer, fremde Konten und geschützte System-Admins | Serverrechte, HMAC und direkte Aufrufe geprüft | Reader, reale UIDs und organisatorische Kartenausgabe offen |
| mTLS und Registry | Echter TLS-Handshake mit Test-CA; fehlendes Client-Zertifikat abgewiesen, registriertes zugelassen, nach Widerruf abgewiesen | NGINX-Vorlage nicht im echten LXC abgenommen; eigene CA, Hostnamen und Netze fehlen noch |
| Sitzungstrennung und begrenzte Rechte | Arbeitsplatzcookie wirkungslos am Terminal; Verwaltungsrouten fehlen selbst für System-Admin; fremde Proxyheader und Terminalnetzzugriff abgewehrt | Vollständigen Netz-/Proxyaufbau und IPv6-Sperren prüfen |
| Mitarbeiterpasswort, Bestätigungen und PDF-Vorschau | Serverseitig und im Desktop-/Mobilbrowser; zusätzliche Praxis bleibt getrennt | Reale Fachfälle und Eingabehardware offen |
| Inaktivität und Verbindungsfehler | Browser löscht Personendaten bei Offlinezustand und kehrt nach echtem Inaktivitätsablauf zum Logo zurück | Kiosk-/Containerneustart und Browserzertifikatsauswahl offen |
| Besuchszeiten und Korrekturen | Begründung, Revision, Überschneidung, Audit-Rollback sowie Tages-/Sommerzeitberechnung geprüft | Rücksicherung und organisatorische Regeln offen |
| Mailversand | Unverändert separat konfigurierbar | Auf Nutzerwunsch erst später testen |

Der Nutzer hat inzwischen das erfolgreiche Update auf **0.5.0** bestätigt. Genaue Revision und Schemaausgabe wurden nicht neu übermittelt; reale Hardware-/Proxyabnahme bleibt offen. In diesem Arbeitspaket wurden weder echte Stationen registriert noch Container-/Proxykonfigurationen geändert oder E-Mails versendet.
