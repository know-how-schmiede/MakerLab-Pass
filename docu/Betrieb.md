# Installation und Betrieb

[README](../README.md) · [Projekt](MakerLab-Pass_Projektdokumentation.md) · [Datenbank](Datenbank.md) · [Design-Guide](Design-Guide.md) · [Roadmap](Roadmap.md) · [Timeline](Timeline.md)

**Version:** 0.0.0 · **Stand:** 1. Dezember 2026

## Zielsystem und aktueller Stand

Der Server läuft in einem **Debian-13-LXC-Container unter Proxmox**. Die Skripte werden im Container ausgeführt. Proxmox, Netzwerk und der vorgeschaltete HTTPS-Reverse-Proxy werden separat administriert. Ein unprivilegierter LXC ohne Docker, Nesting oder privilegierte Gerätefreigaben genügt für den Webserver; der NFC-Leser bleibt lokal am Türterminal.

Die Betriebswerkzeuge sind vorbereitet, das Fach-Backend ist noch nicht implementiert. Deshalb zeigt `setupMakerLabPass --plan` bereits die Vorschläge an; `--apply` bricht bei fehlendem Backend vor Installationsänderungen ab. Es wird kein funktionsfähiges Teilnehmerportal vorgetäuscht. Eine vollständige Installation, Migration und Wiederherstellung muss später in einem Debian-13-Testcontainer abgenommen werden.

Als lokale Ablaufreferenzen wurden die Skripte `setupNeoFab`, `setupNeoFabService`, `upDateNeoFabService` und `common.sh` aus dem vorhandenen NeoFab2-Checkout gelesen. Übernommen werden getrennte Schritte, ein eigener Dienstbenutzer, persistente Daten außerhalb des Codes und eine abschließende Konsolenübersicht. Für MakerLab Pass kommen nichtinteraktive Updates und getrennte Releases hinzu. Rechnerpfade oder Zugangsdaten von NeoFab werden nicht übernommen.

## Türterminal und Arbeitsplatz-Zugang

Die geplante Aufteilung besteht aus dem zentralen Server unter Proxmox, einem Türterminal mit NFC-Reader und Bildschirm sowie normalen Arbeitsplatz-PCs für die vollständige rollenabhängige Verwaltung. Der Reader ist lokal am Terminal angeschlossen. Raspberry Pi und USB-Reader sind bisherige Vorschläge; das konkrete Terminalgerät ist noch nicht festgelegt.

Das Terminal zeigt im Ruhezustand ausschließlich das MakerLab-Pass-Logo. Ein Teilnehmer-Scan zeigt den Zertifikatsstatus. Ein Mitarbeiter-Scan bietet optional eine Anmeldung an; anschließend sind ausschließlich Benutzersuche, Zertifikatsansicht und Zertifikatsbestätigung verfügbar. Alle anderen Funktionen werden über einen zweiten Admin-Link am Arbeitsplatz-PC bedient. Die detaillierten Rechte und offenen Anmeldeentscheidungen stehen in der [Projektdokumentation](MakerLab-Pass_Projektdokumentation.md).

Für die Umsetzung sind eine serverseitig eingeschränkte, stationsgebundene Mitarbeitersitzung und eine wirksame Trennung vom vollständigen Verwaltungszugang erforderlich. Stationszugangsdaten allein erlauben keine Verwaltungsaktion. Auch eine Anmeldung mit Admin-Rechten darf die Terminalbeschränkung nicht erweitern. Eine versteckte Navigation oder ein abweichender URL-Pfad genügt nicht; direkte Verwaltungsaufrufe und die Übernahme einer Arbeitsplatz-Sitzung sind in der Terminalumgebung ebenfalls zu unterbinden. Wie Anwendungsprüfung, Terminalkonfiguration und gegebenenfalls Netz-/Proxyregeln dafür zusammenspielen, ist noch zu entwerfen. Die vorhandenen Installationsskripte setzen diese Trennung noch nicht um.

Abmeldung und Inaktivitätsablauf führen zur reinen Logoanzeige zurück und beenden die Sitzung serverseitig. Anzeigedauer und Terminal-Inaktivitätslimit sind noch offen; der allgemeine Portalvorschlag von 30 Minuten ist dafür keine Festlegung. Bei Verbindungsverlust darf das Terminal keine alten Scan-Ergebnisse als aktuelle Freigabe anzeigen und keine Bestätigungen ausführen. Vor dem Pilot sind Neustart in die Logoanzeige, Reader-Anbindung, optionale Mitarbeiteranmeldung, Sitzungstrennung und Verweigerung sämtlicher anderer Funktionen praktisch zu prüfen.

