# Aktivitätsprotokolle und Fehlersuche

[README](../README.md) · [Betrieb](Betrieb.md) · [Konten](Konten-und-Anmeldung.md) · [Einweisungen](Einweisungen.md) · [Datenbank](Datenbank.md)

**Version:** 0.6.18 · **Stand:** 15. Dezember 2026 · **Status:** lokal implementiert und mit synthetischen Konten geprüft; Serverübernahme offen

## 100 aktuelle Logeinträge ab 0.6.18

Unter **Tägliche Logdateien / Daily logfiles** zeigt die Vorschau jetzt höchstens **100 Einträge** statt 20, neueste zuerst. Auch noch nicht exportierte Ereignisse werden einbezogen und bei unterbrochenem Export nicht doppelt dargestellt. Der vorhandene Scrollbereich und die einzeln aufklappbaren Details bleiben bestehen. Zum Aktualisieren die Seite neu laden. Die separate Downloadliste zeigt weiterhin bis zu 30 Tagesdateien je Seite; die Aufbewahrungsdauer wird separat festgelegt. [Lokaler Prüfstand](Oberflaechenpruefung.md#lokale-prüfung-0618-startseitenlisten-und-100-logeinträge).

## Kompakte Anordnung ab 0.6.9

**Tägliche Logdateien** steht jetzt direkt unter den Einstellungsreiter-Buttons: aktuelle Einträge lesen oder über **Logdateien herunterladen** zur Dateiliste wechseln. Darunter folgen **Aufbewahrung und Aktionen**; alle Aktionsgruppen starten zugeklappt und lassen sich unabhängig öffnen. Der Hinweis **Automatischer Export** mit Exportstatus steht ganz am Ende. Aufbewahrung und Auswahl weiterhin ausdrücklich speichern.

![Aktuelle Reihenfolge der Protokollbereiche, synthetischer Desktoptest 0.6.9](screenshots/ui-cleanup-protokolle-desktop.png)

[Aktuelle Protokollseite mobil](screenshots/ui-cleanup-protokolle-mobil.png). Ältere Bilder im folgenden Abschnitt dokumentieren die Anordnung von 0.6.7; Auswahl, Dateiaufbewahrung, Export und geschützte Downloads funktionieren unverändert.

## Einstellungen im Adminbereich

Unter **Einstellungen → Protokolle** wählt der System-Admin aus, welche Aktionen künftig in die täglichen Logdateien gelangen. Die Gruppen lassen sich unabhängig aufklappen. Zum Teststart sind alle angebotenen Aktionen und die Aufnahme neuer, noch nicht einzeln aufgeführter Aktionen eingeschaltet. Die Aufbewahrung beträgt zunächst **30 Tage**. Diese Startwerte sind Implementierungsentscheidungen für den gewünschten breiten Testumfang und können sofort geändert werden.

Im Feld **Logdateien löschen, die älter als diese Anzahl an Tagen sind** sind 1 bis 3650 Tage möglich. Beispiel: Bei 7 Tagen bleiben am 12. Dezember die Dateien vom 5. bis 12. Dezember erhalten; der 4. Dezember und frühere Tage werden gelöscht. Maßgeblich sind UTC-Kalendertage. Die Löschung erfolgt beim nächsten automatischen Lauf und lässt sich nicht rückgängig machen. Eine spätere Verlängerung stellt gelöschte Dateien nicht wieder her.

Änderungen an Auswahl und Aufbewahrung ausdrücklich speichern. Ein veraltetes Formular wird mit HTTP 409 abgewiesen; danach neu laden. Die Auswahl gilt bei Entstehung des Ereignisses: bereits vorgemerkte Einträge behalten ihre bisherige Auswahl. Änderungen der Protokolleinstellungen selbst werden immer protokolliert, einschließlich ausgewählter Aktionen und verantwortlichem Konto. Es gibt keine nachträgliche Übernahme historischer Datenbankereignisse.

Die Seite zeigt ausstehende Einträge und den letzten erfolgreichen Export. Unter **Tägliche Logdateien** stehen die **neuesten 100 Einträge**, der neueste zuerst, in einem auf 24 rem begrenzten, per Tastatur fokussierbaren Scrollbereich. Noch nicht exportierte, bereits gespeicherte Ereignisse erscheinen sofort mit **Export ausstehend**. Eintragsdetails lassen sich einzeln aufklappen. Zum Aktualisieren die Seite neu laden. Während des Exports doppelt vorhandene Einträge erscheinen anhand ihrer Export-ID nur einmal; unvollständige letzte Dateizeilen werden übersprungen.

Der Button **Logdateien herunterladen** führt auf eine separate Dateiliste mit **30 Tagesdateien pro Seite** und Vor-/Zurück-Navigation. Der Rücklink führt unmittelbar zur Vorschau. Die lange Dateiliste steht damit nicht mehr auf der Einstellungsseite. Die Vorschau liest begrenzte Dateiende-Ausschnitte und die neuesten vorgemerkten Einträge; der Aufruf verändert keine Logdatei und startet keinen Export.

Die festen Matrixrechte `logs.configure` und `logs.read` schützen Konfiguration beziehungsweise Anzeige/Download für den **System-Admin**. Ganze Tagesdateien enthalten Aktivitäten verschiedener Konten einschließlich geschützter System-Admin-Konten; deshalb erhalten normale Admins, Mitarbeiter und Teilnehmer keinen Zugriff. Die bisher geplante, auf den jeweiligen Verwaltungsumfang beschränkte Auditansicht für normale Admins ist davon getrennt. Dateien liegen außerhalb öffentlich ausgelieferter Verzeichnisse.

Synthetische Laufzeitbilder der neuen Bedienung:

![Protokollauswahl und Aufbewahrungsfrist am Desktop](screenshots/activity-logs-einstellungen-desktop.png)

![Protokollauswahl und Tagesdownload auf einem schmalen Bildschirm](screenshots/activity-logs-einstellungen-mobil.png)

![Gespeicherte reduzierte Auswahl mit sieben Tagen Aufbewahrung](screenshots/activity-logs-gespeichert-desktop.png)

Weitere Prüfbilder: alle Aktionsgruppen geöffnet ([Desktop](screenshots/activity-logs-aktionen-desktop.png), [Mobil](screenshots/activity-logs-aktionen-mobil.png)) und [gespeicherte Auswahl mobil](screenshots/activity-logs-gespeichert-mobil.png).

Separate Downloadseite ([Mobilansicht](screenshots/activity-logs-downloads-mobil.png)):

![Tagesdateien auf der separaten Downloadseite](screenshots/activity-logs-downloads-desktop.png)

## Welche Aktionen bereits erfasst werden

| Bereich | Beispiele für auswählbare Ereignisse |
|---|---|
| Anmeldung und Sicherheit | Erfolgreiche/fehlgeschlagene Anmeldung, Abmeldung, Sitzungsablauf, Rate-Limit, verweigerte Berechtigung und CSRF-Abweisung |
| Benutzerkonten | Selbstregistrierung, administrative Anlage, Freischaltung, Sperren/Entsperren, Löschen, Profil-/Rollen-/Sprachänderung |
| Passwörter und E-Mail | Reset angefordert/abgeschlossen/durch Admin, Passwortwechsel einschließlich Erstwechsel, E-Mail-Bestätigung/-Änderung |
| Online-Einweisung | Zuweisung/Pause, Beginn, gelesene Seite, Lesebestätigung, bestandener/fehlgeschlagener Test und Gesamtabschluss |
| Persönliche Einweisung | Checklisten-Upload, gespeicherter Zwischenstand, Durchführung durch Einweisenden bestätigt, Teilnahme bestätigt, begonnene Korrekturrunde |
| Modulverwaltung | Modul/Version erstellen, bearbeiten, veröffentlichen, archivieren, Modul wieder aktivieren, Dokumente hochladen oder entfernen |
| Externe Nachweise | Upload/Abweisung, Annahme/Ablehnung, Praxisbestätigung, Löschen und Nachweiswiderruf |
| NFC und Stationen | Karte zuordnen/übertragen/sperren/löschen, Aufnahme beginnen/abbrechen, Schlüssel ausstellen/widerrufen, Stationsänderungen |
| Anwesenheit und Terminal | Kommen/Gehen, ergänzte/korrigierte Besuche, Terminal-An-/Abmeldung und abgelaufene Sitzungen |
| E-Mail und Chat | Versand/Versandfehler, Warteschlangen, Testmail, Wiederholung, Chat angelegt, Nachricht gesendet/gelesen, Verlauf gelöscht; ohne Inhalte |
| Verwaltung | Rechte-, Sitzungs-, Organisations-, Mail-, Benachrichtigungs-, Footer- und Protokolleinstellungen |
| Technische Fehler | HTTP-Fehler ab Status 400, Fehlerklasse und bei unbehandelten Pythonfehlern Codepositionen, Endpoint, Methode, Laufzeit und Anfragereferenz |

Vollständiger Aktionskatalog: `ACTION_GROUPS` in [activity_log.py](../makerlab_pass/activity_log.py). Für den späteren kleineren Umfang eignen sich zuerst das Abschalten einzelner gelesener Seiten (`training.page_read`), Chatlesungen (`chat.message_read`), Zwischenstände und erfolgreicher Mailversand. Fehlanmeldungen, Berechtigungsfehler, Passwort-/Rechteänderungen, Einweisungsabschlüsse, Widerrufe und technische Fehler sollten für die Nachvollziehbarkeit ausgewählt bleiben. Auch die automatische Aufnahme neuer Aktionen lässt sich abschalten.

## Logdateien und Fehleranalyse

Persönliche Selbsttests von System-Admins sind innerhalb 0.6.8 ausdrücklich freigegeben. Die vorhandenen Ereignisse für Entwurf, Durchführung, Korrekturrunde und Teilnehmerbestätigung beziehungsweise frühere persönliche Bestätigungen tragen dabei `details.self_instruction_test: true`. Die normale Aktionsauswahl gilt weiterhin. Der Marker steht zusätzlich in der Datenbank-Audithistorie; er ändert weder die Dateiaufbewahrung noch die normalen Abschlussbedingungen. [Bedienung des Selbsttests](Einweisungen.md#eigene-einweisung-als-super-admin-testen).

Pro Tag entsteht `activity-YYYY-MM-DD.jsonl` im Unterordner `activity-logs` des konfigurierten Datenverzeichnisses; bei der Standardinstallation ist das `/var/lib/makerlab-pass/activity-logs`. Datum und Zeit sind UTC, unabhängig von Sommerzeit und Serverzeitzone. Jede UTF-8-Zeile ist ein eigenständiges JSON-Objekt. Auch an Tagen ohne Ereignisse entsteht eine leere Tagesdatei, solange der Timer läuft.

Eine Zeile enthält Projektversion, UTC-Zeit, Aktionscode, Ergebnis, handelnde/betroffene Konto-ID, gegebenenfalls Stations-/Objekt-IDs, Audit-ID und eindeutige Export-ID (`log_id`). Rein technische Anfragefehler werden unmittelbar in die löschbare Dateiwarteschlange aufgenommen, erzeugen keinen dauerhaften Fachaudit und haben daher keine Audit-ID. Portalanfragen und Terminalanfragen tragen eine zufällig serverseitig erzeugte Anfragereferenz (`request_id`); sie steht auch im Antwortheader `X-Request-ID`. Hintergrundereignisse können keine Anfragereferenz besitzen. Die IDs erlauben eine Zuordnung zu Konten im Backend, ohne Namen und Adressen in jede Logzeile zu kopieren.

Ein fehlgeschlagener Vorgang kann über Zeitpunkt, Endpoint, Status, Konto-/Objekt-ID und Anfragereferenz gesucht werden. Unbehandelte Pythonfehler enthalten Fehlerklasse und bis zu zwölf Codepositionen mit Dateiname, Funktion und Zeile. Ausnahmetext, lokale Variablen, Quelltextzeilen, vollständige URLs und Queryparameter werden nicht in die neuen Dateien übernommen. Der Standard-Flask-Ausnahmelog im Journal nennt ebenfalls nur Fehlerklasse und Anfragereferenz, damit etwa ein Resetlink im URL-Pfad nicht im Journal landet. Für tiefere Analyse dienen die Codepositionen zusammen mit der aufgezeichneten Version und der konkreten Fehlerbeschreibung.

Passwörter und Passwort-Hashes, Startpasswörter, Tokens, Cookies, CSRF-/Stationsschlüssel, Karten-UIDs, SMTP-Zugangsdaten, IP-Adressen, Nachrichten-, Checklisten-, Notiz- und sonstige Formularinhalte sind ausgeschlossen. Strukturierte Zusatzdaten folgen einer expliziten Positivliste. HTTP-Fehler mit Status 200, einzelne Hardwarezustände und jede technische Ursache werden dadurch nicht automatisch erkannt.

## Automatik, Installation und Betrieb

Version 0.6.7 benötigt das Backendupdate einschließlich Migration **0024**. Die Migration ergänzt ausschließlich die Exportwarteschlange; vorhandene Konten, Nachweise, Einstellungen und Auditereignisse bleiben erhalten. Die Desktop-App benötigt allein für diese Funktion kein Update.

Der bestehende Installations-/Updateweg richtet `makerlab-pass-logs.service` und `makerlab-pass-logs.timer` ein. Der erste Lauf folgt etwa 15 Sekunden nach Timerstart, weitere Läufe ungefähr jede Minute nach Ende des vorherigen Laufs. Das funktioniert unabhängig von SMTP, Anmeldung oder Portalzugriff. Kein Betriebssystemrecht wird an den Web-Admin delegiert. Der Export arbeitet als vorhandener Dienstbenutzer im vorhandenen Datenverzeichnis. Beim Update wird auch dieser Dienst vor der Sicherung angehalten.

Diagnose im installierten Server, ohne Logzeilen öffentlich bereitzustellen:

```bash
systemctl status makerlab-pass-logs.timer makerlab-pass-logs.service --no-pager
journalctl -u makerlab-pass-logs.service -n 50 --no-pager
```

Bei einer `oneshot`-Service ist `inactive (dead)` nach einem erfolgreichen Lauf normal; Timerstatus und letzter Exit-Code sind entscheidend. Bei dauerhaft wachsender Warteschlange freien Speicher, Timer und Dateirechte prüfen. Ein Lauf exportiert höchstens 1000 Einträge; ein größerer Rückstand wird in Folgeläufen abgearbeitet. Der Dienst meldet Fehler über einen fehlgeschlagenen Lauf; Schreibfehler nach Lockübernahme erscheinen zusätzlich auf der Protokollseite.

Die Erzeugung des Exportauftrags ist Teil derselben Datenbanktransaktion wie die Fachänderung. Ein Rollback, auch im Savepoint, erzeugt keine falsche Erfolgsmeldung in den Dateien. Schreibfehler erhalten ausstehende Einträge für den nächsten Lauf, längstens innerhalb der gewählten Aufbewahrung. Exporter sind durch eine Prozesssperre serialisiert; vollständige Zeilen werden synchronisiert, unvollständige letzte Zeilen beim Wiederanlauf entfernt und schon geschriebene Export-IDs nicht erneut angehängt. Neu angelegte Ordner/Dateien erhalten unter Linux 0700/0600. Fremde Dateien und symbolische Links werden bei der Bereinigung nicht gelöscht.

Die Aufbewahrung betrifft diese Logdateien und veraltete noch ausstehende Exportaufträge. Die bisherige transaktionssichere **Datenbank-Audithistorie bleibt separat bestehen** und wird weder durch die Aktionsauswahl noch die Dateibereinigung gelöscht. Auch vorhandene Sicherungen behalten enthaltene Protokolle; ihre Aufbewahrung ist separat zu regeln. Nach Rücksicherung eines alten Datenstands bereinigt der nächste Lauf überalterte Dateien erneut.

## Erweiterung und noch sinnvolle Ereignisse

Neue Fachfunktionen verwenden weiterhin `audit("bereich.aktion", target=..., changes=...)` innerhalb ihrer Fachtransaktion oder erzeugen im Hintergrund ein `AuditEvent` in ihrer Transaktion. Die Dateiweiterleitung greift zentral, auch bei Mail-/Reminder-Workern und der CLI-Adminanlage. Für eine eigene Checkbox den Code in `ACTION_GROUPS` ergänzen. Unbekannte Codes folgen bis dahin dem expliziten Schalter für neue Aktionen. Neue Zusatzfelder nur nach Prüfung in die Positivliste aufnehmen; keine beliebigen Formular- oder Exception-Daten durchreichen.

Sinnvolle spätere Ergänzungen, die **noch keine vollständige zentrale Protokollierung** haben:

- Anwendungsstart/-stopp und tatsächlich ausgeführte Serverupdates mit Commit und Ergebnis.
- Sicherung, Wiederherstellung und Ergebnis einer Wiederherstellungsprüfung.
- Station länger offline, Reader getrennt/wieder verbunden, Kartenlesefehler, Aufnahmeauftrag technisch fehlgeschlagen oder abgelaufen. Einen Zustandswechsel loggen; keine sekündlichen Polls oder rohen Kartenwerte.
- Schwellen für wenig Speicher, überfällige Worker, dauerhaft volle Warteschlangen und eine Benachrichtigung darüber.
- Fachliche Validierungsfehler, die die Oberfläche mit HTTP 200 beantwortet, sofern sie für konkrete Probleme relevant sind.

Lokale Readerfehler und Betriebssystemereignisse bleiben bis dahin in den jeweiligen lokalen Diagnose-/Journalwegen. Die neue Backendfunktion ersetzt keine Überwachung des ausgefallenen Servers selbst.

## Prüfplan und tatsächlicher Stand

| Prüfung | Lokaler Nachweis | Reale Installation |
|---|---|---|
| Vorbelegter breiter Umfang, einzelne Aktionen, unbekannte Aktionen ein/aus | Automatisiert und im Browser geprüft | Offen |
| Anmeldung/Abmeldung, Kontoanlage, Admin-Reset, beidseitige Einweisung | Echte Routen mit synthetischen Konten geprüft | Offen |
| Rollen, Matrixänderung, direkte URLs, CSRF, falsche Werte, veraltete Revision | Automatisiert geprüft | Offen |
| Tägliche Rotation auch ohne Ereignisse, UTC-Mitternacht, exakte Löschgrenze | Mit festen Zeiten in temporären Ordnern geprüft | Timer im LXC offen |
| Rollback/Savepoint, Ausfall der Exporttabelle, Dateischreibfehler und Wiederanlauf | Automatisiert geprüft; keine falsche Fachänderung/duplizierte Zeile | Echter voller Datenträger nicht provoziert |
| Parallelität, begrenzte Exportmenge, fortlaufende IDs | Automatisiert unter Windows geprüft | Linux-flock/fsync, Dateirechte und Dauerlast offen |
| Geheimnisfreie Nutzdaten, sichere Fehlerreferenz, unkritische Codepositionen | Automatisiert geprüft | Reale Fehlerauswertung offen |
| Befülltes Schema 0023 → 0024, wiederholbare Migration, kein historischer Export | Automatisiert geprüft | Servermigration offen |
| Deutsch, Desktop 1440 px, Mobil 390 px, Labels, Umbruch und Downloads | Isolierter Chrome mit synthetischen Daten geprüft und Bilder gesichtet | Nutzerabnahme offen |
| Kompakte aktuelle Vorschau, vorgemerkte Einträge, Exportüberschneidung, Teilzeilen und HTML als Text | 24 gezielte Protokoll-/Sprachprüfungen einschließlich neuer Vorschau-/Downloadfälle erfolgreich; Browser 1440/390 px geprüft | Nutzerabnahme offen |
| Separate Downloadseite, 30 Dateien je Seite, Rücklink und Zugriffsschutz | Automatisiert und im Browser geprüft | Nutzerabnahme offen |
| Gehärtete Dienstdateien, neuer Timer, Start nach Bereitschaft, Update-Stopp | Isolierte Betriebsskripttests geprüft | Echter systemd-Lauf offen |

Es wurde keine echte Installation verändert und keine Nutzerabnahme für 0.6.7 vorweggenommen.

Gesamtnachweis: 451 Pythonprüfungen im vollständigen Regressionslauf erfolgreich; die abschließenden Präzisierungen zusätzlich in zwölf Protokollprüfungen und einem gezielten Journaltest validiert. 38 Betriebs-/Kiosk-/Readerskripttests, Dokumentationsprüfung und `git diff --check` erfolgreich. Die beim Test absichtlich ausgelösten Audit-/Datenbankfehler erzeugen erwartete Diagnosemeldungen. Alle Testkonten und Dateien sind synthetisch beziehungsweise isoliert.
