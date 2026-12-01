# Timeline

[README](../README.md) · [Projektdokumentation](MakerLab-Pass_Projektdokumentation.md) · [Roadmap](Roadmap.md) · [Datenbank](Datenbank.md) · [Betrieb](Betrieb.md) · [Design-Guide](Design-Guide.md)

**Aktuelle Version:** 0.0.0

Diese Timeline dokumentiert tatsächliche Änderungen. Neue Einträge stehen immer direkt unter dieser Einführung, vor allen älteren Einträgen. Auch bei mehreren Einträgen am selben Tag steht die neueste Änderung zuerst. Jeder Eintrag nennt Datum, Projektversion, Änderungen und gegebenenfalls offene Prüfungen. Geplante Arbeit gehört in die [Roadmap](Roadmap.md).

## 1. Dezember 2026 — Version 0.0.0 — Zertifikatslösung für Terminals festgelegt

- Nutzerentscheidung festgehalten: eigenes Client-Zertifikat je Terminal/Station mit mTLS ist verbindliche Geräteerkennung. Die Variantenwahl ist abgeschlossen.
- Feste IP als optionale Ergänzung für Netzregeln eingeordnet; kein reiner IP-Betriebsmodus und kein Rückfall auf IP-Freigabe vorgesehen. Persönliche Mitarbeiteranmeldung bleibt getrennt.
- README, Betrieb, Projektdokumentation, Roadmap und Prüfkriterien auf die verbindliche Lösung angepasst. Im logischen Datenbankentwurf Stationsgeheimnis durch registrierte Stationszertifikate mit Fingerabdruck, Gültigkeit und Sperre ersetzt; mehrere Zertifikate zur Rotation vorgesehen.
- Offen bleiben Implementierung, Zertifikatsverwaltung, Browser-/Lesedienst-Anbindung, konkrete Netz-/Proxyregeln und praktische Abnahme. Keine Zertifikate ausgestellt und keine Installation geändert. Projektversion bleibt 0.0.0.

## 1. Dezember 2026 — Version 0.0.0 — Varianten zur Terminal-Geräteerkennung

- Nutzer-Vorschläge feste Terminal-IP und Zertifikat auf dem Terminal aufgenommen. Empfehlung als offener Entwurf dokumentiert: eigenes Client-Zertifikat je Station (mTLS), ergänzt um eine feste IP für Netzregeln; keine endgültige Auswahl getroffen.
- TLS-Geräteprüfung von Anwendungssitzung und persönlicher Mitarbeiteranmeldung getrennt. Aktive Stations-/Zertifikatszuordnung und Sitzungsbindung sollen bei jeder neuen Sitzung und jedem geschützten Aufruf geprüft werden.
- Proxy-Vertrauensgrenze, Schutz privater Schlüssel, Zertifikatsverwaltung und Abweisung gesperrter Geräte auch bei bestehenden Sitzungen beschrieben. Fehlendes Zertifikat darf keinen vollständigen Arbeitsplatz-Zugang eröffnen; kein automatischer Rückfall auf IP-Freigabe.
- Betrieb, Projektdokumentation, Datenbankentwurf, Roadmap und Pilot-Prüfkriterien ergänzt. Technische Grundlagen anhand offizieller NGINX-Dokumentation und des OWASP Session Management Cheat Sheet geprüft.
- Offen: endgültige Variantenwahl und Umsetzung einschließlich Zertifikatsverwaltung, Browser-/Lesedienst-Anbindung, Netz-/Proxyregeln und praktischer Abnahme. Keine Zertifikate ausgestellt, keine Laufzeitkonfiguration oder Installation geändert. Projektversion bleibt 0.0.0.

## 1. Dezember 2026 — Version 0.0.0 — Türterminal und getrennter Verwaltungszugang