### Festgelegte Geräteerkennung: Client-Zertifikat mit mTLS

Der Nutzer hat ein eigenes Client-Zertifikat je Station mit gegenseitiger TLS-Authentifizierung (mTLS) als verbindliche Geräteerkennung festgelegt. Eine feste IP beziehungsweise DHCP-Reservierung bleibt eine optionale Ergänzung für Netzregeln und ersetzt den Zertifikatsnachweis nicht.

| Bestandteil | Festlegung |
|---|---|
| Feste IP | Optional für Netzregeln anhand der serverseitig ermittelten Quelladresse. Sie ist kein kryptografischer Gerätenachweis; gemeinsame NAT-/Proxy-Adressen können mehrere Geräte zusammenfassen. IPv4, IPv6 und vorgeschaltete Proxies müssen bei solchen Regeln berücksichtigt werden. |
| Client-Zertifikat | Browser und lokaler NFC-Lesedienst weisen sich gegenüber dem Terminal-Endpunkt mit einem der Station zugeordneten Zertifikat und dem zugehörigen privaten Schlüssel aus. Eine gültige Zertifikatskette allein genügt nicht: Das Zertifikat muss zusätzlich als aktiv für diese Station registriert sein. |

Bei mTLS erfolgt die kryptografische Geräteprüfung im TLS-Verbindungsaufbau am HTTPS-Reverse-Proxy, nicht durch das erneute Herunterladen einer Zertifikatsdatei je Web-Sitzung. Bei jeder neuen Anwendungssitzung und jedem geschützten Terminalaufruf prüft die Anwendung die vertrauenswürdig übermittelte Geräteidentität, aktuelle Stations-/Zertifikatsfreigabe und Ablaufzeit sowie die Bindung der Sitzung an diese Station. Ein vorhandenes Sitzungs-Cookie genügt ohne den passenden Gerätenachweis nicht. Zertifikatsablauf oder Stationssperre müssen auch bei bestehenden Verbindungen und Sitzungen weitere geschützte Aufrufe verhindern. Das Verhalten wiederaufgenommener TLS-Verbindungen gehört zur Abnahme.

Der Proxy entfernt vom Client gesetzte Identitätsheader und setzt sie ausschließlich nach erfolgreicher Prüfung selbst. Das Backend darf diese Angaben nur vom festgelegten Proxy annehmen und nicht direkt vom Terminal erreichbar sein. Private Schlüssel bleiben geschützt auf dem Terminal und werden weder in Git noch in der Anwendungsdatenbank gespeichert. Ausgabe, Erneuerung, Sperre und Austausch von Zertifikaten sowie die automatische Auswahl im Kioskbrowser und die Anbindung des Lesedienstes sind noch zu entwerfen. Das Gerätezertifikat ersetzt die persönliche Mitarbeiteranmeldung nicht.

Ein fehlendes oder ungültiges Zertifikat darf das Terminal nicht zum normalen Arbeitsplatz hochstufen. Der vollständige Admin-Zugang muss aus der Terminalumgebung auch ohne mitgesendetes Zertifikat gesperrt bleiben, etwa über Netz-/Proxyregeln für die feste Terminaladresse oder ein getrenntes Terminalnetz. Ein separater Terminal-Hostname ist hierfür eine mögliche Ergänzung; Hostname und Cookie-Trennung allein reichen nicht. Ein reiner IP-Betriebsmodus oder ein Rückfall auf IP-Freigabe ist nicht vorgesehen.

