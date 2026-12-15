# Installation und Betrieb

[README](../README.md) · [Projekt](MakerLab-Pass_Projektdokumentation.md) · [Datenbank](Datenbank.md) · [Design-Guide](Design-Guide.md) · [Roadmap](Roadmap.md) · [Timeline](Timeline.md)

**Version:** 0.6.17 · **Stand:** 15. Dezember 2026

## SMTP-Betrieb 0.6.15

Das ausdrücklich freigegebene Hochschul-Relay kann mit **plain** ohne Anmeldung verwendet werden. STARTTLS bleibt Standard, TLS-Modi prüfen Zertifikate weiterhin vollständig. Keine automatische Rückfallverbindung auf Plain bei TLS-Fehlern. Zugangsdaten im unverschlüsselten Modus werden bereits bei der Konfiguration und zusätzlich vor Verbindungsaufbau in beiden Mailworkern abgewiesen. SMTP ist unabhängig vom Web-HTTPS-Zertifikat. Änderungen der SMTP-Verbindung verlangen wie bisher einen neuen Test vor Versandaktivierung. [Bedienung und Prüfplan](E-Mail-und-Zertifikate.md#smtp-relay-ohne-verschlüsselung-ab-0615).

Produktionsinstallation 0.6.14 mit lokalem NGINX und Port 8080 ausschließlich an 127.0.0.1 am 15. Dezember 2026 bestätigt. Die lokale systemd-Ergänzung **10-local-backend.conf** überschreibt den gesamten Gunicorn-Startbefehl und bleibt bei Updates erhalten; spätere Änderungen des Startbefehls auch dort nachführen. Automatische GitHub-Updates sind ausgeschaltet. Neues 0.6.15-Backend noch nicht installiert, echte SMTP-Zustellung offen. Schema unverändert 0026.

## Teilnehmergrenze für Termine 0.6.14 und Schema 0026

Reguläres Backendupdate nach vorheriger Sicherung mit Migration **0025 → 0026**. Die neue optionale Spalte max_participants erhält alle bestehenden Termine und Buchungen zunächst ohne Teilnehmergrenze. Neue Termine und Formularbearbeitungen verlangen eine maximale Teilnehmerzahl von 1–9999; ein Absenken unter vorhandene Buchungen ist gesperrt. Freie Plätze und Ausgebucht werden angezeigt; Buchungen werden auch bei gleichzeitigem Zugriff gegen die Grenze geprüft. Eine eigene Stornierung gibt den Platz wieder frei. [Bedienung, Bilder und Prüfplan](Einweisungen.md#maximale-teilnehmerzahl-ab-0614).

Keine neue Bibliothek, Dienstkonfiguration, Matrixfreigabe oder Desktop-App erforderlich. Portable Sicherungen enthalten die Grenze und erfordern wie bisher denselben Schemastand auf Quelle und Ziel. Keine reale Installation verändert; echte Übernahme/Abnahme offen.

## Persönliche Terminübersicht 0.6.13

Reguläres Backendupdate mit neuen Templates und statischen Dateien; Schema bleibt **0025**. Keine neue Migration, Bibliothek, Matrixfreigabe oder Desktop-App erforderlich. Alle aktiven eingerichteten Konten finden **Persönlich → Termine** mit allen Einweisungsterminen als Tabelle, 30 Terminen je Seite, eigener Buchung/Anwesenheit und Detailzugang. Die Hinweiseausblendung erledigter persönlicher Einweisungen und die geschützte Mitarbeiterverwaltung bleiben erhalten. [Bedienung, Bilder und Prüfplan](Einweisungen.md#persönliches-menü-termine-ab-0613). Keine echte Installation verändert; reale Übernahme/Abnahme offen.

## Einweisungstermine 0.6.12 und Schema 0025

Reguläres Backendupdate mit vorheriger Sicherung und Migration **0024 → 0025**. Neue Tabellen instruction_appointments und instruction_bookings speichern versionierte Termine, unveränderliche Checklistenquelle, Buchungen, Anwesenheit und Verweise auf individuelle Protokolle. Bestehende Einweisungen und Nachweise bleiben erhalten. Keine neue Bibliothek, Dienstkonfiguration oder Desktop-App erforderlich. Portable Sicherungen enthalten die neuen Tabellen; für einen Import müssen Quelle und Ziel dasselbe Schema haben. Alte Sicherungen gegebenenfalls zuerst in einer passenden isolierten Version wiederherstellen und regulär migrieren.

**Verwaltung → Einweisungstermine** und der aufklappbare Übersichtsbereich bieten Planung, Buchung und gemeinsame Durchführung mit expliziter Anwesenheitsauswahl. Neue Rechte **appointments.manage** und **appointments.view** in bestehenden Matrizen ausdrücklich erteilen; Durchführung zusätzlich mit dem vorhandenen Praxisrecht und Kontoleserechten. Nicht erschienene Personen erhalten keine Bestätigungsaufgabe. [Bedienung, Bilder und Prüfplan](Einweisungen.md#persönliche-einweisungstermine-ab-0612). Keine echte Installation verändert; reale Übernahme/Abnahme offen.

## Modulzugang 0.6.11

Normales Backendupdate, Schema bleibt **0024**; keine neue Migration, Bibliothek, Dienstkonfiguration oder Desktop-App erforderlich. Unter Modulzugang bietet der Zuweisungsselect nur noch nicht bearbeitete aktive veröffentlichte Module des betrachteten Kontos an. Historie gilt über Versionen/Sprachen, ein Eintrag je Modul, bei fehlenden Treffern ein Hinweis. Vorhandene Zugänge und Präsenznachweisauswahl behalten ihre bisherigen Regeln. [Bedienung, Bilder und Prüfstand](Einweisungen.md#modulzugang-nur-unbearbeitete-module-ab-0611). Keine echte Installation verändert; reale Übernahme/Abnahme offen.

## Datenbanksicherung und Hiwi-Grenze 0.6.10

Reguläres Backendupdate, Schema bleibt **0024**; keine neue Migration, Bibliothek oder Desktop-App erforderlich. **Einstellungen → Datensicherung** bietet ausschließlich System-Admins vollständigen Export und bestätigten Import in eine neue Installation, ohne Logdateien. Vor dem vollständigen Ersatz wird das Ziel gesichert. Nach Import mit Zugangsdaten aus der Sicherung anmelden und SMTP prüfen; alte Sitzungen/Links und wartende Mails werden nicht wieder aktiv. [Schrittweise Umzugsanleitung, Bilder, Proxygrenzen und Rücksicherung](Datensicherung.md).

Der erzeugte Gunicorn-Webdienst erhält für die begrenzten synchronen Sicherungen ein Zeitlimit von **300 Sekunden**. Bei einem Reverse Proxy für den Importpfad die Uploadgrenze auf **513 MiB** einschließlich Formularrahmen und passende Zeitlimits setzen; vorhandene Proxy-/HTTPS-/Zugriffsvorgaben beibehalten. Die Anwendung selbst begrenzt die Sicherungsdatei auf 512 MiB. Während des Imports mit einer kurzen Unterbrechung für andere Schreibzugriffe rechnen; bevorzugt eine neue, noch nicht genutzte Zielinstallation verwenden. Kein selektiver Datenimport in diesem Schritt.

Die ausdrücklich freigegebenen Hiwi-Regeln sind ebenfalls umgesetzt: fremde E-Mail, abgeschlossene Einweisungen und noch persönliche Einweisungsschritte sehen, Chat öffnen; keine weiteren fremden Profildaten. Auch frühere großzügige Matrizen und Direktaufrufe umgehen diese Grenze nicht. [Hiwi-Bedienung und Bilder](Konten-und-Anmeldung.md#hiwi-datenschutz-ab-0610). Lokale Tests von echter Serverübernahme unterscheiden; kein reales Deployment oder Proxyupdate ausgeführt.

## Oberflächenupdate 0.6.9

Normales Backendupdate mit neuen Templates und statischen Dateien. Schema bleibt **0024**; keine neue Migration, Bibliothek, Dienstkonfiguration oder Desktop-App erforderlich. Protokollvorschau, Einstellungsnavigation und vier Verwaltungslisten sind kompakter. Übersicht und Meine Einweisungen starten mit geschlossenen verfügbaren Angeboten; die Übersicht zeigt ungelesene eigene und berechtigte Teamnachrichten. Der Terminhinweis bezeichnet nur eine künftige Funktion, keine bereits verfügbaren Einladungen. [Bedienung, Bilder und Prüfstand](Oberflaechenpruefung.md#lokale-prüfung-069-kompaktere-oberfläche). Nach Übernahme die neuen Ansichten mit den jeweils berechtigten Rollen prüfen. Keine echte Installation verändert; Serverübernahme und Nutzerabnahme offen.

## Persönliche Einweisungsaufgaben 0.6.8

Auf ausdrücklichen Nutzerwunsch innerhalb derselben Version ist der persönliche Selbsttest für System-Admins freigegeben. Das neue feste Matrixrecht training.self_practice_test ist nicht delegierbar; die vorhandene Matrixbehandlung schützt alle System-Admin-Rechte weiterhin fest. Eigene Aufgaben erscheinen mit Kennzeichnung, beide Schritte des Checklistenablaufs bleiben erforderlich. Persönliche Testaktionen enthalten im Audit/ausgewählten Dateilog einen booleschen Selbsttestmarker. Keine Migration und keine neue Dienstkonfiguration. [Bedienung und Grenzen](Einweisungen.md#eigene-einweisung-als-super-admin-testen). Keine reale Installation verändert.

Normales Backendupdate, Schema bleibt 0024. Keine neue Migration, Bibliothek, Dienstkonfiguration oder Desktop-App erforderlich. Bestehende Berechtigungen und Nachweise bleiben erhalten. Die neue Liste unter Verwaltung → Persönliche Einweisungen zeigt auch aktive Zuweisungen ohne Start und noch nicht erledigte Online-Schritte; Kontoanlage allein weist weiterhin keine Module zu. Der Menü-Zähler und die dauerhaft sichtbare Übersichtskarte werden bei jedem Seitenaufbau aus demselben, auf Kontorechte begrenzten Aufgabenstand erzeugt. [Bedienung, Rollenbedingungen und Prüfplan](Einweisungen.md#persönliche-einweisungen-auffinden-ab-068). Lokale Browser-/Fachprüfungen sind erfolgreich, reales Update und Nutzerabnahme offen.

## Aktivitätsprotokolle 0.6.7 und Schema 0024

Backend regulär aktualisieren: neue transaktionsgebundene Exportwarteschlange, `makerlab-pass-logs.service` und unabhängiger `makerlab-pass-logs.timer`. Der Timer wird erst nach geprüfter Webbereitschaft gestartet und vor Updates/Sicherungen gestoppt. Er exportiert minütlich höchstens 1000 Einträge in tägliche UTC-Dateien unter dem konfigurierten Datenverzeichnis (`activity-logs`) und löscht überalterte Tagesdateien auch ohne Portalzugriffe. Neue Ordner/Dateien unter Linux 0700/0600. Keine neue Bibliothek oder Desktop-App erforderlich.

**Einstellungen → Protokolle**: breite Aktionsauswahl und 30 Tage vorbelegt, Aufbewahrung und einzelne Aktionen änderbar, geschützte Tagesdownloads und Exportstatus. Die bisherige Datenbank-Audithistorie sowie bereits angelegte Sicherungen werden nicht durch die Dateiaufbewahrung gelöscht. Vollständige Updatesicherungen enthalten auch die Logdateien; der portable Datenbankexport ab 0.6.10 nimmt keine Logdateien auf. [Bedienung, Fehleranalyse, Grenzen und Prüfplan](Protokollierung.md). Lokale Fach-/Betriebsskripttests unterscheiden vom noch offenen echten systemd- und LXC-Nachweis; kein Deployment ausgeführt.

## Standardport bei neuer HTTP-Testinstallation

Neue `--homeoffice`-Installationen schlagen HTTP-Port 80 vor und sind über `http://CONTAINER-IP` erreichbar. Der Webdienst erhält unter seinem eigenen Dienstkonto nur dafür `CapabilityBoundingSet=CAP_NET_BIND_SERVICE` und `AmbientCapabilities=CAP_NET_BIND_SERVICE`; Hintergrunddienste erhalten diese Fähigkeit nicht. Standardport 80 kann in der Browseradresse entfallen. Explizite Testports und gespeicherte Ports bestehender Installationen bleiben gültig. Produktionszugriff weiterhin über HTTPS/443 am Reverse Proxy mit getrenntem Backendport. [Aktuelle Installationshinweise](Installation-und-Updates.md#neuinstallation-im-http-testbetrieb-standardport-80). Keine reale Installation verändert; neue Portbindung im LXC noch offen.

## Archivierung und Wiederaktivierung 0.6.6, Schema unverändert 0023

Normales Backendupdate ohne neue Bibliothek oder Dienstkonfiguration. Versionsarchivierung und gesamte Modulverwaltung sind getrennt. Bestehende Modulsperren bleiben beim Update erhalten. Die neue Wiederaktivierung erfolgt nur mit vorhandenem Modulverwaltungsrecht, angezeigten Versionsstatus, Grund, Pflichtbestätigung und aktuellem Modul-/Versionsstand. Sie hebt die Modulsperre auf und erhält individuelle Versionsstatus, Nachweise, Widerrufe und Pausen. Beide Modulaktionen erhöhen die bestehende Konfigurationsrevision und werden mit Grund protokolliert. [Bedienung und Wiederherstellung](Einweisungen.md#version-oder-ganzes-modul-archivieren-ab-066). Kein reales Deployment oder automatische Datenkorrektur durchgeführt.

## Persönliche Einweisungen 0.6.5, Schema 0023

Backend regulär aktualisieren; Migration 0023 ergänzt versionierte Markdown-Checklisten und persönliche Protokolle mit Mitarbeiter-/Teilnehmerbestätigung. Keine neue Abhängigkeit oder Dienstkonfiguration. Quellen, Checkpunkte, Anmerkungen und Korrekturrunden werden mit derselben SQLite-Datenbank gesichert. Bestehende veröffentlichte Fassungen/Nachweise behalten ihre Regeln; neue Fassungen und vorhandene Entwürfe mit persönlicher Einweisung benötigen die Checkliste des Modulerstellers. Desktop-Terminal bleibt kompatibel. [Updatehinweise](Installation-und-Updates.md#update-065-persönliche-einweisung-mit-checkliste-schema-0023) und [Bedienung/Prüfplan](Einweisungen.md#persönliche-einweisung-mit-markdown-checkliste-ab-065). Neues Backend und reale fachliche Abnahme noch offen.

## Stationsaufnahme 0.6.4

Backendupdate migriert auf Schema 0021 und entfernt nur alte kurzlebige Readerkopplungen/-vorschauen. Karten und Stationsschlüssel erhalten; Desktop-App 0.6.3 bleibt kompatibel. Alte CLI-Aufnahme --enroll ist entfernt. Diagnose und mTLS-Scanweg bleiben verfügbar. [Neue Stationsübersicht](NFC-und-Anwesenheit.md#erfassungsstationen-statt-readerkopplung-ab-064).

## Ergänzung: bewusste Chatlöschung, Schema 0012

Das Portal bietet bestätigte dauerhafte Verlaufslöschung für beide Seiten. Der aktive Datenbestand verliert Nachrichten, Quittungen, alte Gesprächsaliase/-betreffe und zugehörige Chat-Mailjobs/Outbox atomar. Neue Aufträge für entfernte Verläufe werden nicht geplant; bereits an einen laufenden Transport übergebene allgemeine Hinweis-Mails lassen sich nicht zuverlässig zurückrufen. Zurückkommende Mail-Worker legen entfernte Aufträge nicht neu an. Im Audit bleiben nur Löschmetadaten, keine Gesprächsinhalte.

SQLite-Dateiseiten/WAL, Backups, Wiederherstellungen und Kopien auf Geräten haben eigene Lebenszyklen. Die Portalaktion ist keine physische Bereinigung sämtlicher Speichermedien. Backupfristen, Audit-Aufbewahrung und ein Verfahren festlegen, das gelöschte Chatdaten nach Wiederherstellung älterer Sicherungen erneut entfernt. Diese organisatorischen und betrieblichen Punkte bleiben vor dem Pilotbetrieb offen. Details zu Zugriff, Bestätigung und lokalen Nachweisen in [Chat und Nachrichten](Chat-und-Nachrichten.md).

Für die erste Arbeit mit Linux gibt es eine eigene [Installations- und Update-Anleitung für Einsteiger](Installation-und-Updates.md). Sie erklärt die Konsolenbedienung, die Setup-Rückfragen und die Diagnosebefehle Schritt für Schritt. Dieser Betriebsleitfaden enthält die ergänzenden technischen Hintergründe und den Wiederherstellungsplan.

## Aktueller Betrieb ab 0.5.2

Das Korrekturupdate auf 0.5.2 führt Schema **0010** ein: gemeinsames MakerLab-Postfach mit einem persistenten Verlauf je Nutzer statt persönlicher Einzelkontakte. Alte Einzelgespräche werden unter Erhalt von Nachrichten/Autoren/Lesezeiten zusammengeführt; alte Links bleiben gültig. Die berechtigte Teamseite kann diese Verläufe gemeinsam lesen und beantworten. Chat-Zugriff/Initiierung unter **Settings → Permissions** für gewünschte Rollen und optional Hiwis prüfen. Die bisherige Auswahl unter **Settings → Chat** steuert ausschließlich Mailempfänger.

Die Migration beendet alte ausstehende Chatmails und schaltet Chat-Infomails beim Modellwechsel aus. 60 Minuten Startwert bleiben erhalten. Echte Mailtests bleiben ausdrücklich auf später verschoben; der Chat funktioniert ohne Versand. Keine zusätzlichen LXC-Rechte, Ports oder Dienste nötig; bestehende Timer verwenden. [Chat und Nachrichten](Chat-und-Nachrichten.md) enthält neue Bedienung und zehn synthetische Desktop-/Mobilbilder. Bekannter Nutzerstand bleibt das bestätigte Update auf 0.5.0; 0.5.2 noch real abnehmen. Datenbank und Konfiguration gemeinsam sichern, Aufbewahrung/Löschung vor Pilot klären.

## Aktueller Betrieb ab 0.5.0

Das normale Update führt Migration **0008** aus. Konten, Nachweise, Zertifikate und Mailqueues bleiben erhalten; neue NFC-/Anwesenheitsrechte in gespeicherten Matrizen ausdrücklich erteilen. Der vorhandene HTTP-Portaltest bleibt bei deaktiviertem Terminal unverändert möglich. Der damalige Neuinstallationsstand war 0.3.4; inzwischen ist das Update auf 0.5.0 vom Nutzer bestätigt. Echte Mailtests bleiben verschoben.

Ein aktiviertes echtes Terminal verlangt Produktions-HTTPS, getrennte Hostnamen, einen lokalen vertrauenswürdigen Proxy und ausdrücklich konfigurierte Terminalnetze. Die Anwendung trennt `wsgi.py` und `wsgi_terminal.py`; die Dienste binden dann beide nur an Loopback. `makerlab-pass-terminal.service` nutzt dieselbe Prozesssandbox und Datenbank, aber ausschließlich Terminalrouten und ein eigenes Cookie. `tools/runtime.py terminal-enabled` und `terminal-bind` liefern den Konfigurationsstatus beziehungsweise die sichere lokale Bindeadresse für das Service-Skript.

Das Service-Skript stoppt jetzt den bisherigen Betrieb vor Neuschreiben und Starten der Units. So wird auch eine geänderte Bindeadresse tatsächlich übernommen. Beim ersten Update aus einem älteren Stand einmal das neue `setupMakerLabPassService` verwenden, da der ältere Updater seine bisherigen Servicefunktionen schon geladen hat. Der Terminaldienst wird bei späteren Updates mit angehalten und nur bei aktivierter Konfiguration neu gestartet. Keine zusätzliche Gerätefreiheit im Server-LXC; echter USB-/GPIO-Zugriff betrifft das ausgewählte Readergerät und wird separat eingerichtet.

Vollständige Konfiguration, NGINX-Vorlage, Client-Zertifikatsrotation, Browser-/Readeranbindung und tatsächlicher Prüfplan: [NFC und Anwesenheit](NFC-und-Anwesenheit.md). Die Browserprüfung nutzt einen synthetischen Gatewayadapter; ein separater TLS-Test prüft echte Client-Zertifikate und Sperren. Ein realer NGINX-/LXC-/Reader-Nachweis steht aus. Private Schlüssel und Laufzeitsecret bleiben außerhalb von Git und werden zusammen mit dem Datenbestand gesichert. Eine Änderung des Laufzeitsecrets ohne Datenmigration macht auch bestehende NFC-HMAC-Zuordnungen unbrauchbar.

## Aktueller Betrieb ab 0.4.0

Der Nutzer verschiebt die echten E-Mail-Prüfungen auf einen späteren Zeitpunkt. SMTP und Erinnerungsregeln bis dahin deaktiviert lassen. Beim erstmaligen Update aus einem älteren Stand einmal `bash /opt/makerlab-pass/current/script/setupMakerLabPassService` ausführen: Der alte Updater hat seine bisherigen Servicefunktionen schon vor dem Releasewechsel geladen und kann die Timer noch deaktiviert lassen. Das neu installierte Service-Skript übernimmt die 0.4.0-Units und Timer. Bei frischem 0.4.0-Setup geschieht dies automatisch. Weitere LXC-Voraussetzungen und spätere DNS-/SMTP-Erreichbarkeit stehen unter [LXC-Vorbereitung](E-Mail-und-Zertifikate.md#lxc-vorbereitung-und-verschobener-mailtest).

Der Nutzer bestätigt am 4. Dezember eine erfolgreiche Neuinstallation von **0.3.4** im neuen LXC, ohne genaue Revisionsausgabe. Adminanlage steht jetzt unmittelbar [nach der Installation](Installation-und-Updates.md#nach-der-installation-ersten-admin-einrichten). Der neue Stand 0.4.0 ist lokal vorbereitet; eine Installation dieses Stands wird dadurch nicht behauptet.

Das normale Update installiert zusätzlich `cryptography` aus der Hash-Lockdatei und führt Migration **0007** aus. Diese erhält bestehende Trainingsnachweise und ergänzt Zertifikats-BLOBs, Tätigkeiten, Anforderungen, Mailoutbox und fachliche Erinnerungsplanung. Vollständige Sicherung vor der Migration verwenden; Rücknahme ausschließlich mit passender Konfiguration/Datenbank und vorherigem Release.

Nach Webbereitschaft werden **beide** Timer aktiviert: `makerlab-pass-mail.timer` (nach 15 Sekunden, anschließend 30 Sekunden nach Ende des letzten Laufs) und `makerlab-pass-reminders.timer` (stündlich). Die Prozesse lesen die Backendkonfiguration bei jedem Lauf; deaktivierter Versand bleibt ein erfolgreicher Leerlauf. Testmails dürfen die gespeicherte, noch nicht aktivierte SMTP-Verbindung verwenden. Keine E-Mail wird durch Installation oder Migration automatisch eingeplant. Eine alte lokale Transportkonfiguration bleibt ohne Backendsettings wirksam. Sobald SMTP im Backend gespeichert wurde, entscheidet ausschließlich deren Aktivierung.

`prepare-reminders` plant fällige Erinnerungen. `send-mail --limit 20` bearbeitet pro Lauf höchstens 20 Versuche, verteilt auf Kontomails und allgemeine Outbox. SMTP läuft außerhalb der Datenbanktransaktion. Atomare Reservierungen gelten fünf Minuten; pro automatischem Zyklus höchstens fünf Versuche mit 1, 5, 30 und 120 Minuten Abstand. Ein expliziter Retry startet einen neuen begrenzten Zyklus und prüft fachliche Gültigkeit erneut. Ein Absturz nach SMTP-Annahme kann Doppelzustellung verursachen; feste Message-IDs helfen bei der Zuordnung.

SMTP-Passwörter und Outbox-Nutzdaten werden mit [Fernet](https://cryptography.io/en/latest/fernet/) authentifiziert verschlüsselt. Der Schlüssel wird per zweckgetrennter HMAC-Ableitung aus dem vorhandenen `secret_key` der geschützten Laufzeitkonfiguration gewonnen. Dieser bleibt außerhalb des Repositorys; Verlust oder Austausch ohne Datenmigration macht vorhandene Secrets und Queue-Nutzdaten unlesbar. Konfiguration und Datenbank zusammen sichern und zusammen wiederherstellen. Keine neuen Geheimnisse in systemd-Argumente, Logs oder Git schreiben. STARTTLS/TLS verwenden geprüfte Zertifikate über den [Python-SMTP-Client](https://docs.python.org/3/library/smtplib.html).

Zertifikate bleiben private BLOBs in derselben SQLite-Sicherung. Ein Löschen sperrt den Zugriff und entfernt den aktiven BLOB mit dem Nachweiswiderruf atomar; historische Backups, WAL und freie Seiten sind keine garantierte forensische Vernichtung. Wiederherstellung, Aufbewahrung und sichere Bereinigung organisatorisch festlegen. Proxylimit für die authentifizierte Route `/certificates/upload` wie für Trainings-PDFs auf 20 MiB plus Formularrahmen setzen; übrige Formulare behalten 64 KiB. Der begrenzte PDF-Renderer gibt die SQLite-Schreibsperre frei; anschließend werden Konto, Sitzung und Richtlinie erneut geprüft.

Bedienung, Bilder und konkreter LXC-/SMTP-Prüfplan: [E-Mail und Zertifikate](E-Mail-und-Zertifikate.md). Die nachfolgenden historischen Abschnitte bleiben als Entwicklungshintergrund erhalten; frühere Aussagen über deaktivierte Erinnerungstimer oder noch fehlende SMTP-Backendfunktionen gelten für die dort genannten alten Versionen.

## Persönliche Startseite in 0.3.4

Nach dem normalen Update zeigt das Portal den angemeldeten Namen samt E-Mail und die Trainingsliste unter den drei Kontokacheln. Bei vorhandener Sitzung führt `/` zur persönlichen Übersicht; dort gelten die üblichen Sitzungs-/Kontoprüfungen. Ohne Sitzung bleibt `/` die öffentliche Statusseite. Automatische Readiness verwendet weiterhin `/health/ready`. Keine neue Migration oder Konfiguration; Schema 0006. Die neue Nutzeranzeige und ein vorhandener gültiger Trainingsabschluss sind nach dem Update noch im Nutzerbetrieb zu prüfen.

## Statusanzeige und Footer in 0.3.3

Serverversion 0.3.2/Revision a22c530 ist inzwischen lesend bestätigt; der Nutzer bestätigt den Akkus-Upload und einen Studenten-Leselauf. Die nachfolgende lokale Version 0.3.3 ergänzt OK-Kennzeichen für gültige Einweisungen und die zentrale Versionsnummer im Homepage-Footer. Schema bleibt 0006, ohne neue Migration oder Konfiguration. Nach dem normalen Update Homepage-Footer und einen vorhandenen gültigen Abschluss unter My Training prüfen. Ein abgeschlossener Online-Teil mit noch offener Praxis darf weiterhin kein grünes OK erhalten. Der Footer dient zur sichtbaren Versionskontrolle; die genaue Revision weiterhin über `/health/ready` prüfen.

## Größere PDF-Uploads: Korrektur 0.3.2

Version 0.3.1 kann gültige PDFs bereits im Multipart-Parser mit 413 abweisen. Ursache ist die identische 64-KiB-Größe von Leseblock und Parsergrenze; kleine Grenzreste benötigen zusätzlichen Platz. Das betraf lokal auch die unveränderte 1,6-MB-Akkus-Datei. Der Renderer war nicht die Ursache. Je nach WSGI-/Clientverhalten kann ein früher HTTP-413-Abbruch als Verbindungsreset erscheinen; siehe [Werkzeug zu Requestgrenzen](https://werkzeug.palletsprojects.com/en/stable/request_data/#limiting-request-data).

0.3.2 trennt den 512-KiB-Parserpuffer vom weiterhin geltenden 64-KiB-Gesamtlimit der Textfelder. Datei-/Requestgrenzen bleiben erhalten; höchstens 16 Multipart-Teile. Keine Lockerung von Proxy-/Firewall-/systemd-Schutzregeln nötig. Schema weiterhin 0006. Inzwischen sind Serverstand 0.3.2/Revision a22c530 lesend und der Akkus-Upload vom Nutzer bestätigt. Bei anderen noch betroffenen Installationen den normalen Updateweg verwenden.

## PDF-Einweisungen ab 0.3.1

Migration **0006** ergänzt PDF-Quelle, Seitenzuordnung und Namensbestätigung, ohne bisherige Inhalte/Nachweise umzuschreiben. PDF-Originale und erzeugte Seiten liegen in derselben gesicherten Datenbank. Die neue Hash-Lockabhängigkeit `pypdfium2` enthält den PDF-Renderer; kein manuell eingerichteter Poppler-Dienst wird benötigt. Verfügbare Plattenkapazität und Wiederherstellung mit eigenen PDF-Unterlagen weiterhin praktisch abnehmen.

Nur die geschützte PDF-Importroute akzeptiert bis 20 MiB Datei plus 64 KiB Formularrahmen. Normale Formulare behalten 64 KiB; ältere Anhangsimporte 8 MiB. Bei Reverse-Proxy-Einsatz die PDF-Anfrage entsprechend zulassen. Rendererprozess mit 20 Sekunden Zeitlimit, höchstens 150 Seiten, 4 MiB je PNG, 64 MiB Seiten insgesamt und begrenzten Bildmaßen; auf Linux zusätzlich CPU-/Speichergrenzen. Quelldaten/temporäre Renderdateien bleiben in einem privaten temporären Verzeichnis und werden nach dem Vorgang entfernt. Der Import hält beim Rendern keine SQLite-Schreibsperre und prüft vor der Speicherung Sitzung, Matrixrecht und Entwurfsrevision erneut. Prozess-/Parserfehler führen zu Ablehnung ohne Überschreiben des Entwurfs.

Nach einem späteren Update die [PDF-Bedienung](Einweisungen.md) mit eigenen unverschlüsselten Unterlagen prüfen: Upload/Vorschau, Lesereihenfolge, Name/Haken, optionale Fragen, separat offene persönliche Einweisung und vollständiger Nachweis. Die vorhandenen Matrixrechte genügen; keine neue standardmäßige Rechteausweitung. 93 Pythonprüfungen, 24 Betriebs-/Kiosktests und Browserablauf bei 1440/390 px lokal erfolgreich; Serverupdate/Nutzerabnahme offen.

## Einweisungen ab 0.3.0

Der lokale Stand enthält Modul-/Sprachversionen, private PDF-/Bild-Unterrichtsmaterialien, Selbststart, Lesefortschritt, Quiz und befristete Nachweise mit getrennten Bestätigungen. Migration **0005** ergänzt elf Tabellen; sie verändert vorhandene Konten und gespeicherte Rollenrechte nicht. Upload-Inhalte liegen in der Anwendungsdatenbank und sind damit Teil derselben Sicherung. Bestehende Backup-/Wiederherstellungsverfahren mit befüllten Kursdateien im LXC noch praktisch abnehmen; Datenbankwachstum durch Uploads messen.

Neue Hash-Lockabhängigkeiten sind Pillow 13 und Zeitzonendaten. Der Updateweg installiert wie bisher die gesperrten Abhängigkeiten vor der Migration und Bereitschaftsprüfung. Normale Formulare behalten 64 KiB Requestgrenze; nur die authentifizierte Inhalts-Uploadroute erlaubt bis 8 MiB Datei plus Formularrahmen. Ein vorgeschalteter Proxy muss diese Anfragen ebenfalls zulassen; nicht pauschal sämtliche Anfragerouten unbegrenzt freigeben. Die vorhandene SQLite-/Audit-Transaktion umfasst auch Dateien. Keine PDF-Zertifikatsprüfung, Erinnerungsmails oder Maschinensteuerung enthalten.

Nach einem späteren Update als System-Admin neue Matrixrechte und **Training defaults** prüfen. Neu hinzugekommene Rechte bleiben bei gespeicherter Matrix zunächst aus. Die [Einweisungsanleitung](Einweisungen.md) enthält Bedienung und offene Abnahme. 80 Pythonprüfungen und 24 Betriebs-/Kiosktests sowie kompletter lokaler Browserablauf erfolgreich; Serverupdate, eigene Pilotinhalte und Wiederherstellung weiterhin offen.

## Rechtematrix ab 0.2.4

System-Admins bearbeiten **Settings → Permissions**. Änderungen gelten je Rolle bei der nächsten Anfrage, auch für bestehende Sitzungen. Kontoanlage und Kontofreischaltung sind getrennt; Einweisungsrechte sind bis zum Fachmodul ausdrücklich vorbereitet. Die Matrix liegt in der bestehenden Datenbank unter `system_settings.role_permissions` und wird durch die normale Datenbanksicherung erfasst. Schema bleibt 0004; vorhandene Rollenrechte werden ohne gespeicherte Matrix als Startwerte verwendet. Kritische Systemrechte und Eigenkontozugriff bleiben fest. Nach einem späteren Update Speicherung/Neuladen sowie tatsächliches Erteilen und Entziehen gemäß [Konten-Prüfplan](Konten-und-Anmeldung.md#prüfplan-und-tatsächlicher-stand) abnehmen.

## Zielsystem und aktueller Stand

Der Server läuft in einem **Debian-13-LXC-Container unter Proxmox**. Die Skripte werden im Container ausgeführt. Proxmox, Netzwerk und der vorgeschaltete HTTPS-Reverse-Proxy werden separat administriert. Ein unprivilegierter LXC ohne Docker, Nesting oder privilegierte Gerätefreigaben genügt für den Webserver; der NFC-Leser bleibt lokal am Türterminal.

Version 0.1.0 liefert eine installierbare Flask-Anwendung mit Status-Startseite, SQLAlchemy-Grundmodellen, Alembic-Migration und Runtime-CLI. `setupMakerLabPass --plan` bleibt schreibfrei; `--apply` installiert nach Bestätigung und startet auch den Webdienst. Version 0.2.0 ergänzt Registrierung, Web-Anmeldung, Kontenverwaltung und eine frühe Kontomailqueue. 0.2.1 ergänzt die manuelle Benutzeranlage ohne Mailtransport mit Startpasswort und Erstwechsel; Einrichtung und offene reale Nachweise stehen in [Konten und Anmeldung](Konten-und-Anmeldung.md). Die übrigen Fachmodule fehlen noch. Der Nutzer hat die erfolgreiche Installation im Debian-13-LXC am 2. Dezember 2026 bestätigt und verwendet die Proxmox-Konsole als root. Die bestätigte Rechneradresse und Installationsbestätigung stehen in der ignorierten lokalen Projektkonfiguration `.local/test-environment.json`; sie sind keine allgemeinen Standards. Das echte Update von 0.1.0 auf 0.1.2 ist inzwischen mit Exit-Code 0, passender Revision und aktivem Dienst belegt. Datenerhalt anhand befüllter Testdatensätze und die Wiederherstellung bleiben offen. Version 0.1.1 ergänzt das separate Kiosk-Erstsetup.

Der frühere [Nutzer-Screenshot des LXC-Teststands](Oberflaechenpruefung.md#nutzeraufnahme-aus-dem-homeoffice-lxc) vom 2. Dezember 2026 zeigt die erreichbare Startseite in Version 0.1.0 mit „Setup needs attention“. Danach hat der Nutzer die erfolgreiche Installation bestätigt. Neue Status-/Journal-/Bereitschaftsausgaben wurden nicht vorgelegt; keine konkrete Fehlerursache oder Behebung daraus ableiten. Neustart, Update und Wiederherstellung sind weiterhin gesondert zu prüfen.

### Erste Installation im Homeoffice

In der Proxmox-Konsole des Debian-13-LXC als root ausführen. `CONTAINER-IP` durch die private IPv4-Adresse dieses Containers ersetzen:

```bash
apt-get update
apt-get install -y git ca-certificates
git clone https://github.com/know-how-schmiede/MakerLab-Pass.git /root/MakerLab-Pass
cd /root/MakerLab-Pass
bash script/setupMakerLabPass --plan --homeoffice --public-url http://CONTAINER-IP
bash script/setupMakerLabPass --apply --homeoffice --public-url http://CONTAINER-IP
```

Falls der Checkout bereits besteht, darin zunächst `git status --short` prüfen und einen sauberen Stand mit `git pull --ff-only` aktualisieren; nicht erneut in denselben Ordner klonen. Setup-Checkout und gewählter GitHub-Branch müssen denselben Commit enthalten. Bei den Rückfragen können Branch `main`, HTTP-Port `80`, zwei Worker und automatische Updates `no` mit Enter übernommen werden. Die URL ausdrücklich prüfen und erst dann `JA` eingeben. Leere oder ablehnende Bestätigung führt vor Paket-/Installationsänderungen zum Abbruch. Das Setup aktualisiert Paketlisten und installiert benötigte Pakete; ein vollständiges Betriebssystem-Upgrade ist ein eigener administrativer Vorgang.

Nach Erfolg im Browser am Arbeitsplatz-PC `http://CONTAINER-IP` öffnen. Die Proxmox-Konsole zeigt die Adresse und den Dienststatus, öffnet aber keinen grafischen Browser. Die Startseite zeigt Projektversion und tatsächliche Bereitschaft. Sie bietet noch keine Web-Anmeldung und verarbeitet keine Anwesenheitsbuchungen. Homeoffice-HTTP ist auf private IPv4-Adressen und denselben Port wie der Webdienst; HTTP-Port 80 kann in der Browseradresse entfallen begrenzt; der Produktionsmodus verlangt weiterhin HTTPS am Reverse Proxy. Das separate Kiosk-Erstsetup aus 0.1.1 ist in der [Kiosk-Anleitung](Kiosk-Testterminal.md) beschrieben.

Bei Problemen im Container prüfen:

```bash
bash /opt/makerlab-pass/current/script/statusMakerLabPass
systemctl status makerlab-pass.service --no-pager
journalctl -u makerlab-pass.service -n 80 --no-pager
curl --fail http://127.0.0.1:80/health/ready
```

Liefert die lokale Bereitschaft den installierten Commit, aber der PC erreicht die Seite nicht, Container-IP, Bridge/VLAN und Proxmox-/Container-Firewall für TCP 80 prüfen. In einem fehlgeschlagenen Teillauf die gemeldeten Pfade und das Journal gezielt prüfen; vorhandene Installationsverzeichnisse nicht pauschal löschen. Das Setup überschreibt keine bestehende Installation.

Als lokale Ablaufreferenzen wurden die Skripte `setupNeoFab`, `setupNeoFabService`, `upDateNeoFabService` und `common.sh` aus dem vorhandenen NeoFab2-Checkout gelesen. Übernommen werden getrennte Schritte, ein eigener Dienstbenutzer, persistente Daten außerhalb des Codes und eine abschließende Konsolenübersicht. Für MakerLab Pass kommen nichtinteraktive Updates und getrennte Releases hinzu. Rechnerpfade oder Zugangsdaten von NeoFab werden nicht übernommen.

## Frühe Installation, Updates und Kiosk-Testcontainer

Die [Roadmap](Roadmap.md) sieht die Einrichtung und Betriebssystem-Aktualisierung des Server-LXC bereits zu Beginn vor. Sobald das Projektgerüst und der Runtime-Vertrag vorliegen, werden in 0.1.0 die Anwendung installiert und ein Update zwischen zwei Testständen einschließlich Datenerhalt und Dienstneustart geprüft. Die vollständige Fehler- und Wiederherstellungsabnahme folgt in 0.6.0; sie ersetzt diese frühen Tests nicht. Ohne Backend bleibt die Anwendungsinstallation gesperrt.

Für den Testbetrieb ist in 0.1.1 das Erstsetup `script/setupMakerLabPassKiosk` implementiert. Die bestätigte Auswahl ist Chromium, Openbox und Windows-Remotedesktop (xrdp). Ein dauerhafter TigerVNC-Bildschirm startet per systemd unabhängig von einer RDP-Anmeldung; als sichtbare Anwendung läuft ausschließlich Chromium. Der Browser greift auf den separaten Server-LXC zu, zunächst über die Statusseite und später über die Terminal-URL. Vorschau, Bestätigungsabbruch, Zielschutz, Installationssimulation und Browser-Wiederanlauf sind lokal geprüft. Ressourcenvorschlag und offene reale Nachweise stehen in der [Kiosk-Anleitung mit Prüfplan](Kiosk-Testterminal.md). Die vorgeschlagenen Serverressourcen sind keine bestätigte Dimensionierung des Kiosk-LXC.

Im echten Kiosk-LXC noch zu prüfen sind Browser-Autostart nach Containerneustart, sichtbare Vollbildanzeige, Erreichbarkeit des Servers, Browser-Wiederanlauf, Verbindungsfehler und RDP-Passwort-/TLS-Prüfung. mTLS-Stationsidentität, simulierte NFC-UIDs und reale Hardware folgen nach ihrer Implementierung separat. Die lokale Simulation ersetzt keine LXC- oder Hardwareabnahme. Betriebssystem-Updates beider Container und Anwendungsupdates des Servers werden getrennt dokumentiert. Der Nutzer hat den Setupabschluss im Kiosk-LXC `makerLab-Pass01T` mit Version 0.1.1 und Exit-Code 0 übermittelt. Die nachfolgende Vorschau war ebenfalls erfolgreich. Die Nutzeraufnahme bestätigt inzwischen die sichtbare RDP-Anzeige unter 192.168.1.199. Auf der Server-Startseite sind Version 0.1.0 und „Setup needs attention“ sichtbar; die Serverbereitschaft ist erneut zu prüfen. Separate Status-/Listenerprüfung, TLS-Prüfung und Wiederanlauf stehen noch aus; Codex hat den Container nicht selbst bedient.

### USB NFC Reader am Testterminal

Ab **0.5.22** liegt die konkrete [Anleitung für den vorhandenen Terminal-LXC 131](Kiosk-Testterminal.md#nfc-anzeige-auf-dem-vorhandenen-terminal-ab-0522) vor. Bestätigt sind Proxmox 8.4.21 auf proxmox01, Server-LXC 130, Terminal-LXC 131 und USB-ID 2ce3:9567 (zum Zeitpunkt der Ausgabe Bus 001, Device 003). Gezielte Proxmox-devN-Freigabe mit portgebundenem udev-Namen vorbereiten, Container-PC/SC einrichten und den tatsächlichen kontaktlosen Linux-Namen verwenden. Eigener read-only HTTP-Test-Stationsschlüssel für die Namensanzeige, lokale Browserseite und Readerdienst mit systemd-Wiederanlauf. Personenanzeige nur bei gültiger Kartenpräsenz, sonst Logo. Tatsächliche Installation und Hardwareabnahme offen; kein unbestätigter SSH-Hostschlüssel übernommen.

Version 0.5.21 ergänzt einen getrennten Zuordnungsmodus des Arbeitsplatzreaders: einmal mit der angemeldeten Verwaltungssitzung koppeln, dann im Benutzerkonto einen Scanauftrag starten und ausdrücklich speichern. Auf Nutzerwunsch läuft die Kartenzuordnung im ersten privaten Homeoffice-Test über HTTP: unter Einstellungen → Allgemein den NFC-HTTP-Testschalter aktivieren und den Reader mit --http-test starten. Zertifikate folgen später. Der Produktionszugang bleibt HTTPS; die Zuordnungskopplung bucht keine Anwesenheit. [Einrichtung und Abnahmeplan](NFC-und-Anwesenheit.md#reader-für-die-verwaltungszuordnung-verbinden). Kein realer Dienst, Autostart oder Zertifikatsbestand verändert.

Aktueller Stand vom 8. Dezember 2026, Version 0.5.20: **CR393** und **CR392AC** sind vorhanden. Der CR393 ist am Windows-11-PC angeschlossen. Direkter PC/SC-Zugriff über den neuen Lesedienst ist mit einem Tag bestätigt (7 Byte UID, bei drei Sekunden Dauerauflage genau ein Scan). NFC Tools wurde vorher geschlossen; Codex hat keinen zusätzlichen Treiber installiert. Der zweite Tag, CR392AC und die vollständige Terminalbuchung sind offen. Für die Entwicklung zunächst den bestehenden Windows-Anschluss verwenden; endgültigen Terminalanschluss weiterhin gesondert klären. [Lesedienst, lokale Diagnose und Prüfplan](NFC-und-Anwesenheit.md#pcsc-reader-unter-windows-und-linux-0520) beschreiben den Ablauf.

Ein echter Reader kann zusätzlich zur UID-Simulation am Terminal-LXC erprobt werden. Vor der Einrichtung sind Proxmox-Version, Reader-Modell, Treiber und physischer Anschlussort festzustellen. Bei Anschluss am Proxmox-Host ist eine gezielte Gerätefreigabe an den Terminal-LXC vorgesehen; Proxmox beschreibt hierfür die Option `dev[n]` mit Gerätepfad und Zugriffsrechten in der [offiziellen Container-Konfiguration](https://github.com/proxmox/pve-docs/blob/master/generated/pct.conf.5-opts.adoc). Die konkrete Konfiguration ist für die eingesetzte Version zu prüfen; keine pauschale Freigabe sämtlicher USB-Geräte vorsehen.

Steckt der Reader am entfernten Arbeitsplatz-PC, verbindet die Fernanzeige ihn nicht automatisch mit dem Container. `tools/nfc_reader.py` kann seit 0.5.20 dort direkt lesen und Scans über die vorhandene mTLS-Terminal-API übermitteln. Die reale HTTPS-/Stationszertifikatsverbindung ist noch einzurichten beziehungsweise nachzuweisen. [USB/IP](https://www.kernel.org/doc/html/latest/usb/usbip_protocol.html) ist eine alternative Technik; eine Auswahl oder getestete Einrichtung liegt dafür noch nicht vor.

Für einen passenden PC/SC-/CCID-Reader soll im Terminal-LXC ein Hintergrunddienst die UID auslesen und an die MakerLab-Pass-API übermitteln. Der Browser bleibt die sichtbare Anwendung. Die konkreten Kandidaten aus der Hardwareliste sind weiterhin praktisch zu prüfen; die Möglichkeit der Gerätefreigabe bestätigt noch keine Reader-Kompatibilität.

Zum Prüfplan gehören Host- und Containerneustart, Browser-/Lesedienst-Wiederanlauf, Abziehen und erneutes Einstecken, Tagwechsel sowie fehlender Reader oder Serververbindung. Dabei die Gerätezuordnung nach erneutem Einstecken kontrollieren und Fehler erkennbar anzeigen. Quelle/Ziel der Gerätefreigabe, Treiber und Prüfergebnisse dokumentieren. Die [Arbeitsanweisung für Codex](Arbeitsanweisung-Codex.md) ordnet diese Schritte in die Umsetzung ein.

## Türterminal und Arbeitsplatz-Zugang

Die geplante Aufteilung besteht aus dem zentralen Server unter Proxmox, einem Türterminal mit NFC-Reader und Bildschirm sowie normalen Arbeitsplatz-PCs für die vollständige rollenabhängige Verwaltung. Der Reader ist lokal am Terminal angeschlossen. Raspberry Pi und USB-Reader sind bisherige Vorschläge; das konkrete Terminalgerät ist noch nicht festgelegt.

Das Terminal zeigt im Ruhezustand ausschließlich das MakerLab-Pass-Logo. Ein Teilnehmer-Scan zeigt den Zertifikatsstatus. Ein Mitarbeiter-Scan bietet optional eine Anmeldung an; anschließend sind ausschließlich Benutzersuche, Zertifikatsansicht und Zertifikatsbestätigung verfügbar. Alle anderen Funktionen werden über einen zweiten Admin-Link am Arbeitsplatz-PC bedient. Die detaillierten Rechte und offenen Anmeldeentscheidungen stehen in der [Projektdokumentation](MakerLab-Pass_Projektdokumentation.md).

Für die Umsetzung sind eine serverseitig eingeschränkte, stationsgebundene Mitarbeitersitzung und eine wirksame Trennung vom vollständigen Verwaltungszugang erforderlich. Stationszugangsdaten allein erlauben keine Verwaltungsaktion. Auch eine Anmeldung mit Admin-Rechten darf die Terminalbeschränkung nicht erweitern. Eine versteckte Navigation oder ein abweichender URL-Pfad genügt nicht; direkte Verwaltungsaufrufe und die Übernahme einer Arbeitsplatz-Sitzung sind in der Terminalumgebung ebenfalls zu unterbinden. Wie Anwendungsprüfung, Terminalkonfiguration und gegebenenfalls Netz-/Proxyregeln dafür zusammenspielen, ist noch zu entwerfen. Die vorhandenen Installationsskripte setzen diese Trennung noch nicht um.

Abmeldung und Inaktivitätsablauf führen zur reinen Logoanzeige zurück und beenden die Sitzung serverseitig. Anzeigedauer und Terminal-Inaktivitätslimit sind noch offen; der allgemeine Portalvorschlag von 30 Minuten ist dafür keine Festlegung. Bei Verbindungsverlust darf das Terminal keine alten Scan-Ergebnisse als aktuelle Freigabe anzeigen und keine Bestätigungen ausführen. Vor dem Pilot sind Neustart in die Logoanzeige, Reader-Anbindung, optionale Mitarbeiteranmeldung, Sitzungstrennung und Verweigerung sämtlicher anderer Funktionen praktisch zu prüfen.

### Hardware: NFC-Reader und Tags

**Stand: 1. Dezember 2026.** Die Hardwareliste enthält den bisher besprochenen Reader und die vom Nutzer genannten Produktverweise. Es wurden keine Geräte bestellt oder praktisch getestet. Die endgültige Zuordnung der ursprünglichen Amazon-Kurzlinks ist noch offen; daraus werden keine Produktdaten abgeleitet.

| Komponente | Beschreibung und vorgesehener Einsatz | Quelle / Status |
|---|---|---|
| ACS ACR1252U – USB NFC Reader III | Kontaktloser 13,56-MHz-USB-Leser/-Schreiber mit CCID und PC/SC. Unterstützt ISO 14443 A/B, MIFARE, FeliCa und ISO 18092. Stromversorgung über USB; steuerbare LED und Summer. Varianten M1 mit USB-A und MF mit USB-C. Hersteller nennt Linux-Unterstützung; konkrete Terminal-/ARM-Anbindung ist noch zu prüfen. Am Terminal soll der lokale Lesedienst die Tag-UID erfassen. | [ACS-Herstellerbeschreibung](https://www.acs.com.hk/en/products/342/). Bisher besprochene Reader-Option; Zuordnung zu den Nutzer-Kurzlinks und konkrete Anschlussvariante noch nicht bestätigt. |
| Chipkartenleser für Personalausweis und Bankkarten, schwarz, Amazon-ASIN `B0H8CRTRMV` | Laut übermittelter URL-Bezeichnung ein Chipkartenleser für Personalausweis und Bankkarten. Als weiterer Reader-Kandidat für das Terminal aufgenommen. Ob kontaktloses NFC und das Auslesen der vorgesehenen Tag-UIDs unterstützt werden, ist noch nicht belegt. | [Amazon-Produktlink](https://www.amazon.de/dp/B0H8CRTRMV). Produktseite nicht auslesbar; Hersteller, Modell, USB-Anschluss, Kontakt-/NFC-Betriebsarten, Funkstandards, PC/SC-/CCID-Unterstützung und Linux-/ARM-Kompatibilität offen. Keine Gleichsetzung mit ACR1252U oder ähnlich benannten Angeboten. |
| NTAG215-Tags, Amazon-ASIN `B0CSW9R7P7` | Vom Nutzer als wiederbeschreibbares NTAG215-Produkt verlinkt. Chipdaten für NTAG215: NFC Forum Type 2, ISO 14443 A, 13,56 MHz, 504 Byte beschreibbarer Nutzspeicher und werkseitige 7-Byte-UID. Für MakerLab Pass wird die UID einer Person zugeordnet; Zertifikate und Rollen bleiben auf dem Server. Der Nutzspeicher muss für den Check-in nicht beschrieben werden. | [Amazon-Produktlink](https://www.amazon.de/dp/B0CSW9R7P7), [NXP-Chipbeschreibung](https://www.nxp.com/products/NTAG213_215_216) und [NXP-Speicherangaben](https://docs.nxp.com/bundle/NTAG213_215_216/page/topics/get_version.html). Beide nachgereichten langen Amazon-Links haben dieselbe ASIN und werden als ein Produkt geführt. |
| Aluminiumkarten zur Laserbeschriftung, Amazon-ASIN `B0HGPYQF99` | Die vom Nutzer übermittelte URL bezeichnet Visitenkarten beziehungsweise Aluminiumkarten/-blech zur Laserbeschriftung. Als mögliche beschriftbare Träger für einen separaten NFC-Tag aufgenommen; eine integrierte NFC-Funktion ist nicht belegt. | [Amazon-Produktlink](https://www.amazon.de/dp/B0HGPYQF99). Produktseite nicht auslesbar; Einordnung ausschließlich anhand der URL-Bezeichnung. Marke, Maße, Stärke, Beschichtung, Liefermenge und Eignung für den vorhandenen Laser sind offen. |
| Eltichorix Anti-Metall-Tags, Amazon-ASIN `B0HKVJ41SZ` | Laut übermittelter URL-Bezeichnung wiederbeschreibbarer Artikel mit Anti-Metall-Schicht, auch mit Bezug zu 3D-Druckern. Als NFC-Tag-Kandidat für die Montage auf den Aluminiumkarten aufgenommen. | [Amazon-Produktlink](https://www.amazon.de/dp/B0HKVJ41SZ). Produktseite nicht auslesbar; Chiptyp, Funkstandard, Speicher, UID-Eigenschaften, Abmessungen, Klebung, Material der Anti-Metall-Schicht und Liefermenge sind nicht verifiziert. Angaben ähnlich benannter Produkte mit anderen ASINs werden nicht übertragen. |

Die NTAG215-Chipdaten beschreiben den Chiptyp, nicht eine verifizierte Lieferung des Amazon-Angebots. Produktmarke, Liefermenge, Bauform, Abmessungen, Material und eine mögliche Klebeschicht konnten aus der Amazon-Produktseite nicht verifiziert werden. Diese Merkmale sind vor der Konstruktion des 3D-gedruckten Schlüsselanhängers zu klären. Der Artikel wird bis dahin allgemein als Tag geführt, nicht als bestätigter selbstklebender Sticker oder Karte in einem bestimmten Format.

Aus den genannten Funkstandards ergibt sich eine erwartete grundsätzliche Kompatibilität zwischen ACR1252U und NTAG215; dies ist eine Planungsableitung und noch keine Abnahme der konkreten Kombination. Reader-Anschluss, Treiber und UID-Auslesung müssen auf dem gewählten Terminal praktisch geprüft werden.

Für den zusätzlich verlinkten Kartenleser `B0H8CRTRMV` gilt diese Kompatibilitätsableitung nicht. Vor einer Auswahl sind kontaktloses Lesen der vorgesehenen Tags, unterstützte Funkstandards und die UID-Auslesung über eine nutzbare lokale Schnittstelle nachzuweisen. Die Bezeichnung als Chipkartenleser für Ausweise oder Bankkarten genügt dafür nicht. Beide Reader sind derzeit Kandidaten; eine endgültige Auswahl oder Ablösung des ACR1252U ist nicht festgelegt.

**Aluminiumkarte und NFC:** Eine Aluminiumkarte ist ohne belegten Chip-/Antennenaufbau nicht als NFC-Tag einzuplanen. Soll ein separater Tag darauf montiert werden, muss die Metallumgebung berücksichtigt werden: Metall in Antennennähe kann die NFC-Kommunikation beeinträchtigen; eine geeignete Ferritlage beziehungsweise ein für Metallmontage ausgelegter Tag ist dafür zu prüfen. Dies belegt noch keine Eignung des verlinkten NTAG215-Artikels für die Aluminiumkarte. Die Kombination aus Träger, Befestigung, NFC-Tag und Reader muss im fertigen Aufbau getestet werden. Grundlage: [STMicroelectronics zu NFC-Tags auf Metall und Tests im Endprodukt](https://www.st.com/content/st_com/en/support/learning/essentials-and-insights/connectivity/nfc/nfc-touchpoints.html).

Als konkreter Kandidat für diesen Aufbau ist der nachgereichte Eltichorix-Artikel `B0HKVJ41SZ` vorgesehen: Aluminiumkarte `B0HGPYQF99` mit separat angebrachtem Anti-Metall-Tag. Die Anti-Metall-Bezeichnung allein belegt weder Reader-Kompatibilität noch einen bestimmten Chiptyp oder Schichtaufbau. Insbesondere werden die NTAG215-Daten des Artikels `B0CSW9R7P7` nicht diesem Produkt zugeordnet. Vor dem Prototyp sind Funkstandard und UID-Auslesung mit dem vorgesehenen Reader zu prüfen; anschließend Lesbarkeit und Befestigung auf der tatsächlichen Aluminiumkarte erproben. Eine endgültige Hardwarefreigabe ist damit noch nicht erfolgt.

#### Noch zu identifizierende Nutzer-Produktlinks

| Ursprünglicher Link | Dokumentierter Stand |
|---|---|
| [Amazon-Kurzlink B0g796jFS](https://link.amazon/B0g796jFS) | Nicht auflösbar; Produktname und Zuordnung zu Reader oder Tags offen. |
| [Amazon-Kurzlink B002yn3Ro](https://link.amazon/B002yn3Ro) | Nicht auflösbar; Produktname und Zuordnung zu Reader oder Tags offen. |
| [Amazon-Kurzlink B09wQUUp9](https://link.amazon/B09wQUUp9) | Nicht auflösbar; Produktname und Zuordnung zu Reader oder Tags offen. |
| [Amazon-Kurzlink B0jdgFtZ5](https://link.amazon/B0jdgFtZ5) | Dreimal identisch genannt, einmal aufgenommen. Produktname und Zuordnung zu Reader oder Tags offen. |
| [Amazon-Kurzlink B09VMNb1o](https://link.amazon/B09VMNb1o) | Nachgereichter Link; ebenfalls nicht auflösbar. Produktname und Zuordnung zu Reader oder Tags offen. |
| [Amazon-Kurzlink B0clUO8Xd](https://link.amazon/B0clUO8Xd) | Nachgereichter Link; ebenfalls nicht auflösbar. Produktname und Zuordnung zu Reader oder Tags offen. |
| [Amazon-Produkt B0GWH8XZDP](https://www.amazon.de/dp/B0GWH8XZDP) | Vollständiger Produktlink mit ASIN; Produktseite nicht auslesbar und keine Suchtreffer zur ASIN. Produktname, Kategorie und technische Daten offen; keine Zuordnung zu Reader, Tags oder Trägermaterial vorgenommen. |

Die Kurzlink-Kennungen werden nicht als Amazon-ASIN interpretiert. Welche dieser Verweise zu den nachgereichten Produkten `B0CSW9R7P7`, `B0HGPYQF99`, `B0HKVJ41SZ` und `B0H8CRTRMV` gehören, ist nicht bestätigt; die Kurzlinks können auch Trägermaterial oder Zubehör betreffen.

#### Hardware-Prüfung vor dem Pilot

- Geliefertes Reader-Modell, USB-Variante und Tag-Ausführung mit der Hardwareliste abgleichen; Treiber-/PC/SC-Anbindung auf dem tatsächlichen Terminal prüfen.
- Für den Reader-Kandidaten `B0H8CRTRMV` Hersteller und Modell feststellen sowie NFC-Funktion, Funkstandards, lokale UID-Auslesung und Unterstützung des Terminal-Betriebssystems prüfen. UID-Auslesung sowohl mit den NTAG215-Tags als auch mit dem konkret gewählten Anti-Metall-Tag testen; erst danach über den Reader entscheiden.
- UID-Erkennung mit mehreren Tags und wiederholtem Auflegen prüfen; Ausgabe, Zuordnung und Sperre im System testen. Für NTAG215 eine vollständige 7-Byte-UID ohne verlorene führende Nullen verarbeiten.
- Verhalten bei aufgelegtem Tag, schnellem Tagwechsel, mehreren Tags am Leser sowie Abziehen und Wiederanschließen des Readers prüfen; ein dauerhaft aufgelegter Tag darf keine wiederholten Bestätigungen auslösen.
- Erkennung im fertigen Anhänger mit Deckel und Schlüsselring, in den vorgesehenen Ausrichtungen und am geplanten Montageort prüfen. Erst nach diesem Test Bauform und Gehäuse freigeben.
- Bei Verwendung der Aluminiumkarten: Material, Abmessungen, Beschichtung und Eignung zur vorgesehenen Laserbeschriftung klären. NFC-Aufbau mit geeigneter Metallentkopplung, Befestigung, Leseseite und Lesereichweite im fertigen Zustand prüfen; Funktion des Tags nach der Beschriftung erneut nachweisen. Eine integrierte NFC-Funktion des Kartenartikels ist vor deren Nutzung gesondert zu belegen.
- Für den Eltichorix-Kandidaten `B0HKVJ41SZ` zunächst Chiptyp, Funkstandard, UID-Eigenschaften und Abmessungen feststellen. Auslesen und Zuordnen der UID mit dem vorgesehenen Reader sowie Haftung und wiederholtes Lesen auf Aluminiumkarte `B0HGPYQF99` prüfen; erst danach als geeignete Kombination dokumentieren.
- Neustart des Terminals, Wiederanlauf des Lesedienstes und mTLS-Zugang zur API prüfen. Unbekannte oder gesperrte Tags und Serverausfälle müssen die festgelegten Anzeigen auslösen.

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

Der Admin kann beim Setup die Werte mit Enter übernehmen oder ändern. Im Produktionsmodus wird eine HTTPS-Adresse angegeben; im ausdrücklich gewählten Homeoffice-Modus eine private HTTP-Adresse mit dem internen Port. Es gibt keine geratenen Zugangsdaten und kein Standard-Adminpasswort.

| Einstellung | Vorschlag | Pflege |
|---|---|---|
| GitHub-Repository / Branch | `know-how-schmiede/MakerLab-Pass`, `main` | Installation; Branch kann ein eigens gepflegter stabiler Branch sein |
| Dienstbenutzer | `makerlab-pass` ohne Login-Shell | Installation |
| Web-Port | HTTP-Test: `80`; Produktionsbackend: `8080` | Neue HTTP-Tests ohne Portangabe öffnen; Produktion öffentlich über HTTPS/443 am Reverse Proxy. Gespeicherte Ports bestehender Installationen erhalten |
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
| Automatisches GitHub-Update | Produktion `yes`, Homeoffice `no`; bei Aktivierung täglich ab 03:30 Uhr Berlin plus bis zu 15 Minuten Streuung | Setup; ausdrücklich auswählbar |
| PDF-Uploadlimit | 10 MiB je Datei | Backend und Reverse Proxy aufeinander abstimmen |

Vorwarnfrist und Wiederholungsfristen einer Einweisung sind unabhängig. Eine Erinnerungsmail verlängert keinen Nachweis. Die Hochschul-Mailservervorgaben bestimmen tatsächlichen SMTP-Host, Port, Authentifizierung und Absender.

Chat-Infomails nutzen denselben SMTP-Zugang und dieselbe Outbox. Der kurze Versandlauf plant zunächst fällige Chat-Hinweise und versendet sie nach erneuter Lesestatus-/Berechtigungsprüfung. Damit gilt für Chat-Hinweise die eingestellte Wartezeit auch außerhalb des morgendlichen Versandfensters für Zertifikatsvorwarnungen. Ein Web-Worker startet keinen eigenen Chat-Timer. Chat-Anzeige und Ungelesen-Zähler bleiben auch bei deaktiviertem SMTP nutzbar. Die bestätigten 60 Minuten sind ein Ausgangswert, den der Admin im Backend ändern kann; Queue und SMTP können die tatsächliche Zustellung verzögern.

## Einfache Einstiegsskripte

Die Namen orientieren sich an NeoFab/NeoFab2. Alle Shell-Dateien werden mit LF ausgeliefert und ausdrücklich über `bash` gestartet.

| Skript | Aufgabe |
|---|---|
| [setupMakerLabPass](../script/setupMakerLabPass) | Standardmäßig schreibfreie Vorschau; `--apply` installiert nach Bestätigung und startet die Webseite; `--homeoffice --public-url URL` erlaubt den lokalen HTTP-Test |
| [setupMakerLabPassService](../script/setupMakerLabPassService) | Webdienst, Ablaufprüfung, Versand und Update-Timer konfigurieren und Bereitschaft prüfen |
| [upDateMakerLabPassService](../script/upDateMakerLabPassService) | Nichtinteraktives Update vom konfigurierten GitHub-Branch mit Sicherung und Migration |
| [statusMakerLabPass](../script/statusMakerLabPass) | Status, Version, Admin-Metadaten und Bereitschaft anzeigen; keine Passwörter ausgeben |
| [common.sh](../script/common.sh) | Gemeinsame Prüfungen, Dienste, Sperre und Abschlussübersicht |

Aktuell ausführbare Vorschau aus dem Checkout:

```bash
bash script/setupMakerLabPass --plan
```

Im Produktionsmodus mit vorhandenem HTTPS-Reverse-Proxy, als root und aus einem geprüften Checkout:

```bash
bash script/setupMakerLabPass --apply
bash /opt/makerlab-pass/current/script/setupMakerLabPassService
bash /opt/makerlab-pass/current/script/statusMakerLabPass
```

Das Setup legt keinen Admin automatisch an. Ein erster System-Admin wird interaktiv über `create-admin` mit verdeckter Passworteingabe angelegt; danach ist ab dem tatsächlich installierten 0.2.0 die Anmeldung unter `/login` möglich. Passwort-Hash und Audit-Eintrag werden gemeinsam gespeichert. Kontomails benötigen den lokalen Konfigurationsblock aus [Konten und Anmeldung](Konten-und-Anmeldung.md); allgemeines SMTP-Backend und Erinnerungen sind noch nicht verfügbar. Das Setup selbst versendet keine E-Mail.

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

Systemd verwaltet `makerlab-pass.service` und bei Aktivierung den Update-Timer. Unit-Dateien für Erinnerungen und Versand werden vorbereitet. Ab 0.2.0 aktiviert der Startablauf den Kontomailtimer nur bei konfiguriertem Transport und erfolgreicher Webbereitschaft; der Erinnerungstimer bleibt deaktiviert. Die Mailprozesse arbeiten als kurzlebige Einzelprozesse. Ein systemd-Timer startet denselben bereits aktiven Dienst nicht erneut. [systemd-Timerverhalten](https://www.freedesktop.org/software/systemd/man/latest/systemd.timer.html).

Die erzeugten Units sind skriptverwaltet. Lokale Ergänzungen über systemd-Drop-ins pflegen; Port und Worker in der root-eigenen Installationskonfiguration ändern und anschließend das Service-Skript ausführen. Diensteinstellungen werden dabei neu erzeugt. Der frühe Kontomailtransport aus 0.2.0 verwendet ausschließlich die geschützte lokale TOML-Konfiguration. Für das spätere allgemeine SMTP-Backend wird das Geheimnis verschlüsselt in Backend-Einstellungen gespeichert; der dazugehörige Schlüssel liegt in der root-verwalteten Laufzeitkonfiguration außerhalb des Git-Repositories. Diese Backend-Verschlüsselung ist noch zu implementieren. Gunicorn-Zugriffslogs enthalten in den neuen Units keine Requestpfade, damit Bestätigungs-/Reset-Links nicht protokolliert werden; externe Proxylogs entsprechend konfigurieren.

## Nichtinteraktiver Updateablauf

**Rechtekorrektur ab 0.1.2:** Nach dem Schreiben der Revisionskennung setzen Erstinstallation und Update den Modus der root-eigenen Datei `REVISION` ausdrücklich auf `0644`. In 0.1.0/0.1.1 entstand sie unter umask `027` mit `0640 root:root`; der Webdienst konnte sie trotz erfolgreicher Datenbankprüfung nicht lesen und meldete fehlende Bereitschaft. Der Nutzer hat genau diesen Zustand im Server-LXC nachgewiesen. Die [gezielte Reparatur und der erste Wechsel auf das korrigierte Updateskript](Installation-und-Updates.md#revisionsdatei-ist-für-den-webdienst-nicht-lesbar) sind dokumentiert. Beim ersten Update aus 0.1.0/0.1.1 das neue Skript aus dem aktualisierten Download-Checkout aufrufen, sobald der korrigierte Stand veröffentlicht ist; der alte installierte Updater würde sonst seine bereits geladenen fehlerhaften Funktionen ausführen. Die manuelle Reparatur ist im realen LXC nachgewiesen: Der Nutzer übermittelt Status-Exit-Code 0, die laufende Revision 5a1ee6fb00074d0cd20a07bacfaaa640f5803ad2 und eine Aufnahme mit „Application ready“. Installierte Serverversion bleibt 0.1.0. Anschließend hat der Nutzer auch den tatsächlichen Versionswechsel auf 0.1.2 mit Exit-Code 0, Schema 0001, aktivem Dienst und Antwortrevision 9d2da8f3e9dcf158e13404933a9d5cbd9073ab6b nachgewiesen. Die lokale Sicherung wird als vollständig gemeldet: /var/backups/makerlab-pass/20261202T202717Z-tTMu0e. Ein Rücksicherungstest und der Vergleich befüllter fachlicher Testdatensätze bleiben offen.

```bash
bash /opt/makerlab-pass/current/script/upDateMakerLabPassService
```

Der tägliche Timer führt genau diesen Befehl aus, ohne Rückfrage und ohne Passwortdialog. Git-Zugriffe dürfen keine interaktive Authentifizierung verlangen. Für das öffentliche Projekt wird HTTPS ohne eingebettete Zugangsdaten verwendet.

1. Debian/LXC, lokale Konfiguration, laufende Wartungssperre, Repository und Git-Ursprung prüfen. Branch abrufen und ausschließlich einen Nachfolger des installierten Commits akzeptieren.
2. Wenn der Commit unverändert ist, ohne Dienstunterbrechung abschließen. Sonst ein separates Release bauen und Abhängigkeiten aus einer vollständigen Hash-Lockdatei installieren. Bei einem Fehler läuft der alte Dienst weiter.
3. Erinnerungs- und Versandtimer sowie alle Anwendungsprozesse anhalten. Datenverzeichnis, Konfiguration, Units und bisherige Release-Referenz sichern. Der automatische Update-Timer wird nicht als Teil der Anwendung gestoppt; seine Wartungssperre verhindert parallele Läufe.
4. Migration und fachliche Prüfungen mit dem neuen Release ausführen. `current` umschalten, Units aktualisieren und Webdienst starten.
5. Lokale Bereitschaft einschließlich des erwarteten Git-Commits prüfen. Erinnerungs- und Versandtimer bleiben in 0.1.0 deaktiviert; ihre spätere Aktivierung gehört zur Umsetzung der jeweiligen Module.
6. Ergebnis, Version, Commit über den Statusendpunkt, URL, Workerzahl, Dienststatus, Timer, Pfade, Sicherung und Diagnosebefehle in der Konsole beziehungsweise im Journal anzeigen. Secrets werden ausgelassen.

Nach einem Fehler ab dem Anhalten bleiben Web- und Hintergrundprozesse gestoppt. Das Skript meldet einen Fehler und den Sicherungspfad. Es gibt keinen unbeaufsichtigten Datenbank-Downgrade. Netzwerk- oder Buildfehler vor dem Stopp verändern die laufende Anwendung nicht. Das Update ist im Erfolgsfall vollständig unbeaufsichtigt; ein Fehler benötigt eine gezielte Diagnose. Release-Prüfungen im GitHub-Branch sind vor Aktivierung im Produktivbetrieb erforderlich. Betriebssystemupdates sind ein eigener administrativer Vorgang.

## Wiederherstellung nach fehlgeschlagenem Update

Eine vollständige Sicherung enthält `state.tar.gz`, `units/`, `revision.txt` und `release.txt`. Das alte Release und seine venv bleiben am ursprünglichen Pfad erhalten. Nach Auswahl einer vollständigen Sicherung müssen Anwendung und Hintergrunddienste gestoppt bleiben. Archivinhalt prüfen, den fehlgeschlagenen Datenstand zur Diagnose separat sichern und dann **Daten, Konfiguration und Units gemeinsam** aus derselben Sicherung wiederherstellen. Neue Dateien aus dem fehlgeschlagenen Datenverzeichnis dürfen dabei nicht unbemerkt übrig bleiben; das alte Verzeichnis vor der Wiederherstellung kontrolliert beiseitelegen. Anschließend den `current`-Symlink auf das in `release.txt` genannte alte Release setzen, systemd neu laden und mit dessen Runtime `check` sowie die Bereitschaft prüfen. Erst danach Webdienst und zuvor aktivierte Timer freigeben.

Keine bloße Git-Rücksetzung gegen eine bereits migrierte Datenbank durchführen. Die detaillierte Wiederherstellungsabnahme mit realem Schema steht noch aus. Sicherungen können Profile, PDFs und SMTP-Schlüssel enthalten und bleiben ausschließlich für berechtigte Administratoren zugänglich.

## Verbindlicher Runtime-Vertrag für die spätere Implementierung

Die Skripte verlangen `requirements.lock` (vollständig aufgelöst, Versionspins und Hashes), `wsgi.py` mit `app`, `version.py` und `tools/runtime.py`. Diese Dateien sind ab 0.1.0 für die erste Statusseite enthalten. Fehlende Dateien verhindern weiterhin eine Installation. Der folgende Vertrag enthält auch spätere Mailfunktionen: `prepare-reminders` bricht weiterhin ausdrücklich ab; sein Timer bleibt deaktiviert. `send-mail` verarbeitet ab 0.2.0 die frühe Kontomailqueue; deren Timer wird nur bei konfiguriertem Kontomailtransport aktiviert. `account-mail-enabled` meldet per Exit-Code 0 einen konfigurierten Transport, sonst 1. Web-Anmeldung und Kontenabläufe sind implementiert, die übrigen Fachmodule stehen noch aus. Einrichtung und Nachweise stehen in [Konten und Anmeldung](Konten-und-Anmeldung.md).

`tools/runtime.py` muss mit dem Python-Interpreter des Releases folgende Befehle bereitstellen und bei Fehlern einen Exit-Code ungleich null liefern:

| Befehl | Erwartung |
|---|---|
| `init-config --output … --data-dir … --public-url …` | Sichere Konfiguration mit neuen Secrets und den vorgeschlagenen Werten erzeugen; SMTP deaktiviert; keine Geheimnisse ausgeben |
| `migrate` | Datenbankmigrationen genau einmal je Schemaänderung anwenden |
| `check` | Konfiguration, Datenbankstand, referenzierte Dateipfade und fachliche Konsistenz prüfen |
| `create-admin` | Ersten System-Admin mit verdeckter Passworteingabe anlegen; Eingabe aus TTY lesen, da `runuser` verwendet wird |
| `maintenance-info` | Projektversion, Migrationsstand und Admin-Kontokennungen ohne Passwörter oder SMTP-Geheimnisse anzeigen |
| `prepare-reminders` | Fällige Nachrichten unter Beachtung des Backend-Zeitfensters idempotent erzeugen und veraltete Nachrichten verwerfen |
| `send-mail --limit 20` | Zunächst fällige Chat-Hinweise planen, danach zusammen höchstens 20 fällige Konto-/Outbox-Mails mit atomarer Lease und begrenzten Wiederholungen verarbeiten; vor Chat-/Erinnerungsversand aktuelle Voraussetzungen erneut prüfen. Bei deaktiviertem Transport ohne Versand erfolgreich beenden. |
| `account-mail-enabled` | Exit-Code 0 bei konfiguriertem Kontomailtransport, sonst 1; keine Ausgabe von Geheimnissen |

`GET /health/ready` muss nur bei erreichbarer Datenbank und passendem Migrationsstand HTTP 200 liefern, dessen Textkörper exakt der Datei `REVISION` des laufenden Releases entspricht, ohne abschließenden Zeilenumbruch. SMTP-Ausfall macht das Portal nicht unbenutzbar, wird aber im Backend als Versandfehler angezeigt. Sitzungen und Warteschlange müssen zwischen Web-Workern geteilt sein. Ausschließlich genau definierte Proxy-Header vertrauenswürdiger Reverse Proxies berücksichtigen.

## Noch offene Betriebsabnahme

Shell-Syntax, schreibfreie Vorschau, Installationsabbruch, private HTTP-Konfiguration und ausgewählte Updatefehlerpfade sind lokal geprüft. Die 80 Pythonprüfungen decken zusätzlich den Einweisungsablauf, Uploads, getrennte Bestätigungen, Versionserhalt und Migration 0005 ab; die bisherigen Fälle umfassen Matrixverwaltung, Erteilen/Entziehen in bestehenden Sitzungen, getrennte Anlage/Freischaltung, feste Rechte, veraltete Formulare, Persistenz und Audit-Rollback sowie Rollen-/Accounts-Filter, Hiwi-Leserechte, Rollenwechsel, kombinierte Vorauswahl, Rollenbegrenzung und Filterung vor der Treffergrenze sowie Konfiguration, befüllte Migrationen bis Schema 0004 und Abbruch/Rollback des Tabellenumbaus, manuelle Anlage ohne Mailtransport, verpflichtenden Erstpasswortwechsel, Kontoabläufe, Rechte, Tokenkonkurrenz, Sitzungen, Mailleases, simulierte SMTP-Versuche und Audit-Rollback ab. 24 Betriebs-/Kiosktests prüfen auch die bedingte Kontomailtimer-Aktivierung und das bereinigte Zugriffslogformat. Browserprüfungen umfassen Statusseite und sechs Kontoseiten auf Desktop und Mobilgeräten. Erstinstallation und echter Updateweg bis 0.1.2 sind im LXC bestätigt. Webversion 0.2.0 ist durch Nutzeraufnahmen bestätigt. Benutzeranlage ohne Mail ist inzwischen vom Nutzer bestätigt, dabei Version 0.2.2 benannt. Veröffentlichung und laufende Version 0.2.3 sind inzwischen mit gleicher Revision belegt, die Rollenauswahl vom Nutzer bestätigt. Die Rechtematrix 0.2.4 ist lokal geprüft; ihr Serverupdate und ihre Nutzerabnahme stehen aus; reale SMTP-Zustellung, Wiederherstellung und mehrere echte Web-Worker sind weiter gemäß [Konten-Prüfplan](Konten-und-Anmeldung.md#prüfplan-und-tatsächlicher-stand) abzunehmen. Ressourcenvorschläge anhand gemessener CPU-/RAM-Nutzung, Latenzen und Datenbank-Wartezeiten anpassen.

Für Chat-Infomails zusätzlich kurze und lange Ungelesen-Fristen, Versand an Teilnehmende und an Mitarbeitende/Admins, Lesen vor SMTP-Versand, Wiederanlauf nach Ausfall und Bündelung unter mehreren Web-Workern prüfen. Die bestehende Service-Struktur wird dafür verwendet; die Chat-Planung ist ab 0.5.1 implementiert und lokal mit Ersatzversand geprüft. Reale Mailtests bleiben verschoben.

Die Debian-Zielversion wird in der [offiziellen Debian-13-Dokumentation](https://www.debian.org/releases/trixie/) beschrieben. Die Ressourcenwerte und Betriebsaufteilung oben sind projektspezifische Vorschläge.