- Hardwareaufteilung konkretisiert: zentraler Server unter Proxmox, Türterminal mit Bildschirm und NFC-Reader sowie normaler Arbeitsplatz-PC für die vollständige rollenabhängige Verwaltung über einen zweiten Admin-Link. Das konkrete Terminalgerät bleibt offen; Raspberry Pi ist weiterhin ein Vorschlag.
- Ausschließliche Logoanzeige im Ruhezustand, Zertifikatsstatus nach Teilnehmer-Scan und optionale Mitarbeiteranmeldung nach Mitarbeiter-Scan festgehalten.
- Terminalumfang auf Benutzer suchen, Zertifikate anzeigen und Zertifikate bestätigen begrenzt. Alle weiteren Funktionen bleiben am Terminal gesperrt, auch für Admins und System-Admins.
- Serverseitige Prüfung von Sitzungskontext, Stationsbindung und Rollen-/Datensatzrechten vorgesehen. Getrennte Links allein genügen nicht; direkte Verwaltungsaufrufe und die Übernahme vollständiger Arbeitsplatz-Sitzungen sind ebenfalls abzudecken.
- Datenbankentwurf um Terminalkontext und Stationsbezug für Sitzungen sowie Mitarbeiter- und Stationsbezug bei Bestätigungen ergänzt. README, Projektdokumentation, Roadmap, Betrieb und Design-Guide aufeinander abgestimmt.
- Dokumentationsprüfung erfolgreich: 134 lokale Verweise, UTF-8, Version 0.0.0 und Timeline-Reihenfolge geprüft. Keine Laufzeitimplementierung oder Installation geändert.
- Offen: Terminalhardware, genaue Bedeutung der Zertifikatsbestätigung, Anmeldemethode, Anzeigedauer, Inaktivitätslimit und weitere Scans während einer Mitarbeitersitzung. Oberfläche und serverseitige Zugangstrennung implementieren; danach Rechte, Abmeldung, Neustart und Verbindungsfehler im Pilot prüfen. Vorhandene Screenshots enthalten noch keine Terminalansichten.

## 1. Dezember 2026 — Version 0.0.0 — Interner Chat und Hinweise auf ungelesene Nachrichten

- Internen Textchat im Messenger-Stil als Funktion aufgenommen: Admins/Mitarbeitende schreiben Teilnehmenden; Teilnehmende können bei Mitarbeitenden/Admins anfragen und antworten.
- Gesprächsliste, Nachrichtenverlauf, Ungelesen-Zähler und aktive Lesebestätigungen spezifiziert. Nur sichtbar angezeigte Nachrichten im aktiven Gespräch werden als gelesen bestätigt; Hintergrundabrufe reichen nicht aus.
- Automatische Info-Mails für beide Kommunikationsrichtungen nach einer im Backend einstellbaren Ungelesen-Frist ergänzt; Vorschlag 60 Minuten. Mails enthalten einen direkten Vorgangslink und werden je Gespräch und Empfänger gebündelt.
- Unterdrückung überholter Hinweise nach dem Lesen, erneute Berechtigungsprüfung vor Versand, Login mit Rückkehr zum Gespräch und Audit-Ereignisse ohne Chat-Texte festgelegt.
- Datenbankentwurf um Gespräche, Mitgliedschaften, Nachrichten, Lesebestätigungen und Chat-Benachrichtigungsaufträge erweitert. Bestehende SMTP-Konfiguration und Versandwarteschlange werden weiterverwendet.
- README, Roadmap, Betriebsleitfaden und Design-Guide aktualisiert. Der kurze vorhandene Versandlauf soll auch fällige Chat-Hinweise planen; es ist kein zusätzlicher Timer je Web-Worker vorgesehen.
- Dokumentationsprüfung erfolgreich: 133 lokale Verweise, UTF-8, Version 0.0.0 und absteigende Timeline-Datumsreihenfolge geprüft. Die Prüfung erwartet nun keine fest benannte letzte Funktion mehr.
- Offene Nachtests: Chat-Backend und Oberfläche, aktive Lesebestätigung, Bündelung, Mailversand und direkte Links nach Login implementieren und prüfen. Bestehende Screenshots zeigen noch keine Chat-Ansicht. Projektversion bleibt 0.0.0.

## 1. Dezember 2026 — Version 0.0.0 — Ablaufmails, LXC-Betrieb und Designentwürfe

