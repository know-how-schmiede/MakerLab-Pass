# Roadmap

[README](../README.md) · [Projektdokumentation](MakerLab-Pass_Projektdokumentation.md) · [Timeline](Timeline.md) · [Datenbank](Datenbank.md) · [Betrieb](Betrieb.md) · [Design-Guide](Design-Guide.md)

**Aktuelle Version:** 0.2.0 · **Stand:** 3. Dezember 2026

Die Roadmap beschreibt geplante Arbeit. Version 0.1.0 enthält die erste installierbare Flask-Startseite, SQLAlchemy-Grundmodelle für Personen/Konten/Audit, Alembic-Migrationen, Runtime-CLI, Hash-Lockdatei und ein Setup mit Dienststart. Der Nutzer hat die erfolgreiche Serverinstallation am 2. Dezember 2026 bestätigt; der frühere Screenshot bleibt als damaliger Zwischenstand erhalten. Der Nutzer hat den echten Updatewechsel von 0.1.0 auf 0.1.2 mit aktivem Dienst, Schema 0001 und passender Revision erfolgreich nachgewiesen; Datenerhalt anhand befüllter Testdatensätze bleibt separat zu prüfen. Version 0.1.1 ergänzt das Kiosk-Erstsetup mit der gewählten Chromium-/Openbox-/xrdp-Kombination. Der Nutzer hat den erfolgreichen Setupabschluss im LXC übermittelt und die sichtbare RDP-Anzeige per Aufnahme belegt. Die gezielte Rechtekorrektur am Server ist mit Exit-Code 0 und „Application ready“ bestätigt; Browser-Wiederanlauf mit erneuter RDP-Anzeige ist ebenfalls bestätigt; einzelne Nachweise bleiben im Kiosk-Prüfplan offen. Version 0.2.0 ergänzt die lokal geprüfte Kontoverwaltung samt Mailqueue und der vom Nutzer bestätigten Admin-Domainliste. Ihre LXC-/SMTP-Abnahme ist offen; die weiteren Fachmodule sind noch nicht implementiert. Zielversionen sind vorläufig und haben keine zugesagten Termine. Die zentrale Projektversion steht in [version.py](../version.py). Tatsächliche Änderungen werden in der [Timeline](Timeline.md) mit den neuesten Einträgen zuerst festgehalten.

