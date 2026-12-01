# Roadmap

[README](../README.md) · [Projektdokumentation](MakerLab-Pass_Projektdokumentation.md) · [Timeline](Timeline.md) · [Datenbank](Datenbank.md) · [Betrieb](Betrieb.md) · [Design-Guide](Design-Guide.md)

**Aktuelle Version:** 0.0.0 · **Stand:** 1. Dezember 2026

Die Roadmap beschreibt geplante Arbeit. In 0.0.0 liegen die Dokumentation, lokale HTML-Designentwürfe mit Screenshots und vorbereitete Betriebsskripte vor; das Fach-Backend ist noch nicht implementiert. Die echte Installation ist bis zum fertigen Runtime-Vertrag gesperrt. Zielversionen sind vorläufig und haben keine zugesagten Termine. Die zentrale Projektversion steht in [version.py](../version.py). Tatsächliche Änderungen werden in der [Timeline](Timeline.md) mit den neuesten Einträgen zuerst festgehalten.

| Zielversion | Status | Umfang | Abschlusskriterium |
|---|---|---|---|
| 0.0.0 | Vorbereitet | Spezifikation einschließlich Audit-Logging, Ablaufmails und internem Chat, Datenbankentwurf, Roadmap, Timeline, Betriebsleitfaden, Skripte und Designentwürfe mit Screenshots | Ausgangsstand verlinkt; lokale Vorschau und ausgewählte Skriptfehlerpfade geprüft; reale LXC-Abnahme offen |
| 0.1.0 | Geplant | Flask-Projektgerüst, SQLAlchemy-Modelle, Migrationen, englische Übersetzungsschlüssel, Audit-Grundgerüst und Runtime-Vertrag für die Skripte | Anwendung startet; reproduzierbare Hash-Lockdatei, WSGI und Runtime-CLI liegen vor; Installation im Debian-13-LXC geprüft |
| 0.2.0 | Geplant | Registrierung, E-Mail-Bestätigung, Passwort-Reset, Sitzungen, Rollen, Kontofreischaltung, Organisationen und Studiengänge | Rollen- und Datensatzrechte greifen; Kontoaktionen einschließlich Rollenwechsel und Löschung werden protokolliert |
| 0.3.0 | Geplant | Einweisungen mit Sprachversionen, Pflichtseiten, Lesebestätigung, Test, Praxis und wiederholbaren Nachweisen | Ein vollständiges Pilotmodul funktioniert einschließlich Fortschritt und Audit-Verlauf |
| 0.4.0 | Geplant | PDF-Upload und Prüfung, Löschung und Widerruf, Freigaberegeln, Ablaufansichten, automatische Erinnerungsmails, SMTP-Backend und Outbox | Zertifikatsänderungen aktualisieren Freigaben; Vorwarnfrist ist einstellbar; Testmail, Wiederholung und Unterdrückung überholter Erinnerungen sind geprüft |
| 0.5.0 | Geplant | NFC-Zuordnung und Sperre, Stationszugang, Check-in-API, Logo-Ruhezustand und eingeschränkter Mitarbeiterzugang am Türterminal | Scans zeigen Zertifikatszustände korrekt; optionale Mitarbeiteranmeldung erlaubt nur Suche, Zertifikatsansicht und -bestätigung; serverseitige Trennung vom vollständigen Arbeitsplatz-Zugang und Sitzungsende geprüft |
| 0.5.1 | Geplant | Interner Textchat zwischen Teilnehmenden und Mitarbeitenden/Admins, Gesprächsliste, aktive Lesebestätigungen und gebündelte Info-Mails mit einstellbarer Ungelesen-Frist | Kommunikation in beide Richtungen, Gesprächsrechte, geräteübergreifender Lesestatus, direkte Vorgangslinks nach Login und Unterdrückung überholter Mail-Hinweise geprüft |
| 0.6.0 | Geplant | Audit-Ansicht mit Filtern; Abnahme von Installations-, Service- und Updateskripten, Konsolenübersichten, mehreren Web-Workern und Sicherung/Wiederherstellung | Protokollzugriff geschützt; GitHub-Update ohne Benutzereingriff einschließlich Migration und Bereitschaft geprüft; Fehlerfälle und Wiederherstellung im LXC erprobt |
| 0.9.0 | Geplant | Pilot mit Grundunterweisung, FDM und CO₂-Laser, einer Station und kleiner Testgruppe | Abnahmekriterien der Projektdokumentation sind geprüft; offene Punkte sind festgehalten |
| 1.0.0 | Geplant | Für den vereinbarten Betrieb freigegebener Umfang und Betriebsdokumentation | Hochschule hat Inhalte, Zuständigkeiten und Betrieb abgestimmt; Pilotmängel sind behoben |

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
- Eine Check-in-Historie und individuelle Tätigkeitssperren sind gesonderte offene Entscheidungen. Das Audit-Log für Systemaktionen ist bereits Teil des geplanten Funktionsumfangs.

## Mögliche spätere Erweiterungen

- Deutsche Oberfläche und weitere Sprachfassungen der Einweisungen.
- Technische Freischaltung der Maschinennutzung auf Grundlage gültiger Nachweise. Umfang, Authentifizierung, maschinenspezifische Anbindung, Aufsicht und Fehlerverhalten sind vorab mit der Hochschule zu vereinbaren.

Türöffnung und Gebäude- beziehungsweise Raumzutritt bleiben ausschließlich in der Hoheit der Hochschule. Eine Türsteuerung ist auch als Erweiterung ausgeschlossen.