- Automatische E-Mail-Vorwarnung bei auslaufenden anerkannten Nachweisen aufgenommen: einstellbare Frist, Standard 30 Tage, optionale weitere Stufen, Verlängerungslink und Prüfung auf inzwischen erneuerte Nachweise.
- SMTP-Konfiguration im geschützten Backend, Testmail, verschlüsselte Secrets, dauerhafte Versandwarteschlange, begrenzte Wiederholungen und Audit-Ereignisse spezifiziert. Datenbankentwurf um Mailkonfiguration, Regeln, Erinnerungsaufträge und Outbox erweitert.
- Zielsystem auf Debian 13 im Proxmox-LXC konkretisiert. 2 vCPU, 4 GB RAM, 32 GB SSD und zwei Web-Worker mit separater Ablaufprüfung und Versand als Startwerte vorgeschlagen.
- [Betriebsleitfaden](Betrieb.md) und Skripte für Installationsvorschau, Installation, Dienste, Status und nichtinteraktive GitHub-Updates erstellt. Aufbau und Konsolenabschluss orientieren sich an den lokal vorhandenen NeoFab2-Skripten.
- [Design-Guide](Design-Guide.md), drei verlinkte lokale HTML-Ansichten und vier eingebundene Browser-Screenshots erstellt: Startseite, Teilnehmerportal, Mail-Backend und mobile Startseite. Bezug ist die lokal vorhandene Technik-MakerLab-Homepage.
- README, Projektdokumentation und Roadmap um Funktionen, Betrieb, Design und neue Verlinkungen ergänzt. Projektversion bleibt 0.0.0.
- Geprüft: Shell-Syntax aller Einstiegsskripte; schreibfreie Installationsvorschau; neun lokale Skripttests mit isolierten Fixtures, einschließlich Git-Abweichung, Buildfehler und Stopp bei Migrationsfehler. Es wurde keine echte Installation verändert.
- Geprüft: Browser-Renderings bei 1440 px Desktop und 390 px mobil, Bilder ohne Ladefehler, alle drei mobilen Layouts ohne horizontalen Seitenüberlauf sowie lokale Formularrückmeldung. Keine E-Mail versendet.
- Offene Nachtests: Backend und Runtime-CLI implementieren; danach Erstinstallation, Migration, tatsächliches Update, Wiederherstellung und Worker-/Timerbetrieb im Debian-13-LXC prüfen. SMTP, öffentliche HTTPS-Adresse und Produktivdaten sind noch nicht konfiguriert.

## 1. Dezember 2026 — Version 0.0.0 — Dokumentationsstruktur und Audit-Logging

- Startversion `0.0.0` in [version.py](../version.py) angelegt.
- Englische [README](../README.md) mit vorhandenem Banner, Funktionsübersicht und Links auf die Projektdokumente erstellt.
- [Roadmap](Roadmap.md) mit vorläufigen Zielversionen und diese Timeline mit absteigender Änderungsreihenfolge angelegt.
- Eigenständige [Datenbankdokumentation](Datenbank.md) mit Tabellen, Beziehungen, Konsistenzregeln und Audit-Ereignissen erstellt.
- Protokollierung von Systemaktionen in den Funktionsumfang aufgenommen: unter anderem Benutzer anlegen und löschen, Passwort zurücksetzen, Rollen wechseln, Einweisungen verwalten sowie Zertifikate hochladen und löschen.
- Projektdokumentation um Anforderungen, Rechte und Pilot-Abnahmekriterien für das Audit-Logging ergänzt.
- Offene Prüfungen: Anwendung, Datenbankmigrationen und Laufzeitverhalten sind noch nicht implementiert und deshalb noch nicht praktisch geprüft. Aufbewahrung und Löschung von Audit-Daten sind vor dem Produktivbetrieb festzulegen.

## 1. Dezember 2026 — Version 0.0.0 — Projektumfang abgegrenzt

- Elektrische Türöffnung und Anbindung an Türsteuerungen aus dem Projektumfang einschließlich späterer Erweiterungen ausgeschlossen. Türöffnung und Zutrittsentscheidung bleiben ausschließlich bei der Hochschule.
- Technische Freischaltung der Maschinennutzung als mögliche, separat abzustimmende Erweiterung aufgenommen.
- Kiosk-Anzeigen und Pilot-Abnahmekriterien auf Einweisungs- und Nutzungsstatus ausgerichtet. Die Pilotstation steuert weder Türen noch Maschinen.

## 1. Dezember 2026 — Version 0.0.0 — Ausgangsentwurf

- Vorhandenen Projektentwurf als Ausgangsbasis dokumentiert: Teilnehmerportal, Rollen, digitale und praktische Einweisungen, PDF-Zertifikate, Ablaufansichten und NFC-Statusstation.
- Pilotumfang mit Grundunterweisung, FDM-3D-Druck und CO₂-Laser sowie technischem Vorschlag für Flask, SQLAlchemy, SQLite und Raspberry Pi festgehalten.
- Bestehende Banner- und Logo-Dateien liegen unter `images/` vor.