| Zielversion | Status | Umfang | Abschlusskriterium |
|---|---|---|---|
| 0.0.0 | Vorbereitet | Spezifikation einschließlich Audit-Logging, Ablaufmails und internem Chat, Datenbankentwurf, Roadmap, Timeline, Betriebsleitfaden, Skripte und Designentwürfe mit Screenshots | Ausgangsstand verlinkt; lokale Vorschau und ausgewählte Skriptfehlerpfade geprüft; reale LXC-Abnahme offen |
| 0.1.0 | Erstinstallation und echter Updateweg bestätigt; Datenerhalt mit Testdatensätzen offen | Flask-Startseite, Konto-/Audit-Grundmodelle, Alembic, Runtime-CLI, Hash-Lock und Homeoffice-Setup implementiert; weitere Modelle/Übersetzungsstruktur sowie Datenerhalt mit befüllten Testdatensätzen offen | Anwendung startet; reproduzierbare Hash-Lockdatei, WSGI und Runtime-CLI liegen vor; Erstinstallation, Update auf einen neuen Teststand, Datenerhalt und Neustart im Debian-13-LXC geprüft |
| 0.1.1 | Basisfunktionen im LXC geprüft; einzelne Nachweise offen | Separater Kiosk-LXC mit Chromium, Openbox, dauerhaftem TigerVNC-Bildschirm und Windows-Remotedesktop (xrdp); Erstsetup, Status und Browser-Wiederanlauf sowie Anleitung vorhanden | Browser öffnet nach Containerstart ohne manuellen Programmstart die Test-/Terminal-URL; RDP zeigt denselben Bildschirm; Verbindung zum separaten Server-LXC, Neustart und Browser-Wiederanlauf im LXC geprüft |
| 0.1.2 | Veröffentlicht; Update und Bereitschaft im LXC erfolgreich geprüft | Erstinstallation und Update setzen `REVISION` auf `0644`; gezielte Reparatur und erster Wechsel mit korrigiertem Updater dokumentiert | Serverdienst kann die Revisionskennung lesen; Bereitschaft und Webseite erfolgreich, Versionswechsel mit neuem Updater im LXC geprüft |
| 0.2.0 | Lokal implementiert und geprüft; LXC-/SMTP-Abnahme offen | Registrierung, E-Mail-Bestätigung, Passwort-Reset, Sitzungen, Profile, Rollen, Kontofreischaltung, Organisationen und Studiengänge; von Admins bearbeitbare kommagetrennte Domainliste, initial `hs-pforzheim.de`; frühe Kontomailqueue | Lokale Rechte-, Token-, Migrations-, Audit- und Oberflächenprüfungen erfolgreich; reales Update, SMTP-Zustellung und Nutzerabnahme gemäß [Konten-Prüfplan](Konten-und-Anmeldung.md#prüfplan-und-tatsächlicher-stand) offen |
| 0.3.0 | Geplant | Einweisungen mit Sprachversionen, Pflichtseiten, Lesebestätigung, Test, Praxis und wiederholbaren Nachweisen | Ein vollständiges Pilotmodul funktioniert einschließlich Fortschritt und Audit-Verlauf |
| 0.4.0 | Geplant | PDF-Upload und Prüfung, Löschung und Widerruf, Freigaberegeln, Ablaufansichten, automatische Erinnerungsmails, SMTP-Backend und Outbox | Zertifikatsänderungen aktualisieren Freigaben; Vorwarnfrist ist einstellbar; Testmail, Wiederholung und Unterdrückung überholter Erinnerungen sind geprüft |
| 0.5.0 | Geplant | NFC-Zuordnung und Sperre, Stationszugang, Check-in-/Check-out-API, Anwesenheit mit Kommen-/Gehen-Zeiten und Auslastungsauswertung, Logo-Ruhezustand und eingeschränkter Mitarbeiterzugang am Türterminal | Ankunft und Verlassen werden je Besuch zugeordnet gespeichert; Mehrfachscans, vergessene Abmeldung und Korrekturen geprüft; Auslastung und berechtigte Anwesenheitsabfrage nachvollziehbar; Zertifikatsanzeige, begrenzter Mitarbeiterzugang und Sitzungstrennung geprüft |
| 0.5.1 | Geplant | Interner Textchat zwischen Teilnehmenden und Mitarbeitenden/Admins, Gesprächsliste, aktive Lesebestätigungen und gebündelte Info-Mails mit einstellbarer Ungelesen-Frist | Kommunikation in beide Richtungen, Gesprächsrechte, geräteübergreifender Lesestatus, direkte Vorgangslinks nach Login und Unterdrückung überholter Mail-Hinweise geprüft |
| 0.6.0 | Geplant | Audit-Ansicht mit Filtern; vertiefte Betriebsabnahme auf Basis der frühen Installations-/Updatetests: Skripte, Konsolenübersichten, mehrere Web-Worker und Sicherung/Wiederherstellung | Protokollzugriff geschützt; GitHub-Update ohne Benutzereingriff einschließlich Migration und Bereitschaft geprüft; Fehlerfälle und Wiederherstellung im LXC erprobt |
| 0.9.0 | Geplant | Pilot mit Grundunterweisung, FDM und CO₂-Laser, einer Station und kleiner Testgruppe | Abnahmekriterien der Projektdokumentation sind geprüft; offene Punkte sind festgehalten |
| 1.0.0 | Geplant | Für den vereinbarten Betrieb freigegebener Umfang und Betriebsdokumentation | Hochschule hat Inhalte, Zuständigkeiten und Betrieb abgestimmt; Pilotmängel sind behoben |

Die [Arbeitsanweisung für Codex](Arbeitsanweisung-Codex.md) konkretisiert die folgenden Anforderungen, offenen Entscheidungen und Prüfkriterien für die Umsetzung.

## Früher LXC-Testbetrieb

- Bereits zu Beginn den Server-LXC bereitstellen und dessen Betriebssystem aktualisieren. Sobald der Runtime-Vertrag aus 0.1.0 vorliegt, die Anwendung installieren und den Updateweg mit zwei aufeinanderfolgenden Testständen prüfen. Die bestehende Sperre einer Anwendungsinstallation ohne Backend bleibt bestehen.
- Den Kiosk in 0.1.1 in einem eigenen LXC abbilden. Als sichtbare Anwendung startet Chromium mit Openbox automatisch; die vom Nutzer gewählte Windows-Fernanzeige nutzt xrdp und einen dauerhaften TigerVNC-Bildschirm. Setup und lokaler Nachweis sind im [Kiosk-Prüfplan](Kiosk-Testterminal.md) dokumentiert; die reale LXC-Abnahme bleibt offen. Bis die Terminaloberfläche implementiert ist, zunächst die Statusseite verwenden, danach auf die echte Terminal-URL umstellen.
- Browserstart, Vollbildanzeige, Serververbindung, Neustart und Verbindungsfehler früh im Zusammenspiel beider Container testen. Die festgelegte mTLS-Stationsidentität anschließend auch am Testterminal einsetzen. NFC zunächst mit simulierten Test-UIDs prüfen; reale Reader, Raspberry-Pi-Hardware und Bildschirmbedienung bleiben Teil der späteren Hardwareabnahme.
- Betriebssystem-Updates für beide Container und Anwendungsupdates für den Server getrennt dokumentieren. Die vertiefte Fehler- und Wiederherstellungsabnahme in 0.6.0 ergänzt die frühen Tests.
- Optional den realen USB-NFC-Reader im Kiosk-LXC testen. Anschlussort und Modell zuerst klären; bei Anschluss am Proxmox-Host gezielte Gerätefreigabe prüfen, bei Anschluss am entfernten PC einen gesonderten Lesedienst beziehungsweise eine Netzwerkweiterleitung entwerfen. USB-Zugriff ist nicht allein durch die Fernanzeige eingerichtet. Details und Nachtests stehen im [Betriebsleitfaden](Betrieb.md#usb-nfc-reader-am-testterminal).

## Anwesenheit und Auslastung

- Studierende melden sich beim Eintreten am Terminal an und beim Beenden ihrer Arbeiten beziehungsweise Verlassen wieder ab. Pro Besuch werden Person, Station, Kommen-Zeit und Gehen-Zeit gespeichert; mehrere Besuche pro Tag sind möglich. Die Anwesenheitsabmeldung ist von der Abmeldung einer Browser-/Mitarbeitersitzung getrennt.
- Aus den Besuchsintervallen werden aktuelle Anwesenheit, Besuchszahlen, Aufenthaltsdauer und zeitlicher Verlauf der Auslastung ermittelt. Personenbezogene Anwesenheitsnachweise sollen für die Klärung eines möglichen Versicherungsfalls durch berechtigte Mitarbeitende abrufbar sein; eine Anerkennung durch einen Versicherer wird damit nicht zugesagt.
- Ankunft und Verlassen müssen eindeutig bestätigt werden. Wiederholte Scans dürfen keine versehentliche Abmeldung oder doppelten Besuche erzeugen. Konkrete Terminalbedienung und NFC-Zuordnung zu Kommen/Gehen vor der Umsetzung festlegen.
- Vergessene Abmeldungen bleiben als unvollständige Besuche erkennbar. Nachträge und Korrekturen benötigen berechtigte Mitarbeitende, Begründung und Änderungsverlauf; keine erfundene Gehen-Zeit. Unvollständige Intervalle in Auswertungen gesondert kennzeichnen.
- Vor dem Pilot mit echten Anwesenheitsdaten Zugriffsrechte, Zweck, Aufbewahrung, Löschung und benötigte Auswertungen beziehungsweise Exporte mit der Hochschule abstimmen. Personenlisten gehören nicht auf die öffentliche Kioskanzeige. Diese Besuchsdokumentation ist ein eigener fachlicher Datenbestand neben dem Audit-Log und einer gegebenenfalls später beschlossenen Historie sämtlicher NFC-Scans.

## Abhängigkeiten und offene Festlegungen

- Vor der Umsetzung der Einweisungen: Abschlussbedingungen, praktische Anteile, Nutzungsmodi und Wiederholungsfristen mit der Hochschule festlegen.
- Vor dem NFC-Pilot: Reader, Tags und Schlüsselanhänger gemäß [Hardwareliste und Prüfplan](Betrieb.md#hardware-nfc-reader-und-tags) gemeinsam erproben sowie Ausgabe und Sperre organisatorisch zuordnen. Bisherige Reader-Option ACS ACR1252U und verlinktes NTAG215-Produkt `B0CSW9R7P7` beschrieben; gesammelte Amazon-Kurzlinks noch zuordnen und Tag-Bauform/Abmessungen sowie Reader-Anschlussvariante bestätigen.
- Weiteren Reader-Kandidaten `B0H8CRTRMV` vor der Auswahl prüfen: Hersteller/Modell, kontaktloses NFC, Funkstandards, lokale UID-Auslesung und Terminal-Betriebssystem. Der Nutzerlink ist aufgenommen; konkrete technische Eigenschaften und Gleichwertigkeit zum ACR1252U sind noch nicht belegt.
- Bei Verwendung der zusätzlich verlinkten Aluminiumkarten `B0HGPYQF99`: Produktdaten und Laserbeschriftbarkeit prüfen; integriertes NFC ist nicht belegt. Als separaten Anti-Metall-Tag den Eltichorix-Kandidaten `B0HKVJ41SZ` aufnehmen; Chiptyp, Funkstandard, UID-Eigenschaften und Abmessungen feststellen sowie Reader-Kompatibilität, Befestigung und zuverlässiges Lesen im fertigen Aufbau nachweisen.
- Vor dem Terminal-Pilot: konkretes Terminalgerät, Mitarbeiter-Anmeldemethode nach NFC-Scan, Anzeigedauer, Inaktivitätslimit, weitere Scans während einer Mitarbeitersitzung und Umfang der Zertifikatsbestätigung festlegen. Vollständigen Admin-Zugang am Arbeitsplatz und serverseitig begrenzten Terminalzugang auch bei direkten URL-/API-Aufrufen und Admin-Konten getrennt prüfen.
- Festgelegte Terminal-Geräteerkennung über ein eigenes Client-Zertifikat je Station mit mTLS umsetzen. Zertifikatsausgabe/-erneuerung/-sperre, Kioskbrowser und Lesedienst sowie vertrauenswürdige Proxyidentität entwerfen. Abweisung ungültiger Geräte auch bei bestehenden Sitzungen und Sperre des Arbeitsplatz-Admin-Zugangs vom Terminal ohne Zertifikat prüfen. Eine feste IP bleibt optional für ergänzende Netzregeln; kein Ersatz oder Rückfall auf IP-Freigabe.
- Vor dem Produktivbetrieb: Pflichtfelder, Aufbewahrung und Löschung von Profilen, PDFs, Nachweisen und Audit-Daten sowie Zugriffsrechte auf das Protokoll festlegen.
- Vor echten Ablaufmails: Hochschul-SMTP, erlaubten Absender, HTTPS-Adresse, Vorwarnstufen und Versandzeit festlegen; Testmail prüfen.
- Vor dem Chat-Pilot: Ansprechpersonen, Ungelesen-Frist (Vorschlag 60 Minuten) und Aufbewahrung der Gesprächs-/Lesedaten festlegen. Chat-Infomails verwenden die SMTP-/Outbox-Grundlage aus 0.4.0 und sind für beide Kommunikationsrichtungen vorgesehen.
- Vor automatischen Produktionsupdates: stabilen GitHub-Branch mit Release-Prüfungen, Sicherungsziel und Fehlerüberwachung festlegen; mindestens 2 vCPU / 4 GB RAM / 32 GB SSD als Pilotvorschlag messen und anpassen.
- Die reale Oberfläche nach dem [Design-Guide](Design-Guide.md) aufbauen und mit echten Formular-, Fehler- und Berechtigungszuständen prüfen.
- Anwesenheit mit Kommen-/Gehen-Zeiten ist in 0.5.0 eingeplant; offen bleiben die beschriebenen Bedien-, Berechtigungs- und Aufbewahrungsregeln. Eine vollständige Historie sämtlicher NFC-Scans und individuelle Tätigkeitssperren bleiben gesonderte offene Entscheidungen. Das Audit-Log für Systemaktionen ist bereits Teil des geplanten Funktionsumfangs.

## Mögliche spätere Erweiterungen

- Freiwilliges Studierenden-Dashboard mit aktueller Anwesenheit, Monats-Challenge und Erfahrungsrängen gemäß dem folgenden Entwurf. Aufbauend auf den Besuchsdaten aus 0.5.0; noch ohne zugesagte Zielversion.
- Deutsche Oberfläche und weitere Sprachfassungen der Einweisungen.
- Technische Freischaltung der Maschinennutzung auf Grundlage gültiger Nachweise. Umfang, Authentifizierung, maschinenspezifische Anbindung, Aufsicht und Fehlerverhalten sind vorab mit der Hochschule zu vereinbaren.

### Entwurf: Studierenden-Dashboard, Challenge und Erfahrungsränge

- Öffentliche Anwesenheitsanzeige, Monats-Challenge und Erfahrungsränge berücksichtigen ausschließlich Studierende. Mitarbeitende werden dort nicht angezeigt; ihre Anwesenheitsstunden fließen nicht in die Wertung ein. Die Zuordnung bei gleichzeitigem Studierenden- und Mitarbeiterstatus sowie bei Statuswechseln ist vor der Umsetzung festzulegen.
- Das Dashboard ist eine eigene Übersichtsseite; die vereinbarte reine Logoanzeige des NFC-Terminals im Ruhezustand bleibt bestehen. Zugang und Publikum des Dashboards sind noch festzulegen.
- Im Profil separate, standardmäßig ausgeschaltete Freigaben für aktuelle Anwesenheit, Monats-Challenge und öffentliche Ranganzeige vorsehen. Vorname oder Alias sind wählbar; ohne Freigabe keine individuelle Anzeige. Ein Alias wird nicht als vollständige Anonymisierung behandelt. Deaktivierung entfernt die jeweilige öffentliche Anzeige; geschützte Besuchsdokumentation und deren Regeln bleiben getrennt. Datenschutzkonzept und Freigabetexte vor Einführung mit der Hochschule prüfen.
- Die Monats-Challenge vergleicht die anrechenbaren Stunden im jeweiligen Kalendermonat. Der Erfahrungsrang wächst dagegen mit der insgesamt anrechenbaren Anwesenheitszeit seit einem noch festzulegenden Startpunkt und wird nicht monatlich zurückgesetzt. Rang, optionaler Fortschrittsbalken und verbleibende Zeit bis zur nächsten Stufe können im persönlichen Portal und bei Freigabe im Dashboard erscheinen.
- Nur abgeschlossene oder nachvollziehbar korrigierte Besuche anrechnen; offene Besuche und vergessene Abmeldungen erzeugen keine unbegrenzten Stunden. Korrekturen müssen Monatswertung und Rang neu berechnen. Zeiten über Monatsgrenzen dem jeweiligen Monat zuordnen. Zeitzone, Wertungsbeginn, Rundung, Gleichstände und Umgang mit Statuswechseln noch festlegen.
- Rangnamen und Schwellen sind Vorschläge zur Diskussion, keine freigegebenen Regeln:

| Vorgeschlagener Rang | Insgesamt anrechenbare Anwesenheitszeit |
|---|---|
| Rookie | ab 0 Stunden |
| Explorer | ab 10 Stunden |
| Maker | ab 50 Stunden |
| Veteran | ab 150 Stunden |
| Senior Maker | ab 300 Stunden |

Der Rang beschreibt ausschließlich erfasste Anwesenheitszeit. Er bewertet keine Fachkompetenz und verleiht keine Einweisung, Maschinenfreigabe, Verwaltungsrolle oder sonstigen Berechtigungen. Die Bezeichnung im Dashboard soll dies als „Anwesenheitslevel“ kenntlich machen.

Vor einer Umsetzung prüfen: Ausschluss von Mitarbeitenden, getrennte Freigaben und deren Deaktivierung, Schutz nicht freigegebener Namen auch in API-Antworten, Monatswechsel, doppelte Scans, offene Besuche, Korrekturen und Ranggrenzen. Die Abstimmung mit der Hochschule sowie die Auswahl von Rangnamen und Schwellen bleiben offen.

Türöffnung und Gebäude- beziehungsweise Raumzutritt bleiben ausschließlich in der Hoheit der Hochschule. Eine Türsteuerung ist auch als Erweiterung ausgeschlossen.