Vor Freigabe prüfen: registriertes und fremdes Zertifikat, fehlendes/abgelaufenes/gesperrtes Zertifikat, Sperre während einer laufenden Sitzung, manipulierte Proxyheader, Cookie einer anderen Station, IP-Wechsel und gemeinsame NAT-Adresse sowie der Versuch, vom Terminal ohne Zertifikat den Arbeitsplatz-Admin-Zugang aufzurufen. Grundlagen: [NGINX-Client-Zertifikatsprüfung](https://nginx.org/en/docs/http/ngx_http_ssl_module.html#ssl_verify_client), [NGINX-IP-Zugriffsregeln](https://nginx.org/en/docs/http/ngx_http_access_module.html) und [OWASP zur Bindung von Sitzungen an IP-Adressen](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html#binding-the-session-id-to-other-user-properties).

## Vorgeschlagene Maschinenressourcen

Diese Werte sind Planungsannahmen für einen überwiegend lesenden Pilot mit einer kleinen Testgruppe; sie sind keine gemessenen Kapazitätsgrenzen.

| Profil | vCPU | RAM | Datenträger | Prozesse und Datenbank |
|---|---|---|---|---|
| Kleiner Funktionstest | 1 | 2 GB | 16 GB | 1 Web-Worker, 1 zeitweise aktiver Versandprozess, SQLite |
| Empfohlener Pilot | 2 | 4 GB | 32 GB SSD | 2 Web-Worker, 1 Versandprozess, SQLite auf lokalem Datenträger |
| Mehr gleichzeitige Nutzung | 4 | 8 GB | ab 64 GB SSD | zunächst 2–4 Web-Worker; PostgreSQL bei anhaltender Schreibkonkurrenz prüfen |

PDFs, Audit-Ereignisse, Releases und Updatesicherungen vergrößern den Speicherbedarf. Backups zusätzlich außerhalb des Containers ablegen und Plattenfüllstand überwachen. Die Skripte löschen ältere Releases oder Sicherungen nicht automatisch. Dafür ist vor Produktivbetrieb eine Aufbewahrungsregel einzurichten. Vorgeschlagen sind mindestens die letzten 14 erfolgreichen Updatesicherungen, abhängig vom verfügbaren Speicher und den Vorgaben der Hochschule.

Zwei synchrone Gunicorn-Web-Worker sind ein bewusst kleiner Anfangswert. SMTP-Versand und Ablaufprüfungen laufen außerhalb der Web-Worker. Es wird kein Scheduler beim Start jedes Web-Workers erzeugt. WAL und kurze Transaktionen verbessern bei SQLite das parallele Lesen, lassen aber weiterhin nur einen gleichzeitigen Schreiber zu; zusätzliche Web-Worker ersetzen keine skalierbare Schreibdatenbank. [Gunicorn-Architektur](https://gunicorn.org/design/), [SQLite-WAL](https://www.sqlite.org/wal.html).

## Vorschlagswerte für die Installation

Der Admin kann beim Setup die Werte mit Enter übernehmen oder ändern. Die öffentliche HTTPS-Adresse muss ausdrücklich angegeben werden, da sie für E-Mail-Links erforderlich ist. Es gibt keine geratenen Zugangsdaten und kein Standard-Adminpasswort.

| Einstellung | Vorschlag | Pflege |
|---|---|---|
| GitHub-Repository / Branch | `know-how-schmiede/MakerLab-Pass`, `main` | Installation; Branch kann ein eigens gepflegter stabiler Branch sein |
| Dienstbenutzer | `makerlab-pass` ohne Login-Shell | Installation |
| Interner Web-Port | `8080`, Bindung `0.0.0.0` | Setup; nur aus dem internen Netz/Reverse Proxy erreichbar machen |
| Web-Worker | `2` | Setup; zulässig 1–8, Erhöhung nach Messung |
| HTTPS | vorgeschalteter Reverse Proxy | Externe Konfiguration; öffentliche URL im Setup |
| Datenbank | SQLite, WAL, `busy_timeout` 5 Sekunden, Fremdschlüssel aktiv | Backendimplementierung |
| Oberfläche / Zeitzone | Englisch / `Europe/Berlin` | Backend |
| Inaktivitätslimit | 30 Minuten | Backend |
| Vorwarnfrist | 30 Kalendertage | Backend; 1–365 Tage, modulbezogene Abweichung möglich |
| Weitere Erinnerungen | zunächst keine | Backend; optional z. B. 7 und 1 Tag vor Ablauf |
| Ablaufprüfung | stündlich, überfällige Prüfung nach Start nachholen | systemd-Timer |
| Versand | alle 30 Sekunden nach Ende des letzten Laufs, höchstens 20 Nachrichten je Lauf | systemd-Timer / Runtime |
| Chat-Infomails | separate Backend-Aktivierung; Versand nur mit aktiviertem SMTP | Backend |
| Ungelesen-Frist für Chat-Nachrichten | 60 Minuten | Backend; 1–10080 Minuten, gilt für Teilnehmende und Ansprechpersonen |
| Bündelung von Chat-Infomails | ein Hinweis je Gespräch, Empfänger und ungelesener Phase | Backend; neue Phase erst nach vollständigem Lesen |
| Wiederholungen bei Versandfehlern | 5 Versuche, Wartezeiten 1 / 5 / 30 / 120 Minuten | Backend |
| SMTP | zunächst deaktiviert, keine vorbelegten Zugangsdaten | Backend; Aktivierung nach erfolgreicher Testmail |
| SMTP-TLS | STARTTLS / Port 587 als Vorschlag; alternativ TLS / 465 | Backend; Zertifikatsprüfung immer aktiv |
| Automatisches GitHub-Update | `yes`, täglich ab 03:30 Uhr Berlin plus bis zu 15 Minuten Streuung | Setup; mit `no` abwählbar |
| PDF-Uploadlimit | 10 MiB je Datei | Backend und Reverse Proxy aufeinander abstimmen |

Vorwarnfrist und Wiederholungsfristen einer Einweisung sind unabhängig. Eine Erinnerungsmail verlängert keinen Nachweis. Die Hochschul-Mailservervorgaben bestimmen tatsächlichen SMTP-Host, Port, Authentifizierung und Absender.

Chat-Infomails nutzen denselben SMTP-Zugang und dieselbe Outbox. Der kurze Versandlauf plant zunächst fällige Chat-Hinweise und versendet sie nach erneuter Lesestatus-/Berechtigungsprüfung. Damit gilt für Chat-Hinweise die eingestellte Wartezeit auch außerhalb des morgendlichen Versandfensters für Zertifikatsvorwarnungen. Ein Web-Worker startet keinen eigenen Chat-Timer. Chat-Anzeige und Ungelesen-Zähler bleiben auch bei deaktiviertem SMTP nutzbar. Vorgeschlagene 60 Minuten sind ein Ausgangswert, den der Admin im Backend ändern kann; Queue und SMTP können die tatsächliche Zustellung verzögern.

## Einfache Einstiegsskripte

Die Namen orientieren sich an NeoFab/NeoFab2. Alle Shell-Dateien werden mit LF ausgeliefert und ausdrücklich über `bash` gestartet.

| Skript | Aufgabe |
|---|---|
| [setupMakerLabPass](../script/setupMakerLabPass) | Standardmäßig schreibfreie Vorschau; `--apply` fragt Werte ab und installiert nach Bestätigung |
| [setupMakerLabPassService](../script/setupMakerLabPassService) | Webdienst, Ablaufprüfung, Versand und Update-Timer konfigurieren und Bereitschaft prüfen |
| [upDateMakerLabPassService](../script/upDateMakerLabPassService) | Nichtinteraktives Update vom konfigurierten GitHub-Branch mit Sicherung und Migration |
| [statusMakerLabPass](../script/statusMakerLabPass) | Status, Version, Admin-Metadaten und Bereitschaft anzeigen; keine Passwörter ausgeben |
| [common.sh](../script/common.sh) | Gemeinsame Prüfungen, Dienste, Sperre und Abschlussübersicht |

Aktuell ausführbare Vorschau aus dem Checkout:

```bash
bash script/setupMakerLabPass --plan
```

Nach Implementierung des Runtime-Vertrags im Debian-13-Container, als root und aus einem geprüften Checkout:

```bash
bash script/setupMakerLabPass --apply
bash /opt/makerlab-pass/current/script/setupMakerLabPassService
bash /opt/makerlab-pass/current/script/statusMakerLabPass
```

Der erste System-Admin wird interaktiv angelegt. Danach werden SMTP und Erinnerungseinstellungen im Backend gepflegt und mit einer ausdrücklich ausgelösten Testmail geprüft. Der Installer versendet selbst keine E-Mail.

## Dateiaufbau und Dienste

| Ort | Inhalt / Eigentümer |
|---|---|
| `/opt/makerlab-pass/repository` | Root-verwaltetes Git-Repository als Updatequelle |
| `/opt/makerlab-pass/releases/<commit>` | Eigenes Release mit eigener venv; nach Aufbau root-eigen und für den Webdienst schreibgeschützt |
| `/opt/makerlab-pass/current` | Symlink auf das aktive Release |
| `/etc/makerlab-pass/deployment.env` | Root-eigene Installationswerte, Modus 0600; vom Update weiterverwendet |
| `/etc/makerlab-pass/config.toml` | Laufzeitkonfiguration, Modus 0640, root / Gruppe `makerlab-pass` |
| `/var/lib/makerlab-pass` | Datenbank, private PDFs und Anwendungsdaten; für das Dienstkonto schreibbar |
| `/var/backups/makerlab-pass/<zeit>-<kennung>` | Root-private Updatesicherung, Modus 0700 |

Systemd verwaltet `makerlab-pass.service`, `makerlab-pass-reminders.service/.timer`, `makerlab-pass-mail.service/.timer` und `makerlab-pass-update.service/.timer`. Der Erinnerungsprozess erzeugt fällige Nachrichten; der Versandprozess verarbeitet die Warteschlange. Beide sind kurzlebige Einzelprozesse. Ein systemd-Timer startet denselben bereits aktiven Dienst nicht erneut. [systemd-Timerverhalten](https://www.freedesktop.org/software/systemd/man/latest/systemd.timer.html).

Die erzeugten Units sind skriptverwaltet. Lokale Ergänzungen über systemd-Drop-ins pflegen; Port und Worker in der root-eigenen Installationskonfiguration ändern und anschließend das Service-Skript ausführen. Diensteinstellungen werden dabei neu erzeugt. Ein erforderliches SMTP-Geheimnis wird verschlüsselt in Backend-Einstellungen gespeichert; der dazugehörige Schlüssel liegt in der root-verwalteten Laufzeitkonfiguration außerhalb des Git-Repositories. Die konkrete Verschlüsselung ist noch zu implementieren.

## Nichtinteraktiver Updateablauf

```bash
bash /opt/makerlab-pass/current/script/upDateMakerLabPassService
```

Der tägliche Timer führt genau diesen Befehl aus, ohne Rückfrage und ohne Passwortdialog. Git-Zugriffe dürfen keine interaktive Authentifizierung verlangen. Für das öffentliche Projekt wird HTTPS ohne eingebettete Zugangsdaten verwendet.

1. Debian/LXC, lokale Konfiguration, laufende Wartungssperre, Repository und Git-Ursprung prüfen. Branch abrufen und ausschließlich einen Nachfolger des installierten Commits akzeptieren.
2. Wenn der Commit unverändert ist, ohne Dienstunterbrechung abschließen. Sonst ein separates Release bauen und Abhängigkeiten aus einer vollständigen Hash-Lockdatei installieren. Bei einem Fehler läuft der alte Dienst weiter.
3. Erinnerungs- und Versandtimer sowie alle Anwendungsprozesse anhalten. Datenverzeichnis, Konfiguration, Units und bisherige Release-Referenz sichern. Der automatische Update-Timer wird nicht als Teil der Anwendung gestoppt; seine Wartungssperre verhindert parallele Läufe.
4. Migration und fachliche Prüfungen mit dem neuen Release ausführen. `current` umschalten, Units aktualisieren und Webdienst starten.
5. Lokale Bereitschaft einschließlich des erwarteten Git-Commits prüfen; erst danach Erinnerungs- und Versandtimer aktivieren.
6. Ergebnis, Version, Commit über den Statusendpunkt, URL, Workerzahl, Dienststatus, Timer, Pfade, Sicherung und Diagnosebefehle in der Konsole beziehungsweise im Journal anzeigen. Secrets werden ausgelassen.

Nach einem Fehler ab dem Anhalten bleiben Web- und Hintergrundprozesse gestoppt. Das Skript meldet einen Fehler und den Sicherungspfad. Es gibt keinen unbeaufsichtigten Datenbank-Downgrade. Netzwerk- oder Buildfehler vor dem Stopp verändern die laufende Anwendung nicht. Das Update ist im Erfolgsfall vollständig unbeaufsichtigt; ein Fehler benötigt eine gezielte Diagnose. Release-Prüfungen im GitHub-Branch sind vor Aktivierung im Produktivbetrieb erforderlich. Betriebssystemupdates sind ein eigener administrativer Vorgang.

## Wiederherstellung nach fehlgeschlagenem Update

Eine vollständige Sicherung enthält `state.tar.gz`, `units/`, `revision.txt` und `release.txt`. Das alte Release und seine venv bleiben am ursprünglichen Pfad erhalten. Nach Auswahl einer vollständigen Sicherung müssen Anwendung und Hintergrunddienste gestoppt bleiben. Archivinhalt prüfen, den fehlgeschlagenen Datenstand zur Diagnose separat sichern und dann **Daten, Konfiguration und Units gemeinsam** aus derselben Sicherung wiederherstellen. Neue Dateien aus dem fehlgeschlagenen Datenverzeichnis dürfen dabei nicht unbemerkt übrig bleiben; das alte Verzeichnis vor der Wiederherstellung kontrolliert beiseitelegen. Anschließend den `current`-Symlink auf das in `release.txt` genannte alte Release setzen, systemd neu laden und mit dessen Runtime `check` sowie die Bereitschaft prüfen. Erst danach Webdienst und zuvor aktivierte Timer freigeben.

Keine bloße Git-Rücksetzung gegen eine bereits migrierte Datenbank durchführen. Die detaillierte Wiederherstellungsabnahme mit realem Schema steht noch aus. Sicherungen können Profile, PDFs und SMTP-Schlüssel enthalten und bleiben ausschließlich für berechtigte Administratoren zugänglich.

## Verbindlicher Runtime-Vertrag für die spätere Implementierung

Die Skripte verlangen `requirements.lock` (vollständig aufgelöst, Versionspins und Hashes), `wsgi.py` mit `app`, `version.py` und `tools/runtime.py`. Diese Backend-Dateien sind in 0.0.0 bewusst noch nicht als funktionslose Attrappen angelegt. Fehlende Dateien verhindern eine Installation.

`tools/runtime.py` muss mit dem Python-Interpreter des Releases folgende Befehle bereitstellen und bei Fehlern einen Exit-Code ungleich null liefern:

| Befehl | Erwartung |
|---|---|
| `init-config --output … --data-dir … --public-url …` | Sichere Konfiguration mit neuen Secrets und den vorgeschlagenen Werten erzeugen; SMTP deaktiviert; keine Geheimnisse ausgeben |
| `migrate` | Datenbankmigrationen genau einmal je Schemaänderung anwenden |
| `check` | Konfiguration, Datenbankstand, referenzierte Dateipfade und fachliche Konsistenz prüfen |
| `create-admin` | Ersten System-Admin mit verdeckter Passworteingabe anlegen; Eingabe aus TTY lesen, da `runuser` verwendet wird |
| `maintenance-info` | Projektversion, Migrationsstand und Admin-Kontokennungen ohne Passwörter oder SMTP-Geheimnisse anzeigen |
| `prepare-reminders` | Fällige Nachrichten unter Beachtung des Backend-Zeitfensters idempotent erzeugen und veraltete Nachrichten verwerfen |
| `send-mail --limit 20` | Fällige Chat-Infomails idempotent einplanen; anschließend höchstens 20 fällige Nachrichten mit atomarer Reservierung, erneuter Lesestatus-/Berechtigungsprüfung und begrenzten Wiederholungen verarbeiten |

`GET /health/ready` muss nur bei erreichbarer Datenbank und passendem Migrationsstand HTTP 200 liefern, dessen Textkörper exakt der Datei `REVISION` des laufenden Releases entspricht, ohne abschließenden Zeilenumbruch. SMTP-Ausfall macht das Portal nicht unbenutzbar, wird aber im Backend als Versandfehler angezeigt. Sitzungen und Warteschlange müssen zwischen Web-Workern geteilt sein. Ausschließlich genau definierte Proxy-Header vertrauenswürdiger Reverse Proxies berücksichtigen.

## Noch offene Betriebsabnahme

Shell-Syntax, schreibfreie Vorschau und ausgewählte Fehlerpfade werden lokal geprüft. Eine vollständige Installation ist erst nach Implementierung des Runtime-Vertrags möglich. In einem Debian-13-LXC sind danach Erstinstallation, zweiter Servicelauf, unverändertes Update, tatsächliches Update, fehlgeschlagene Migration, Wiederherstellung, Timer nach Neustart, SMTP-Ausfall und mehrere parallele Web-Worker zu prüfen. Ressourcenvorschläge anhand gemessener CPU-/RAM-Nutzung, Latenzen, Datenbank-Wartezeiten und Versandrückstand anpassen.

Für Chat-Infomails zusätzlich kurze und lange Ungelesen-Fristen, Versand an Teilnehmende und an Mitarbeitende/Admins, Lesen vor SMTP-Versand, Wiederanlauf nach Ausfall und Bündelung unter mehreren Web-Workern prüfen. Die bestehende Service-Struktur kann dafür weiterverwendet werden; die im Runtime-Vertrag beschriebene Chat-Planung ist noch zu implementieren.

Die Debian-Zielversion wird in der [offiziellen Debian-13-Dokumentation](https://www.debian.org/releases/trixie/) beschrieben. Die Ressourcenwerte und Betriebsaufteilung oben sind projektspezifische Vorschläge.
