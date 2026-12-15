# Datenbankentwurf

[README](../README.md) · [Projektdokumentation](MakerLab-Pass_Projektdokumentation.md) · [Roadmap](Roadmap.md) · [Timeline](Timeline.md) · [Betrieb](Betrieb.md) · [Design-Guide](Design-Guide.md)

**Version:** 0.6.16 · **Stand:** 15. Dezember 2026 · **Status:** Konten, Training, Zertifikate, Terminal, Besuche, Chat, Profildaten, Aktivitätsprotokolle und Einweisungstermine mit Teilnehmergrenzen bis Schema 0026 implementiert

## Schema 0026: Teilnehmergrenze für Einweisungstermine

Additive Migration 0026 ergänzt instruction_appointments.max_participants als optionale Ganzzahl mit CHECK auf NULL oder 1–9999. NULL erhält das frühere unbegrenzte Verhalten existierender Termine; keine Änderung ihrer Buchungen oder Protokollverweise. Neue Anlagen und Änderungen über das Formular verlangen einen konkreten ganzzahligen Grenzwert. Eine Bearbeitung unterhalb der vorhandenen Buchungszahl wird vollständig abgewiesen, bevor Terminwerte verändert werden.

Die bereits vor dem Lesen serialisierte BEGIN-IMMEDIATE-Portaltransaktion umfasst Revisionsprüfung, Lesen der aktuellen Buchungen, Prüfung der Grenze, Buchungsanlage und Audit. Dadurch können parallele Web-Worker den letzten Platz nicht doppelt vergeben. Stornierungen prüfen dieselbe Revision, erlauben den eigenen Austrag auch bei voller Belegung und geben einen Platz frei. create/update-Audits enthalten den numerischen Grenzwert; die Dateilog-Positivliste erlaubt max_participants. Keine Namen oder Formulartexte ergänzen.

Befüllte Migration 0025 → 0026, Wiederholung, Fremdschlüssel, Datenbankgrenze und portabler Sicherungs-/Rücksicherungsweg einschließlich Teilnehmergrenze lokal geprüft. Quelle und Ziel eines portablen Imports müssen denselben Schemastand haben; alte Sicherungen zunächst in passender isolierter Version wiederherstellen und regulär migrieren. [Fachablauf und Prüfplan](Einweisungen.md#maximale-teilnehmerzahl-ab-0614).

## Schema 0025: persönliche Einweisungstermine

Migration 0025 ergänzt instruction_appointments und instruction_bookings ohne Änderung vorhandener Fachdaten. Ein Termin verweist auf eine TrainingVersion und speichert UTC-Start, Dauer, Ort, Erstellerkonto/-name, Status scheduled/completed/cancelled, Revision, unveränderliche Checklistenquelle samt Hash, gemeinsamen Entwurf sowie Durchführungszeit/-konto. Die Buchung verweist auf Person und genau einen Online-Durchlauf oder ein externes Zertifikat; UNIQUE(appointment_id, person_id), Anwesenheit pending/present/absent und optionaler TrainingPractice-Verweis. Fremdschlüssel erhalten Historie; Ersteller-/Durchführerkonten verwenden bei Löschung SET NULL. Keine Löschung abgesagter oder abgeschlossener Termine über die Oberfläche.

Portaltransaktionen werden vor dem Lesen mit BEGIN IMMEDIATE serialisiert. Terminrevision schützt auch Buchungen und Änderungen der Teilnehmerliste; ein zusätzlicher Hash über individuelle Protokoll-IDs/Revisionen verhindert Überschreiben paralleler Einzelbearbeitungen. Alle ausgewählten Personen werden vor Gruppenänderungen validiert, Anwesenheit/Protokolle/Audit gemeinsam atomar geschrieben. Ein finaler Nachweis entsteht erst durch die weiterhin erforderliche eigene Teilnehmerbestätigung. Gruppenentwürfe erzeugen keine Einzelprotokolle und keine Nachweise. Nicht ausgewählte Buchungen erhalten beim Abschluss absent und keinen Protokollverweis. Gruppennotizen werden nicht ins Dateilog übernommen. Neue Ereignisse appointment.created/updated/cancelled/booked/unbooked/draft_saved/conducted sind zentral auswählbar.

Migration aus befülltem 0024, Wiederholung, Fremdschlüssel und portabler Sicherungs-/Rücksicherungsweg mit neuen Buchungen/Protokollen lokal geprüft. Reguläres Update mit Sicherung erforderlich; keine neue Bibliothek. [Fachablauf und Prüfplan](Einweisungen.md#persönliche-einweisungstermine-ab-0612).

## Portable Sicherung 0.6.10, Schema weiterhin 0024

Keine neue Migration oder Tabelle. Der Export verwendet die SQLite-Backup-API einschließlich bestätigter WAL-Daten und liefert Datenbank plus Manifest/Prüfsummen als ZIP. Uploads, PDFs, Bilder, Zertifikate, Checklisten, Protokolle und Nachweise liegen bereits in der Datenbank. Die separate Dateilog-Warteschlange und der Exportstatus werden aus dem Snapshot entfernt, Dateilogdateien nicht aufgenommen; Datenbank-Audithistorie bleibt enthalten.

Import prüft Revision, bekannte Tabellen-/Spaltenstruktur, Index-/Objektstruktur, Integrität, Fremdschlüssel, JSON-Einstellungen, Berechtigungsmatrix und mindestens einen aktiven eingerichteten System-Admin. Nur Werte werden in das bekannte Zielschema kopiert; hochgeladenes DDL wird nicht ausgeführt. Eine unmittelbare SQLite-Transaktion mit zurückgestellten Fremdschlüsseln umfasst Löschen, Einfügen, Wiederherstellen der Nie-wiederverwenden-Zähler, Schlüsselumhüllung, Sicherheitsbereinigung und Importaudit. Keine Umbenennung/Ersetzung der laufenden SQLite-Datei; parallele Prozesse behalten dieselbe Datenbank. Dateilogzähler fallen nicht unter den bisherigen Zielstand zurück. Jeder Fehler vor Commit rollt den Datenersatz zurück.

Das neue interne SystemSetting portable_data_key hält nach einem Umzug den weiterverwendeten Datenkey verschlüsselt unter dem lokalen Anwendungsschlüssel. Ohne Eintrag gilt die bisherige Schlüsselableitung. Dadurch bleiben NFC-UID-Hashes und verschlüsselte SMTP-/Outboxdaten zwischen Installationen verwendbar, ohne die lokale Serverkonfiguration oder Cookie-Signierung zu ersetzen. Der portable Export enthält das benötigte Wiederherstellungsmaterial und ist entsprechend vertraulich. Sitzungen, Anmelde-/Resetlinks und laufende Scans werden nicht reaktiviert; wartende Mailzustellungen werden abgebrochen, SMTP deaktiviert. [Umfang, Verfahren und Prüfplan](Datensicherung.md).

## Oberflächenupdate 0.6.9, Schema unverändert 0024

Keine neue Tabelle, Migration oder gespeicherte Klapppräferenz. Nachrichtenhinweise verwenden die vorhandenen berechtigten Ungelesenzähler und erzeugen beim Übersichtaufruf keine Lesebestätigung. Termin-/Einladungsdaten werden noch nicht angelegt; der geschlossene Hinweis beschreibt eine spätere Funktion. Filterparameter, Datensatzaktionen und der begrenzte System-Admin-Selbsttest bleiben fachlich unverändert. [Prüfung und Bedienung](Oberflaechenpruefung.md#lokale-prüfung-069-kompaktere-oberfläche).

## Persönliche Einweisungsaufgaben 0.6.8, Schema unverändert 0024

Die neue Aufgabenübersicht ist eine lesende Sicht auf vorhandene Zuweisungen, Durchläufe, aktuelle Sprachfassungen, persönliche Protokolle und anerkannte externe Zertifikate. Es gibt keine zusätzliche Aufgabentabelle oder automatische Zuweisung beim Seitenaufruf. Auch das Abrufen von Zähler oder Nullzustand erzeugt weder Durchläufe noch Fach-Audits. Vergangene Durchläufe/Nachweise und anerkannte Zertifikate verhindern doppelte unbegonnene Zuweisungsaufgaben; bewusst neu begonnene Durchläufe behalten die normale persönliche Bestätigungslogik. Aufgaben und Anzahlen werden pro Anfrage gemeinsam und unter denselben Kontoleserechten ermittelt. Schema und bestehende Datensätze bleiben unverändert. [Bedienung und Prüfplan](Einweisungen.md#persönliche-einweisungen-auffinden-ab-068).

## Aktivitätsprotokolle 0.6.7, Schema 0024

`activity_log_entries` ist die dauerhafte Datei-Exportwarteschlange mit `id` (SQLite AUTOINCREMENT, keine Wiederverwendung nach Export), UTC-`day` mit Index und einem bereits gefilterten JSON-Payload. Ein zentraler ORM-Hook erzeugt den Auftrag beim Einfügen eines `AuditEvent` in derselben Fachtransaktion; auch Savepoints, CLI und Hintergrundworker sind abgedeckt. Auswahl und Metadaten werden zu diesem Zeitpunkt festgehalten. Historische Audits bleiben ohne nachträglichen Export erhalten. Nach synchronisiertem Dateischreiben entfernt der Worker bestätigte Aufträge; die `log_id` im Dateiende ermöglicht Wiederholung ohne doppelte Zeilen. Alte Aufträge außerhalb der Aufbewahrung verfallen, damit gelöschte Dateien nicht neu entstehen.

`system_settings.activity_log_settings` enthält Revision, Aufbewahrungstage, ausgewählte Aktionscodes und Schalter für noch unbekannte Aktionen; ohne gespeicherte Einstellung gelten 30 Tage und breiter Umfang. `activity_log_status` hält letzten erfolgreichen Lauf und Fehlerklasse. `logs.settings_changed` dokumentiert Konfigurationsänderungen unabhängig von der Auswahl. Die bestehende Tabelle `audit_events` wird weder gefiltert noch durch diese Dateiaufbewahrung bereinigt; sie bleibt der separate transaktionssichere Auditbestand. Keine Konten-/Nachweisdaten oder vorherigen Einstellungen migrieren/umschreiben. [Betrieb und Prüfplan](Protokollierung.md).

## Getrennte Archivierung und Wiederaktivierung 0.6.6

Schema bleibt 0023. `trainings.status` ist die übergeordnete Modulsperre; `training_versions.status` bleibt der eigene Status einer Sprach-/Versionsfassung. Ganze Modularchivierung und Wiederaktivierung ändern keinen einzelnen Versionsstatus und keinen persönlichen Nachweis. Die Wiederaktivierung behält den letzten `trainings.archive_reason`; der neue Wiederaktivierungsgrund steht im Auditereignis `training.reactivated`, eine Modularchivierung unter `training.archived`. Bestehende auditierte Geschichte wird nicht neu geschrieben.

Beide Modulaktionen erhöhen `settings_revision` und verlangen ein aktuelles Formular mit zusätzlichem SHA-256-Abgleich des angezeigten Versionsbestands aus Modul-ID sowie Versions-IDs, Bearbeitungsrevisionen und Status. Das verhindert eine Bestätigung anhand einer inzwischen veränderten Versionsübersicht. Domänenänderung und Audit bleiben in derselben serialisierten Transaktion; Scheitern des Audits hebt keine Sperre auf. Einzelversionen bleiben bei archiviertem Gesamtmodul schreibgeschützt. [Bedienung und Prüfplan](Einweisungen.md#version-oder-ganzes-modul-archivieren-ab-066).

## Persönliche Einweisungsprotokolle 0.6.5, Schema 0023

`training_versions.practice_workflow` kennzeichnet den neuen zweistufigen Ablauf. Migration 0023 setzt vorhandene Entwürfe darauf; bereits veröffentlichte und archivierte Fassungen bleiben bei ihren historischen Regeln. Neu erstellte/kopierte Fassungen aktivieren den neuen Ablauf. Die Veröffentlichung verlangt bei erforderlicher persönlicher Einweisung eine Checkliste. Ein zusätzlicher Teamfreigabeschritt wird für diesen Ablauf nicht verlangt.

`training_checklists` bindet genau eine Markdown-Quelle samt Dateiname, SHA-256, hochladendem Konto und Zeitpunkt an die Einweisungsversion. Nur unbenutzte aktive Entwürfe erlauben Upload/Ersatz. Quelle wird als beschränkte UTF-8-Textstruktur mit Kategorien und Checkpunkten gelesen; kein HTML gerendert. Neue Sprach-/Versionskopien erhalten eine eigene Kopie. Die Verantwortung für Dateiinhalt und Freigabe liegt beim Modulersteller.

`training_practices` bindet ein Protokoll entweder an eine `training_attempts`-Teilnahme oder an einen externen Nachweis in `certificates`, niemals an beide. Je Quelle und `round_number` gilt Eindeutigkeit. Enthalten sind feste Checklistentextaufnahme/Prüfsumme, abgehakte Positionskennungen, bis zu 4000 Zeichen sichtbare Anmerkungen, letzte Bearbeitung, dokumentierender Mitarbeiter und Zeitpunkt sowie Teilnehmername/-zeitpunkt. Entwürfe verwenden `edit_revision` gegen veraltete Formulare. Korrekturen vor Teilnehmerabschluss erzeugen eine neue Runde mit Pflichtgrund und erhalten die frühere Mitarbeiterbestätigung unverändert. Alte Bestätigungsformulare passen nicht auf die neue Runde.

Nur die letzte Runde mit beiden Bestätigungen erfüllt die neue Praxisbedingung. Die Teilnehmeraktion gehört zum eigenen Konto und verlangt den zum Profil passenden Namen sowie eine ausdrückliche Erklärung. Portal/Terminal-Einzelklickaktionen und direkte Präsenznachweise dürfen den Ablauf neuer Pflichtfassungen nicht umgehen. Externe Nachweise mit zusätzlicher Praxis verwenden denselben Protokolltyp; ihre geprüften Gültigkeitsdaten bleiben erhalten. Ein bisher gültiger anderer Nachweis bleibt unabhängig wirksam.

Protokolländerung, Abschluss und Audit teilen die serialisierte SQLite-Transaktion. Doppelte/parallele Abgaben erstellen höchstens einen Nachweis; Auditfehler rollen die fachlichen Änderungen zurück. Anmerkungen und Checklisten stehen in den Fachtabellen, das Audit speichert Referenzen und Ereignisse. Nach Abschluss schreibgeschützt; für eine fachliche Korrektur bestehenden Nachweis begründet widerrufen und erneut durchführen. Die normale Datensicherung umfasst Quellen und Protokolle. [Bedienung und Prüfplan](Einweisungen.md#persönliche-einweisung-mit-markdown-checkliste-ab-065).

## Erstpasswort-Hinweis 0.6.4, Schema unverändert 0022

Stations-Scanantwort ergänzt den kurzlebigen Zustand notice mit Code initial_password_change_required, ohne Identität/Einweisungen. Nur bestehende aktive Karte und aktives eingerichtetes Konto mit must_change_password; keine Änderung an Kontofreigaben, Sitzungen oder Nachweisen. Gemeinsame Anzeige löscht den Hinweis nach drei Sekunden ohne Erneuerung. Keine neue Tabelle, Migration oder Berechtigung.

## Kartenlöschung 0.6.4 / Schema 0022

`nfc_tags` erhält SQLite AUTOINCREMENT ohne Änderung vorhandener Kartennummern, Prüfsummen oder Fremdverweise. Neue Zuordnungen verwenden gelöschte Nummern auch nach leerer Tabelle nicht wieder. Migration 0021 → 0022 mit befüllten Sitzungs-/Scan-/Besuchsreferenzen und wiederholtem Aufruf prüfen.

Bestätigtes Löschen mit nfc.delete entfernt die Tag-Zeile und ihren HMAC-Prüfwert. Terminal-Sitzungen löschen, aktuelle Scans auf tag_id=NULL/Frist 0 setzen; zugehörige gespeicherte Aufnahmeverweise lösen und betroffene offene Vorschauen abbrechen/UID-Prüfwerte und -Chiffrate entfernen. Besuche und Einweisungen haben keine Löschkaskade an der Karte und bleiben erhalten. Audit nfc.deleted speichert interne Nummer und Aktivstatus, keine UID/Prüfsumme. Änderung und Audit in einer Transaktion.

## Ablösung der alten Readerkopplung 0.6.4 / Schema 0021

Migration 0021 entfernt ausschließlich `nfc_enrollments` ohne Stations-/Sitzungsbindung sowie `nfc_reader_links` und die alte `link_id`-Spalte. Übrige Scanaufträge müssen eine Station und Portalsitzung besitzen. Der eindeutige offene Stationsauftrag und Löschkaskaden bleiben erhalten. Konten, Karten, Besuche, gespeicherte Auditdaten, Anzeige-/Aufnahmeschlüssel und gültige Stationsvorschauen werden nicht geändert. Befüllte Migration 0020 → 0021 prüft diese Spaltenwerte einschließlich verschlüsselter Stationsvorschau und beseitigt nachweislich alte Kopplung/Vorschau. Wiederholung und Fremdschlüssel prüfen. Rollback über bestehende Sicherung; keine Rekonstruktion entfernter kurzlebiger Kopplungen.

## Dauerhafte Erfassungsstationen 0.6.3 / Schema 0020

`enrollment_credentials`: eigene Stations-ID als Primär-/Fremdschlüssel, eindeutiger SHA-256-Schlüsselprüfwert, Ausgabe-/Ablaufzeit, letzte Bereitschaftsmeldung und Readerbereitschaft. Ausgabe 90 Tage gültig; Widerruf/Rotation betreffen ausschließlich Aufnahmezugang, nicht den vorhandenen Kiosk-Anzeigeschlüssel.

`nfc_enrollments`: bisheriger `link_id` wird optional; neue optionale `station_id` und `session_digest` mit Löschkaskade an Station bzw. ursprüngliche Portalsitzung. Alte Readeraufträge behalten ihren Link. Neue Stationsaufträge sind an Station und Portalsitzung gebunden, nicht an eine dauerhafte Anmeldung am Stations-PC. Partieller eindeutiger Index erlaubt je Station höchstens einen Auftrag in pending/captured. Bestehendes `BEGIN IMMEDIATE` serialisiert Auswahl, Reservierung, Aufnahme und Speichern zwischen Webworkern; der Index sichert die offene Reservierung zusätzlich.

Frist maximal 60 Sekunden einschließlich Vorschau, keine Verlängerung durch Polling. Authentifizierung/Sichtbereich/Matrixrechte der ursprünglichen Person und Stationsbereitschaft werden erneut geprüft. Bei Ablauf, mehr als 10 Sekunden ohne Bereitschaft, Readerfehler, Rechteverlust oder Widerruf wird der Auftrag beendet und die verschlüsselte UID beim nächsten Zugriff entfernt. Logout löscht über die Sitzungskaskade. Keine UID oder Schlüssel in Audit, URLs oder Konfigurations-JSON; dauerhaft bleibt nur der vorhandene HMAC-Kartenprüfwert. Keine neue Serverbibliothek, keine Änderung bestehender Karten oder Besuche. Befüllte Migration 0019 → 0020 und Wiederholung in synthetischen Testdaten prüfen.

## Erweiterung 0.5.22: Leseschlüssel der Terminalanzeige, Schema 0019

Migration 0019 ergänzt `kiosk_credentials` mit `station_id` als Primär-/Fremdschlüssel auf stations, eindeutigem SHA-256-Prüfwert des 32-Byte-Zufallsschlüssels, Erzeugungszeit, Ablauf und letztem Kontakt. Ein Schlüssel je Station; Ausgabe nur beim ausdrücklichen Erzeugen, 90 Tage gültig. Ersetzen, Sperren, Stationssperre, Ablauf und Abschalten/Ändern des HTTP-Testmodus verhindern weitere Nutzung. Änderung des HTTP-Testschalters entfernt Anzeigeschlüssel neben flüchtigen Verwaltungskopplungen. Nur stations.manage mit CSRF und aktueller Stationsrevision darf ausgeben/sperren; Änderung und Audit atomar.

Eng begrenzte HTTP-Test-API prüft explizite Freigabe, privaten Homeoffice-Modus, Bearer, aktive Station, Ablauf und aktuelle Karten-/Kontofreigabe. Antwort ausschließlich Zustand und Name mit kurzer Frist, keine UID, E-Mail, Kontonummer, Nachweise oder Verwaltungsrechte. Keine Portal-Anmeldung oder Anwesenheitsbuchung mit diesem Schlüssel. Abfragen erzeugen weder TerminalScan noch Visit und speichern keine UID-/Namenshistorie. Die lokale Anzeige kontrolliert die physische Kartenpräsenz, verwirft verspätete Antworten und entfernt Namen nach ausbleibender Erneuerung. Bestehende Daten und mTLS-Terminalmodelle bleiben erhalten.

## Erweiterung 0.5.21: Readerkopplung und Zuordnungsauftrag, Schema 0018

HTTP-Korrektur zu 0.5.21: vorhandene `system_settings`-Tabelle unter `nfc_reader_http_test` mit JSON-Revision und Bool `enabled` verwenden. Fehlender Wert bedeutet ausgeschaltet. Keine neue Migration. Ändern nur mit `settings.system`, CSRF und aktueller Revision; Einstellung, Löschung flüchtiger Readerkopplungen/-aufträge und Audit `nfc.http_test_changed` atomar. Gleiches Speichern ohne Änderung erhält bestehende Kopplungen. Gespeicherte NFC-Karten und Besuche werden nicht geändert. HTTP-Freigabe nur im Homeoffice-Modus bei privater IPv4-Portaladresse; Maschinenaufrufe müssen zusätzlich die ausdrückliche Reader-Testkennzeichnung tragen. Produktions-HTTPS bleibt getrennt nutzbar.

Migration 0018 ergänzt `nfc_reader_links` und `nfc_enrollments`, ohne bestehende Karten zu ändern. Kopplung: eindeutige Hashes für Reader-Bearer und zehnstelligen Kopplungscode, Readername, optionale Kontozuordnung, vollständiger Sitzungsprüfwert als Fremdschlüssel auf `sessions.session_digest` mit Löschkaskade sowie Ablauf und letzter Readerkontakt. Unbestätigte Kopplung fünf Minuten, bestätigte höchstens eine Stunde beziehungsweise bis zum Ende der ursprünglichen Anmeldung. Keine Bindung an wiederverwendbare Sitzungsnummern; Maschinenaufrufe verlängern die Sitzung nicht.

Auftrag: zufällige 48-stellige ID, Fremdschlüssel auf Kopplung und Zielkonto, 60-Sekunden-Ablauf, Karten-/Revisions-/Personengruppen-Snapshot, optionale zu ersetzende Karte, Zustand, UID-Prüfwert und kurzzeitige verschlüsselte UID-Vorschau sowie optional die gespeicherte Kartennummer für idempotente Bestätigung. Kaskade von Kopplung zu Aufträgen. Vorschau mit eigener HMAC-abgeleiteter Fernet-Schlüsselverwendung, entfernt nach Speichern/Abbrechen und bei Zugriff nach Ablauf bereinigt. Das dauerhafte `nfc_tags`-Register bleibt bei `uid_digest`; keine Klartext-UID oder automatische spätere Voll-ID-Speicherung.

Limits unter der vorhandenen serialisierten SQLite-Schreibtransaktion prüfen: eine aktive Karte beziehungsweise drei bei `people.person_group = employee`, auch bei manueller Zuordnung, Reaktivierung und Personengruppenwechsel. Bestehende Mehrfachkarten beim Upgrade erhalten. Ersatz sperrt die alte Karte und invalidiert ihre Terminalscans/-sitzungen erst atomar mit erfolgreicher neuer Zuordnung und Audit. Aktuelle Kontorechte und Snapshot erneut beim Speichern prüfen; kein Reader-Bearer kann eine Karte selbständig zuordnen. Audit enthält interne Kennungen, keine UID, Vorschau oder Readergeheimnisse. Aufgabeneindeutigkeit pro Reader und Karten-UID-Eindeutigkeit bleiben auch bei konkurrierenden Prozessen erhalten.

## Erweiterung 0.5.19: individuelle Admin-Lesungen, Schema 0017

Migration 0017 ergänzt chat_messages.individual_team_reads (nicht-null Boolean, Standard false) und chat_reader_receipts mit zusammengesetztem Primärschlüssel message_id/account_id sowie nicht-null read_at. Fremdschlüssel auf Nachricht und Konto mit ON DELETE CASCADE. Das Modusfeld wird für neue Nachrichten ausschließlich beim Senden gesetzt: tatsächliche Rolle admin/system_admin und Empfänger die gemeinsame contact-Seite. Normale Absender und Antworten an einen persönlichen Empfänger bleiben im bisherigen Modell.

Bei der Migration erfolgt die Klassifikation alter Nachrichten nach dem dann vorhandenen Rollenstand, da keine historische Absenderrolle je Nachricht vorliegt. Vorhandenes read_by_account_id/read_at einer entsprechenden Teamquittung wird für genau dieses Konto übernommen. Unbekannte Leser werden nicht ergänzt. Bisherige Nachrichtenwerte und gemeinsame Quittungen bleiben erhalten. Die gemeinsame Quittung dokumentiert weiterhin die erste fremde Teamlesung für den Absender; persönliche Quittungen bestimmen den Status jedes Teamlesers.

Abfragen, Zähler und Polling unterscheiden diese beiden Modi. Quittungen entstehen nur über konten-/sitzungsgebundene Anzeige-Tickets mit aktuellem Recht und CSRF. Lesung, Lieferquittung und Audit speichern atomar. Gleichzeitige Geräte desselben Kontos ergeben eine persönliche Zeile; andere Konten benötigen ihre eigene. Mailjobs verwenden den persönlichen Lesestand, soweit erforderlich. Endgültige Chatlöschung entfernt auch persönliche Zeilen. Keine Änderung bisheriger Lesezugriffsrechte oder neue Datenbank außerhalb der Anwendung; Rückkehr nur über Sicherung.

## Korrektur 0.5.17: Modulgrund, Schema 0016

Migration 0016 ergänzt trainings.archive_reason als nicht-null Textfeld mit leerem Standard; vorhandene Versionsgründe in training_versions.archive_reason bleiben unverändert. Serverseitige Länge 1–1000 Zeichen bei neuer Modularchivierung. Grund, Modulstatus, settings_revision und training.archived-Audit werden atomar gespeichert. Wiederholte Archivierung bleibt idempotent. Der Modulgrund wird bei ganzen archivierten Modulen vorrangig angezeigt, ersatzweise ein vorhandener Versionsgrund; gespeicherte Gründe werden nicht überschrieben.

Befülltes Upgrade von 0015 auf 0016 und bestehende Upgradeprüfungen auf den neuen Kopfstand angepasst. Bisherige Tabellenwerte erhalten, neue unbekannte Modulgründe leer; keine pauschale Nachweisentwertung. Version bleibt 0.5.17.

## Erweiterung 0.5.17: Archivierungsgrund, Schema 0015

Migration 0015 ergänzt training_versions.archive_reason als nicht-null Textfeld mit maximal 1000 Zeichen in der Anwendung und leerem Datenbankstandard. Bestehende Versionen behalten ihre Werte; leer bedeutet unbekannter Altgrund. Kein Datum, Fortschritt oder Nachweis wird umgeschrieben. Ein neuer Versionsentwurf erhält den leeren Standard statt des Grunds seiner Vorlage.

Archivierungs-POST mit training.manage, CSRF und passender edit_revision verlangt einen nicht leeren Grund. Grund, Archivstatus, Revisionsschritt und bestehender training_version.archived-Audit werden gemeinsam gespeichert oder zurückgerollt. Audit enthält die Versions-/Modulzuordnung, keinen zusätzlichen Volltext des Grunds. Bereits archivierte Versionen bleiben idempotent und überschreiben ihren Grund nicht. Schema-Rückkehr nur über Sicherung.

Persönliche Archivhinweise werden beim GET aus eigenen Teilnahmen/Nachweisen und zugewiesenen früher veröffentlichten Fassungen abgeleitet. Keine neue Benachrichtigungstabelle, Schreibpräferenz, Mailqueue oder Wiederholungsregel. Ein gültiger Nachweis bleibt gültig bis zu seinem bisherigen Ablauf/Widerruf; Archivierung und Nachweisstatus sind getrennt. Belegter Datenerhalt beim befüllten Upgrade von 0014, wiederholte Migration und Fremdschlüsselintegrität lokal geprüft.

## Erweiterung 0.5.13: kontobezogene Hilfepräferenz, Schema 0014

Migration 0014 ergänzt ausschließlich account_help_state mit account_id als Primär-/Fremdschlüssel auf user_accounts (ON DELETE CASCADE) und dismissed_at als nicht-null UTC-Zeittext. Kein Eintrag bedeutet, dass die Einstiegskarte auf der Übersicht angezeigt wird. Erst eigener POST mit CSRF legt den Eintrag zusammen mit Audit account.first_steps_dismissed an. Wiederholungen erzeugen keinen zweiten Audit, fehlerhafter Audit rollt den Eintrag zurück. Kein Nachweis einer gelesenen Hilfe und keine Änderung von Einweisungs-/Abschlussständen.

Bestehende Konten/Sprachwahl und alle bisherigen Tabelleninhalte erhalten; ohne Eintrag auch für bestehende Konten bei nächstem Übersichtsaufruf anzeigen. Öffentliche Hilfeseiten erzeugen keine Präferenz und lesen keine fremden Kontodaten. Normales Kontolöschen entfernt die optionale Präferenz mit. Keine neue Abhängigkeit oder SystemSetting-Zeile; Hilfe gehört zusätzlich und fest in den Footer.

## Erweiterung 0.5.12: Galerie mit denselben Leseschritten

Schema bleibt 0013. Der vorhandene Seitenendpunkt liefert mit X-Instruction-Gallery: 1 eine private JSON-Antwort mit gerendertem Seiten-/Navigationsfragment und eigenen URLs. GET bleibt ohne PageProgress-Änderung. POST verwendet unverändert CSRF, eigene Teilnahme, Versions-/Reihenfolgeprüfung, Freigaben, idempotenten Fortschritt und atomaren Audit; nur die Antwortform wechselt. Vary und no-store verhindern eine Vermischung von Fragment- und normalen Seitenantworten. Keine zusätzliche Session, keine öffentlichen Dokumentkopien oder Iframes.

Der letzte Galerie-Leseschritt bestätigt nicht automatisch die gesamte Lektüre. reading_confirmed_at, Quiz-/Praxis-/Teamfreigaben und Nachweise bleiben an ihre bestehenden ausdrücklichen Schritte gebunden. Die Übersicht wird nach gespeicherten Schritten per geschütztem GET neu gelesen. Abgeschlossene Versuche bleiben im Galerie-Rückblick schreibgeschützt. Bei fehlgeschlagenem Audit sämtliche Fortschrittsänderungen zurückrollen. Bildabrufe bleiben auf den vorhandenen privaten Asset-Routen.

## Erweiterung 0.5.11: Navigation ohne neue Datenstruktur

Schema bleibt 0013. Zurückblättern und erneutes Vorwärtsblättern durch freigeschaltete Einweisungsseiten lesen den vorhandenen Fortschritt; GET verändert weder PageProgress noch Lese-/Abschlusszeiten. Erstmaliger Leseschritt bleibt ein CSRF-geschützter POST mit bestehender idempotenter Fortschrittsanlage und Audit. Explizite abschließende Namens-/Hakenbestätigung, Quiz und Team-/Praxisbedingungen bleiben erhalten. Keine Umbenennung oder Änderung gespeicherter Dateien, Seitentexte, Nachweise oder historischer Metadaten.

## Erweiterung 0.5.10: revisionierte Webpage-Inhalte

Kein Schemawechsel, weiterhin 0013. Der vorhandene SystemSetting-Schlüssel webpage_links erhält beim ausdrücklichen Speichern Format 2 mit revision, fünf links-Objekten (title, url, opening), imprint_markdown und privacy_markdown sowie erhaltenen imprint_url/privacy_url als externe Ersatzlinks. Öffnungsarten same/tab/window, Titel maximal 120, URLs maximal 2048 und Markdown maximal 50.000 Zeichen je Seite. Leere Linkpaare ausblenden; halbe Paare und unbekannte Modi abweisen. Bisherige makerlab_url bei GET verlustfrei als erster Link interpretieren, keine GET-Migration.

CSRF und Revision vor jeder Änderung prüfen. Veraltete Formulare liefern 409 mit aktuellem Stand; unversionierte alte Formulare werden abgewiesen. Einstellungen und Audit webpage_links.changed atomar speichern. Audit nur mit Revision, Linkanzahl und Veröffentlichungskennzeichen, ohne Markdown-Volltexte. Vorschau schreibt nichts. Interne Seiten nur bei nicht leerem Markdown anbieten; andernfalls alte externe URL verwenden, falls vorhanden. Datenbank und Konfiguration bleiben im bisherigen Sicherungsumfang.

Serverseitiges Rendering mit markdown-it-py im js-default-Preset, ohne Raw-HTML oder zusätzliche Attribut-/ID-Plugins. Eigene URL-Prüfung lässt Web-, Mail-, Telefon- und relative Textlinks zu; ausführbare Protokolle nicht. Bilder als Alternativtext. HTML-Ausgabe ausschließlich aus dem Renderer als Markup kennzeichnen, keine gespeicherten HTML-Fragmente direkt freigeben. [Sicherheitsstrategie des Renderers](https://markdown-it-py.readthedocs.io/en/latest/security.html).

## Erweiterung 0.5.9: Avatar und Postanschrift, Schema 0013

Migration 0013 legt ausschließlich zwei optionale Tabellen an; bestehende Tabellen und Datensätze bleiben unverändert. account_avatars verwendet account_id als Primär-/Fremdschlüssel mit ON DELETE CASCADE auf user_accounts, content_hash (SHA-256) für die Bild-URL und einen verzögert geladenen PNG-BLOB. Nur ein normalisiertes 256×256-Bild speichern, keine Originaldatei, keinen ursprünglichen Dateinamen und keine EXIF-/GPS-Metadaten. Größenlimit 4 MiB/16 Megapixel vor Verarbeitung, Animationen und andere Formate ablehnen. Tatsächlicher PNG-Bildabruf nur nach aktueller Anmeldung und eigenem, passendem Konto- oder zulässigem Chatverlaufszugriff. Bildabrufe verlängern die Sitzung nicht.

postal_addresses verwendet person_id als Primär-/Fremdschlüssel mit ON DELETE CASCADE auf people. Felder street_address und address_extra je 150 Zeichen, postal_code 20, city und country je 100 Zeichen; alle nicht-null mit leerem Standard. Postleitzahlen bleiben Text. Keine Pflichtanschrift und keine Änderung bestehender Personfelder. Ausschließlich eigenes Formular schreibt die Anschrift; bestehende Kontoleserechte erlauben schreibgeschützte Teamansicht. Alle leeren Felder entfernen den Datensatz.

Audit account.avatar_changed, account.avatar_deleted und account.address_changed nur mit Akteur/Ziel, ohne Bilddaten, Bildhash, Originaldateinamen oder Adressinhalte. Datenänderung und Audit atomar zurückrollen. Bildentfernung löscht den BLOB, reguläre Kontolöschung entfernt beide optionalen Datensätze über die Fremdschlüssel. Datensicherung umfasst die zusätzlichen Tabellen; nach Rücksicherung wieder vorhandene Daten wie übrige Profildaten behandeln. Bereits geöffnete Browseransichten können ein zuvor geladenes Bild bis zum Neuladen anzeigen.

## Ergänzung 0.5.8: öffentliche Footer-Links

Kein Schemawechsel, weiterhin 0012. Die bestehende Tabelle system_settings speichert unter dem Schlüssel webpage_links ein JSON-Objekt mit makerlab_url, imprint_url und privacy_url. Leere Werte blenden einzelne Links aus. Nur settings.system darf die Werte ändern; vorhandene feste System-Admin-Grenze erhalten. Änderungen und Audit webpage_links.changed werden atomar gespeichert. HTTP-/HTTPS-Adressen ohne Zugangsdaten serverseitig validieren, bei ungültigem Feld keine Teiländerung übernehmen. Öffentlich nur die drei freigegebenen Links lesen, keine Kontodaten. Keine URL automatisch abrufen und keine Legaltexte erzeugen.

## Ergänzung 0.5.7: Admin-Passwortreset

Kein Schemawechsel: vorhandene Felder `user_accounts.password_hash` und `must_change_password` verwenden, letzteres beim Adminreset auf true setzen. Kontostatus, Rolle, `email_verified_at`, `admin_provisioned_at`, Sprache und Fachdaten bleiben erhalten. Die bestehende Widerrufsfunktion entfernt Portal-/Terminalsitzungen und setzt `revoked_at` für ungenutzte Kontotokens. Neues Audit `password.reset_by_admin` speichert Akteur/Ziel sowie die Wechselpflicht, keine Passwörter oder Hashes. Sämtliche Änderungen liegen in derselben Transaktion und werden bei Fehlern zurückgerollt.

Das Resetformular enthält nur einen HMAC über Akteursitzung, Ziel-ID und aktuellen Zielhash. Der Hash selbst wird nicht ausgegeben. Nach Passwortänderung oder Sitzungswechsel sind vorherige Formulare ungültig; kein neuer Token-Datenbestand oder Mailauftrag erforderlich. Schema bleibt 0012. [Bedienung und Nachweise](Konten-und-Anmeldung.md).

## Ergänzung 0.5.5: Chatlöschung und Schutz alter Ansichten

Migration 0012 ergänzt `user_accounts.chat_revision INTEGER NOT NULL DEFAULT 0` mit nichtnegativem Check sowie `chat_id_sequence` mit genau einer vorgesehenen Zeile (`id=1`, positiver `next_conversation_id`). Der Startwert liegt über allen bisherigen Gesprächs-IDs einschließlich Linkaliassen. Bestehende Konten, Nachrichten und Referenzen bleiben unverändert. Neue Gesprächs-IDs werden unter bestehender SQLite-IMMEDIATE-Transaktion vergeben und nach Löschung nicht wiederverwendet.

Erstnachrichtenformulare tragen die Kontorevision; nach einer Löschung steigt diese. Veraltete Formulare werden abgewiesen, bevor neue Inhalte angelegt werden. Lesequittungen binden Sitzung, Gesprächs-ID, logische Seite und Nachrichten-ID zusammen. Löschbestätigungen halten zusätzlich die letzte Nachrichtenfolge fest; bei zwischenzeitlichem Eingang wird nicht gelöscht.

Die eigentliche Löschung entfernt abhängige Chat-Mailjobs und deren Chat-Outbox, Quittungen, Nachrichten, Mitglieder und den Verlauf einschließlich zusammengeführter Aliasse in FK-konformer Reihenfolge. Metadaten-Audit und Revisions-/Zähleränderung liegen in derselben Transaktion. Kein Papierkorb und keine Tabelle mit gelöschten Nachrichtentexten. Der ID-Zähler enthält keine Kontozuordnung. SQLite-Dateireste, vorhandene Backups und bereits abgegebene Mailhinweise werden dadurch nicht aus allen Speicherorten entfernt; betriebliche Aufbewahrung/Rücksicherung separat festlegen. [Bedienung und Prüfplan](Chat-und-Nachrichten.md).

## Ergänzung 0.5.4: persistente Oberflächensprache

Migration 0011 ergänzt `user_accounts.ui_language VARCHAR(2) NOT NULL DEFAULT 'en'` mit Check auf `en`/`de`, ohne Neuaufbau der referenzierten Kontotabelle. Bestehende Konten starten auf Englisch. Die Sprache gehört zum Konto, nicht zu Personengruppe, Sitzung, Einweisungsfassung oder Systemeinstellung. `account.language_changed` dokumentiert vorherige und neue Auswahl gemeinsam mit der Änderung in derselben Transaktion. Befüllte Konten, Passwort-Hashes, Sitzungen, Chatverläufe und Quittungen bleiben erhalten. Einzelheiten und Nachweise in [Sprachen](Sprachen.md).

## Implementierter Stand 0.5.2, Schema 0010

Ein aktiver `conversations`-Datensatz je Nutzer wird durch den partiellen eindeutigen Index `uq_chat_user_thread` auf `participant_account_id WHERE merged_into_id IS NULL` erzwungen. `contact_account_id` ist leer, da das System kein einzelnes Mitarbeiterkonto ist. Genau zwei logische Seiten bleiben: Nutzer mit `account_id`, gemeinsame Teamseite ohne persönliches Konto. Zugriff auf die Teamseite wird pro Anfrage über aktuelle Rechte und Konto-Lesescope geprüft.

`chat_messages.sender_account_id` hält den tatsächlichen Autor, unabhängig von der gemeinsamen Seite. Der Wiederholungsschlüssel umfasst logische Seite, Autor und Client-ID. `chat_message_receipts.read_by_account_id` hält die erste lesende Person, Teamquittungen sind gemeinsam. Mailjobs haben zusätzlich ein explizites `recipient_account_id` und sind eindeutig auf Seite/Phase/Empfänger, damit Hinweise an mehrere Teammitglieder korrekt gebündelt und gemeinsam beendet werden können.

Migration 0010 baut die fünf Chat-Tabellen mit eingefrorenem DDL neu auf. Alte Gespräche werden pro Nutzer sortiert nach Nachrichtenzeit/ID zusammengeführt, Texte und Nachrichten-IDs erhalten. Alte IDs bleiben über `merged_into_id` als Linkalias erhalten. `legacy_conversation_id` bewahrt Betreff/Kontext-Herkunft; tatsächliche Autoren und bisherige Lesezeiten/-personen werden übernommen. Alte Mailjobs bleiben historisch beendet erhalten, ausstehende Chat-Outboxeinträge werden storniert und Chat-Mailaktivierung auf aus gesetzt. Neue Phasennummern trennen die neue Teamzuständigkeit vom Altmodell. Migrationslauf atomar, FK-Prüfung vor Commit und erneute FK-Erzwingung; befüllter Übergang und Wiederholung getestet.

## Implementierter Stand 0.5.1, Schema 0009

Migration 0009 ergänzt `conversations`, `conversation_members`, `chat_messages`, `chat_message_receipts` und `chat_notification_jobs`. Die bestehende Outbox wird mit erweitertem Template-Check `test`/`expiry`/`chat` unter Erhalt ihrer IDs und Fremdschlüsselreferenzen neu aufgebaut. Der normale Migrationslauf hält eine atomare Schreibtransaktion, prüft Fremdschlüssel vor Commit und aktiviert deren Erzwingung wieder; der befüllte Übergang von 0008 ist getestet.

Gespräche halten explizite Teilnehmer-/Kontaktkonten, Ersteller mit eindeutiger `creation_key`, Betreff und höchstens eine echte FK auf Einweisung oder Zertifikat. Zwei Mitgliedschaften mit eindeutiger Rolle/Konto je Gespräch werden atomar angelegt. Nachrichtensequenzen sind je Gespräch eindeutig; Mitglied plus `client_message_id` verhindert doppelte Wiederholungen. Jeder Nachricht entspricht eine Quittung für das andere Mitglied. Lesen ändert `read_at` einmalig und nur nach erneuter Mitgliedschafts-/Rechteprüfung. Mitgliedschafts-, Empfänger- und Kontextregeln werden zusätzlich serverseitig bei jedem Zugriff geprüft.

`conversation_members.episode_number` steigt erst mit einer neuen Nachricht nach vollständigem Lesen. Jobs sind eindeutig auf Mitglied/Phase, referenzieren erste noch ungelesene Nachricht und Outbox und halten Fälligkeit, Benachrichtigung und Phasenabschluss. Der Versandstatus liegt in der Outbox. Kein zusätzlicher `conversation_id` oder separater Phasenstatus nötig; das Mitglied bestimmt das Gespräch. Ausstehende Hinweise werden vor SMTP erneut geprüft. Auswahl, Aktivierung und Frist liegen unter `system_settings.chat_settings` mit Revision; es gibt keine zusätzliche Settings-Tabelle. Startwerte: keine ausgewählten Kontakte, Mail aus, 60 Minuten.

Chattexte liegen im geschützten SQLite-Datenbestand. Audit enthält nur IDs/erlaubte Metadaten; Outbox-Nutzdaten sind verschlüsselt und enthalten keinen Gesprächsbetreff/-text. Lesetickets sind sitzungsgebunden signiert und werden nicht als zusätzliche Wahrheit gespeichert. Einfache Kontolöschung bei Mitgliedschaft wird blockiert; Aufbewahrungs-/Löschkonzept bleibt vor Pilot offen.

## Implementierter Stand 0.5.0, Schema 0008

Migration 0008 ergänzt `nfc_tags`, `stations`, `station_certificates`, `terminal_sessions`, `terminal_scans`, `visits` und `visit_corrections`. `audit_events.actor_station_id` hält den Stationsbezug neben der ausführenden Person; alte Ereignisse erhalten NULL. Bestehende Konten-, Nachweis-, Datei- und Queuedaten bleiben erhalten.

NFC-Karten halten Person, HMAC der normalisierten UID, Bezeichnung, Aktivstatus und Revision. Der HMAC-Schlüssel ist zweckgetrennt vom vorhandenen lokalen Laufzeitsecret abgeleitet. Stationen enthalten Code, Name, Aktivstatus, Revision und Anzeige-/Sitzungsfristen. Client-Zertifikate speichern SHA-256-Fingerabdruck, Gültigkeit und Widerruf; keine privaten Schlüssel. Mitarbeitersitzungen sind an Konto, Station, Zertifikat, Karte und Scan gebunden und von den bestehenden Portal-Sitzungen getrennt. Passwortwiderruf entfernt auch Terminalsitzungen.

`terminal_scans` hält ausschließlich den aktuellen kurzlebigen Scan je Station mit zufälliger Bindung, Request-Digest, Karte, Ablauf und verarbeitetem Richtungs-/Besuchsbezug. Es ist keine vollständige NFC-Scanhistorie. Eine Aktion ist nur nach aktuellem Scan derselben Station möglich. Wiederholungen derselben Scan-/Buchungsanfrage verlängern keinen Scan und ändern die Richtung nicht.

`visits` hält Person, Ankunfts-/Ausgangsstation, UTC-Epochsekunden, damalige Personengruppe und Revision. Ein partieller eindeutiger Index erzwingt höchstens einen offenen Besuch je Person; ein Check verhindert Gehen vor Kommen. Mehrere geschlossene Besuche pro Tag sind erlaubt. `visit_corrections` speichert Besuch, Akteur, ursprüngliche/neue Werte, Begründung und Zeitpunkt; Änderung und Audit laufen in derselben Transaktion. Serverprüfungen verhindern überlappende Korrekturen und Zukunftszeiten. Korrekturmetadaten und Zuordnungen bleiben erhalten; einfache Kontolöschung bei Karten-/Besuchshistorie wird abgewiesen.

Auslastung und Stunden werden aus Intervallen abgeleitet, nicht als zweite Summenwahrheit gespeichert. Offene Intervalle bleiben separat; die Tagesaufteilung berücksichtigt Europe/Berlin und echte UTC-Dauern bei Sommerzeitwechsel. Öffentliche Dashboardfreigaben, Monats-Challenge und Rangmodelle im folgenden Zielentwurf sind weiterhin nicht implementiert.

## Implementierter Stand 0.4.0, Schema 0007

Migration 0007 ergänzt `certificates`, `activities`, `activity_requirements`, `mail_outbox` und `notification_jobs`. `trainings` erhält externe Zertifikatsfreigabe, Praxisvorgabe und Settingsrevision. `training_records` behält seine bestehenden Daten und erhält einen eindeutigen optionalen `certificate_id` sowie die Abschlussart `external_certificate`. Quellenbedingungen unterscheiden digitale Teilnahme, Präsenz und externes Zertifikat. Die externe Quelle hält die konkrete veröffentlichte Trainingsversion fest; das Versionsfeld bleibt im tatsächlichen Modell Pflicht.

`certificates` hält privaten, verzögert geladenen PDF-BLOB, Hash, Person, Version, Prüfstatus, Prüfperson/-zeit, Ablehnungsgrund, Daten, Praxisanforderung/-bestätigung und Löschzeit. Erst Anerkennung plus erforderliche Praxis erzeugt einen Nachweis. Beim Löschen werden BLOB, Zugänglichkeit, Widerruf und Audit gemeinsam geändert. Metadaten bleiben erhalten; einfache Kontolöschung bei Zertifikatshistorie wird abgewiesen. Vorherige Sicherungen/WAL können weiterhin Dateien enthalten.

`activities` speichert Name, optionales Gerät/Gerätegruppe als Text, Nutzungsmodus, Aktivstatus und Revision. `activity_requirements` verbindet die Tätigkeit mit allen nötigen Einweisungstypen. Eine eigene Geräteinventartabelle ist in diesem Meilenstein nicht nötig. Freigabestatus wird aus aktuellem Kontostatus und gültigen Nachweisen berechnet, nicht als veraltbare Freigabekopie gespeichert.

SMTP und Regeln stehen in bestehenden `system_settings` unter `smtp_settings` und `notification_rules`. SMTP enthält Revision, Verbindungs-/Absenderwerte, verschlüsseltes Passwort, Aktivierung und letzten Teststatus. Regeln enthalten Revision, globale Werte sowie Abweichungen je Modul. Der spätere Zielentwurf separater `mail_settings`-/`notification_rules`-Tabellen weiter unten ist damit eine mögliche Normalisierung, kein zusätzlich bereits vorhandenes Schema.

`mail_outbox` hält Kontoreferenz, Template `test`/`expiry`, verschlüsselte Empfänger-/Fachdaten, stabile eindeutige Message-ID, Status, Versuche, Fälligkeit, Lease, Zeiten und bereinigten Fehlercode. Indizes decken Empfänger, Status/Fälligkeit und Lease ab. `notification_jobs` ist eindeutig auf Person, Einweisung, maßgebliches Ablaufdatum und Vorwarnstufe; dessen aktueller Versandstatus liegt in der referenzierten Outbox. Ein abgebrochener relevanter Auftrag kann eine neue Outbox referenzieren, ohne den fachlichen Schlüssel zu duplizieren. Gesendete Stufen werden nicht neu geplant. Kontomails behalten ihre bestehende tokenreferenzierte `account_mail`-Queue und verwenden denselben effektiven SMTP-Zugang.

Verschlüsselung verwendet einen getrennt abgeleiteten Schlüssel aus dem lokalen Anwendungsschlüssel außerhalb von Git. Datenbank und Laufzeitkonfiguration bilden zusammen die Wiederherstellungseinheit. Atomare Planung/Lease, erneute Relevanzprüfung vor Versand und unabhängige SMTP-Aufrufe werden mit Konkurrenztests geprüft. Der folgende ursprüngliche Tabellenkatalog beschreibt auch noch nicht implementierte Zielmodelle für NFC und Chat; tatsächlicher aktueller Stand steht in diesem Abschnitt.

## Grundlagen

SQLAlchemy, SQLite und Alembic sind ab 0.1.0 enthalten. Migration `0001` implementiert die Grundtabellen `people`, `user_accounts` und `audit_events`. Migration `0002` erweitert Profile/Konten und ergänzt `organization_units`, `study_programs`, `allowed_email_domains`, `system_settings`, `account_tokens`, `sessions`, `auth_limits` und die frühe Kontomailqueue `account_mail`. Ein befülltes Upgrade erhält bestehende Konten, Passwort-Hashes und Audit-Einträge; vorhandene aktive Bootstrap-Konten werden als bestätigt übernommen. Alte Organisationszuordnungen bleiben zunächst nullable, neue/gespeicherte vollständige Profile werden fachlich validiert. Die zentrale Projektversion steht in [version.py](../version.py); der Migrationsstand wird separat verwaltet. Türsteuerung und Gebäude- oder Raumzutrittsberechtigungen gehören nicht zum Modell.

### Tatsächliche Kontoimplementierung in 0.2.0

Ab 0.2.4 speichert `system_settings` unter `role_permissions` die Matrix als JSON mit monotoner `revision` und einer Bool-Zuordnung je Rollen-/Rechteschlüssel. Kein neues Schema; Stand bleibt 0004. Der Katalog in `makerlab_pass/permissions.py` definiert Startwerte, feste Rechte, Abhängigkeiten und vorbereitete Einweisungsrechte. Ohne Datensatz gelten die bisherigen Rollenrechte; fehlt in einem gespeicherten Stand ein künftig ergänztes Recht, gilt es für normale Rollen als aus. Feste System-Admin-/Eigenkontorechte werden unabhängig von gespeicherten Werten geprüft.

Matrixänderungen lesen und vergleichen die Revision unter der vorhandenen kurzen SQLite-Schreibtransaktion. Veraltete Formulare führen zu HTTP 409, unbekannte/gesperrte Werte oder widersprüchliche Voraussetzungen zu HTTP 400. Speichern und `permissions.changed` mit Akteur, Vorgangskennung, Revision sowie alten/neuen Bool-Werten sind atomar. Eine neue Anfrage lädt die aktuelle Matrix aus derselben Datenbank; kein Rechtecache pro Worker und kein Sitzungsneustart erforderlich. Unverändertes Speichern erzeugt keine neue Revision. Sicherung/Wiederherstellung der vorhandenen Datenbank umfasst damit auch die Rollenrechte.

Ab 0.2.3 erweitert Migration `0004` die zulässigen Kontorollen um `hiwi`. `person_group` und `study_program_id` bleiben unverändert. Der Rollenfilter wirkt auf `user_accounts.role`, getrennt vom Personengruppenfilter auf `people.person_group`. Hiwi erhält serverseitig nur lesenden Zugriff auf Teilnehmerkonten; Rollenvergabe bleibt beim System-Admin. Reale Rollenwechsel erzeugen ein Audit-Ereignis mit alter/neuer Rolle und widerrufen Sitzungen/Tokens; unverändertes Speichern ist ohne Widerruf möglich.

Die Migration baut ausschließlich die Kontotabelle mit erweiterten, benannten Rollen-/Status-Constraints neu auf; Schlüssel, Passwort-Hashes, eindeutige Anmeldeadressen und Personenbezüge bleiben erhalten. Für den SQLite-Tabellenumbau wird die Fremdschlüsseldurchsetzung nur auf der Wartungsverbindung außerhalb der Transaktion kurz deaktiviert. Alle Referenzen werden vor Commit mit `foreign_key_check` geprüft; danach wird die Durchsetzung auch bei Fehlern wieder eingeschaltet. Datenänderungen und Tabellenumbau laufen in einer gemeinsamen Schreibtransaktion. Das Verfahren folgt dem dokumentierten [Alembic-Verhalten bei referenzierenden Fremdschlüsseln](https://alembic.sqlalchemy.org/en/latest/batch.html#dealing-with-referencing-foreign-keys) und der [SQLite-Regel zur Änderung des Fremdschlüsselmodus](https://www.sqlite.org/foreignkeys.html#fk_enable). Tests decken erhaltene Audit-/Sitzungs-/Token-/Mailreferenzen, Abbruch beim Tabellenumbau und Rollback bei ungültigen Referenzen ab.

Ergänzung ab 0.2.1: Migration `0003` ergänzt `user_accounts.admin_provisioned_at` und `must_change_password` (für Bestandskonten `false`). Manuelle Adminanlage speichert den administrativen Zeitpunkt und das gehashte Startpasswort, lässt `email_verified_at` leer und erzeugt keine Token/Mailaufträge. Aktiver Kontostatus plus E-Mail-Bestätigung oder administrative Anlage erlauben den Kontozugang; ein vorgeschriebener Erstwechsel begrenzt die Sitzung zunächst auf Passwortwechsel und Abmeldung. Der Erstwechsel löscht sämtliche Sitzungen, widerruft offene Tokens und setzt das Pflichtwechselmerkmal zusammen mit dem Audit-Ereignis zurück. E-Mail-basierter Reset benötigt weiterhin eine echte Bestätigung der Adresse. Ausstehende Einladungen erhalten durch die Migration keine administrative Freigabe.

Der folgende Tabellenkatalog bleibt der vollständige Zielentwurf. Aktuell verwenden Kontotokens die Zwecke `verify`, `email_change` und `reset`, UTC-Epochsekunden für Fristen und einen zufälligen `nonce` zusätzlich zum Token-Digest. Der Bearer wird für den Versand per HMAC mit dem lokalen Anwendungsschlüssel rekonstruiert. Klartext-Bearer werden nicht in der Datenbank abgelegt. `account_mail` referenziert ausschließlich den Token und speichert Status, Versuche, Fälligkeit, Lease und bereinigten Fehlercode. Die allgemeine verschlüsselte `mail_outbox` ist noch nicht implementiert.

Sitzungen sind in dieser Version ausschließlich `portal`-Sitzungen, ohne Stationsbezug; Widerruf entfernt die Sitzung. Der spätere Terminalkontext und mTLS fehlen weiterhin. Systemsettings enthalten derzeit Schlüssel und JSON-Werte; Änderungen erhalten Zeitpunkt/Akteur über das Audit-Log. Personendatum und Telefon sind vorläufig optional. Organisationen und Studiengänge können angelegt und deaktiviert werden, nicht physisch gelöscht. Die Fakultät für Technik ist die änderbare Vorauswahl. Erlaubte Domains sind initial `hs-pforzheim.de` und nach Nutzerentscheidung auch durch Admins als kommagetrennte Liste pflegbar.

`audit_events` ergänzt `request_id` und gezielt freigegebene `changes_json`, beispielsweise alte/neue Rolle. Löschung erhält die Ereignisse über `SET NULL`; ein zusätzliches Löschmetadatum bewahrt die ehemalige numerische Konto-ID. Kontoänderungen, Token-/Queueanlage und Audit werden gemeinsam gespeichert. Kurze SQLite-Transaktionen mit `BEGIN IMMEDIATE` serialisieren die Kontoaktionen, Tokenverbrauch und Mailreservierung. `auth_limits` speichert HMAC-Schlüssel und begrenzte Zeitfenster statt Klartextadressen oder IPs. Details und Nachtests stehen in [Konten und Anmeldung](Konten-und-Anmeldung.md).

Alle Tabellen erhalten eine stabile Primärschlüsselspalte `id`, soweit kein zusammengesetzter Schlüssel angegeben ist. Fremdschlüssel werden als solche geprüft. Zeitpunkte werden einheitlich in UTC gespeichert; Geburts-, Abschluss- und Ablaufdaten sind Datumswerte. Die Anzeige richtet sich nach der konfigurierten Zeitzone. Ein Nachweis ist bis einschließlich Ablaufdatum gültig, sofern er nicht widerrufen ist. Statuswerte werden durch feste zulässige Werte und Constraints begrenzt.

`created_at` und `updated_at` dienen bei veränderlichen Datensätzen der technischen Verwaltung. Das Audit-Log hält zusätzlich die fachlichen Änderungen fest. Veröffentlichung friert eine Inhaltsversion ein; Änderungen erfordern eine neue Version. PDFs liegen in privatem Dateispeicher, die Datenbank enthält ausschließlich deren Referenzen und Metadaten.

## Personen, Konten und Stammdaten

| Tabelle | Wesentliche Felder | Beziehungen und Regeln |
|---|---|---|
| `organization_units` | `id`, `name`, `unit_type`, `is_active`, `sort_order` | Typ `faculty` oder `organization`; verwendete Einträge deaktivieren statt löschen |
| `study_programs` | `id`, `faculty_id`, `name`, `degree`, `is_active`, `sort_order` | Gehört zu einer Einheit vom Typ `faculty` |
| `people` | `id`, `first_name`, `last_name`, `date_of_birth`, `phone`, `person_group`, `status`, `organization_unit_id`, `study_program_id` | Organisation verpflichtend; Studiengang bei Studierenden erforderlich und zur Fakultät passend; Telefonnummer als Text |
| `user_accounts` | `id`, `person_id`, `email`, `email_normalized`, `password_hash`, `role`, `status`, `email_verified_at` | Eine Person hat höchstens ein Konto; `person_id` und normalisierte Anmelde-E-Mail eindeutig |
| `account_tokens` | `id`, `account_id`, `purpose`, `token_digest`, `pending_email`, `expires_at`, `used_at`, `revoked_at` | Zwecke: E-Mail-Bestätigung, E-Mail-Wechsel oder Passwort-Reset; Digest eindeutig; Token nur einmal und vor Ablauf verwendbar |
| `sessions` | `id`, `account_id`, `session_digest`, `context`, `station_id`, `created_at`, `last_seen_at`, `expires_at`, `revoked_at` | Sitzungsreferenz nur als Digest; Kontext `portal`, `admin` oder `terminal_staff`; bei `terminal_staff` ist `station_id` erforderlich, sonst leer; absolute Laufzeit und Inaktivitätslimit serverseitig prüfen |
| `allowed_email_domains` | `id`, `domain_normalized`, `is_active` | Domain eindeutig; Registrierung und E-Mail-Wechsel serverseitig prüfen |
| `system_settings` | `id`, `key`, `value_json`, `updated_at`, `updated_by_account_id` | Einstellungsschlüssel eindeutig; typisierte Validierung; keine Geheimnisse in allgemeinen Einstellungen |

Die Anmelde-E-Mail wird ausschließlich am Konto gepflegt und im Profil daraus angezeigt. `pending_email` wird erst nach Bestätigung übernommen. Rolle und Personengruppe sind unabhängig: Rollen sind `system_admin`, `admin`, `staff`, `hiwi` und `participant`; Personengruppen sind Studierende, Mitarbeitende und Externe. Die Fakultät für Technik ist eine konfigurierbare Vorauswahl. Sie wird über Konfiguration oder Stammdaten referenziert und nicht als feste Datenbank-ID vorausgesetzt.

Passwörter werden nur als geeignete Passwort-Hashes gespeichert. Reset- und Bestätigungs-Tokens sowie Sitzungsgeheimnisse werden nicht im Klartext persistiert. Passwort-Reset, Tokenverbrauch und erforderliche Sitzungswiderrufe sind als zusammengehöriger Vorgang auszuführen. Gegenüber nicht angemeldeten Personen darf die Reset-Antwort keine Kontoexistenz offenlegen.

## PDF-Lesefluss und Namensbestätigung 0.3.1

Migration **0006** ergänzt `training_documents` mit eindeutiger `training_version_id`, bereinigtem Dateinamen, SHA-256, Seitenzahl und originalen PDF-Bytes. `training_pages.document_id` und `document_page_number` binden jede automatisch erzeugte Pflichtseite an diese Quelle; gerenderte PNGs liegen wie bisher unter `training_assets`. `training_attempts.reading_confirmed_name` hält den ausdrücklich eingetippten, vereinheitlichten Namen. Bestehende Tabellen werden additiv erweitert; historische Lesebestätigungen erhalten keinen nachträglichen Namen, bisherige Inhaltsversionen/Nachweise bleiben bestehen.

PDF-Import und Ersatz nur in unbenutzten Entwürfen; neue Veröffentlichung verlangt PDF-Quelle und vollständige Seitenzuordnung. Eine Kopie erhält eine eigene Quellreferenz und unveränderte Bytes/Seiten. Quelldatei und erzeugte Seiten teilen die normale Datenbanksicherung. Textseiten aus 0.3.0 werden nicht automatisch umgewandelt; ihr Leser bleibt für bestehende Versionen verfügbar.

Die PDF-Aufbereitung läuft außerhalb der Datenbanktransaktion in einem eigenen, zeitlich begrenzten Prozess. Nach Freigabe der SQLite-Sperre dürfen andere Anfragen weiterarbeiten. Anschließend erneute Prüfung von aktivem Konto/Sitzung, Laufzeiten, Rollenmatrix, Modulstatus und Entwurfsrevision. Erst dann PDF, Seiten, Revisionsänderung und Audit gemeinsam speichern. Fehler, konkurrierende Änderung oder Audit-Ausfall lassen den vorherigen Entwurf unberührt.

`page_progress` merkt das Weiterblättern per POST; PDF-Seiten sind der Reihe nach zu bearbeiten. Die Lesebestätigung setzt alle Seiten, einen eingegebenen zum Profil passenden Namen und den Haken voraus. Unicode-/Leerraum-/Großschreibungsnormalisierung dient dem Vergleich. Der Name bleibt als Zeitpunktaufnahme in der Teilnahme, während das Audit nur Teilnahme-/Versions-/Personenreferenzen enthält. Der Online-Status wird aus Lesebestätigung und optionalem Quiz abgeleitet; eine fehlende persönliche Einweisung erzeugt keinen vorzeitigen vollständigen Nachweis.

## Implementierter Einweisungsstand 0.3.0

Migration **0005** ergänzt elf Tabellen: `trainings`, `training_versions`, `training_pages`, `training_assets`, `quiz_questions`, `quiz_options`, `training_assignments`, `training_attempts`, `page_progress`, `quiz_submissions` und `training_records`. Die nachfolgenden ursprünglichen Modelltabellen umfassen teilweise noch geplante Erweiterungen; PDF-Zertifikate, Geräte und NFC sind weiterhin nicht implementiert.

`training_assets` hält Datei-Inhalt als BLOB, Seitenschlüssel, bereinigten Dateinamen, Typ und Bildbeschreibung. Damit werden Upload und Audit gemeinsam zurückgerollt und normale Datenbanksicherungen enthalten die Dateien. PDF-/Bildmaterial gehört zur unveränderlichen Inhaltsversion, nicht zu persönlichen Zertifikaten. Draft-Bearbeitung ist revisionsgeschützt. Pro Sprache und Einweisung ist die Versionsnummer eindeutig; Seitenpositionen und Fragenpositionen sind je Version eindeutig.

`quiz_submissions` speichert je Teilnahme Zeitpunkt, richtige/gesamte Antworten und Bestehen. Richtige Antwortmarker werden nicht an Lernende ausgeliefert. Die Bestehensgrenze steht in der Version; maximal 20 Abgaben pro Teilnahme/15 Minuten. `page_progress` wird durch eine ausdrückliche POST-Lesemarkierung gesetzt, nicht durch Seiten-GETs. Lesebestätigung, bestandener Test und getrennte Praxis-/Teambestätigungen bestimmen gemeinsam den Abschluss.

Ein aktives Konto kann veröffentlichte Einweisungen selbst starten; die Zuweisung wird bei Bedarf angelegt. Eine vorhandene inaktive Zuweisung pausiert den Zugang. Fortschritt und Abschluss prüfen zusätzlich den aktuellen Modul-/Versionsstatus. Pro noch offener Version wird beim Start die vorhandene Teilnahme fortgesetzt; kurze SQLite-Transaktionen werden vor dem Lesen serialisiert. `training_records.attempt_id` ist eindeutig, sodass ein Abschluss höchstens einen Nachweis erhält. Wiederholungen verwenden neue Teilnahmen. Präsenznachweise enthalten keine Teilnahme, benötigen eine berechtigte fremde Bestätigung und einen eindeutigen Formularkennwert `confirmation_key` gegen Doppelabgabe.

Abschlussart ist derzeit `digital` oder `in_person`. Jede Zeile bindet Person, Typ und konkrete Version, Abschluss-/Ablaufdatum, Bestätiger sowie gegebenenfalls Widerruf und Begründung. Datum aus `Europe/Berlin`; Ablauf gilt einschließlich des gespeicherten Tages. Historien werden weder beim Archivieren noch beim Widerruf gelöscht. Personen mit Trainingshistorie können vorerst nur gesperrt werden; die fachliche Aufbewahrungs-/Löschregel bleibt vor Produktivbetrieb festzulegen. Kontoreferenzen ausführender Personen verwenden `SET NULL`, Historienbezüge bleiben geschützt.

`system_settings.training_defaults` enthält `revision` und die Startwerte `validity_days`, `requires_quiz`, `pass_percent`, `requires_practice`, `requires_staff_confirmation`. Neue leere Entwürfe übernehmen sie; Kopien die Bedingungen ihrer Vorlage. Bestehende Versionen und Nachweise bleiben unverändert. Die Rechtematrix bleibt unter `role_permissions`; neue Schlüssel werden nicht automatisch in gespeicherte Matrizen eingeschaltet.

## Einweisungen, Inhalte und Fortschritt

| Tabelle | Wesentliche Felder | Beziehungen und Regeln |
|---|---|---|
| `trainings` | `id`, `code`, `status`, `external_certificates_allowed` | Stabiler sprachunabhängiger Einweisungstyp; `code` eindeutig |
| `training_versions` | `id`, `training_id`, `language_code`, `version_number`, `title`, `description`, `status`, `validity_days`, `requires_quiz`, `requires_practice`, `requires_staff_confirmation`, `published_at` | Kombination aus Einweisung, Sprache und Versionsnummer eindeutig; positive Gültigkeitsdauer |
| `training_pages` | `id`, `training_version_id`, `position`, `title`, `content`, `is_required` | Eindeutige Seitenposition je Version; Inhalte können Bilder und optionale Videos referenzieren |
| `quiz_questions` | `id`, `training_version_id`, `position`, `question_text`, `question_type` | Geordnete Fragen einer konkreten Version |
| `quiz_options` | `id`, `question_id`, `position`, `answer_text`, `is_correct` | Antwortoption gehört genau zu einer Frage; Korrektheitskennzeichen nicht ungeprüft an Teilnehmende ausliefern |
| `training_assignments` | `id`, `person_id`, `training_id`, `assigned_by_account_id`, `assigned_at` | Eine aktive Modulzuweisung je Person und Einweisungstyp |
| `training_attempts` | `id`, `person_id`, `training_version_id`, `started_at`, `reading_confirmed_at`, `quiz_passed_at`, `practice_confirmed_at`, `practice_confirmed_by_account_id`, `staff_confirmed_at`, `staff_confirmed_by_account_id`, `completed_at` | Wiederholungen erzeugen neue Teilnahmen; Bestätigungen nur durch berechtigte Konten |
| `page_progress` | `attempt_id`, `page_id`, `visited_at` | Zusammengesetzter Primärschlüssel aus Teilnahme und Seite; Seite muss zur Version der Teilnahme gehören |

Fortschritt und Nachweis beziehen sich auf die tatsächlich bearbeitete Sprach- und Inhaltsversion. Die fachliche Freigabe bezieht sich auf den gemeinsamen Einweisungstyp. Ein Seitenbesuch allein erzeugt keinen anerkannten Nachweis. Die Abschlussbedingungen müssen vollständig erfüllt sein. Bewertungsregeln und gegebenenfalls benötigte Antworttabellen für Quizversuche werden bei der Umsetzung des Testmoduls konkretisiert; im Ausgangsentwurf wird das bestandene Ergebnis mit Zeitpunkt gespeichert.

## Zertifikate und anerkannte Nachweise

| Tabelle | Wesentliche Felder | Beziehungen und Regeln |
|---|---|---|
| `certificates` | `id`, `person_id`, `training_id`, `file_storage_key`, `uploaded_at`, `review_status`, `reviewed_by_account_id`, `reviewed_at`, `rejection_reason`, `deleted_at` | Private PDF-Referenz; Status `pending`, `accepted`, `rejected` oder `deleted`; Dateizugriff nach Löschung sperren |
| `training_records` | `id`, `person_id`, `training_id`, `training_version_id`, `attempt_id`, `certificate_id`, `completion_type`, `completed_on`, `expires_on`, `confirmed_by_account_id`, `revoked_at`, `revoked_by_account_id`, `revocation_reason` | Abschlussart `digital`, `in_person` oder `external_certificate`; Version und Quelle je Abschlussart optional beziehungsweise verpflichtend |

Ein Nachweis aus einer digitalen Teilnahme muss zu deren Person und Einweisung passen. Ein externer Nachweis verweist auf ein anerkanntes Zertifikat derselben Person und Einweisung. Eine zusätzlich erforderliche Praxis bleibt unabhängig davon zu bestätigen. Pro Teilnahme beziehungsweise Zertifikat wird höchstens ein Nachweis angelegt; nullable Quellen erhalten jeweils einen eindeutigen Index. Präsenznachweise können ohne Teilnahme oder PDF erfasst werden. Das Ablaufdatum darf nicht vor dem Abschlussdatum liegen.

Wiederholungen erzeugen eigene Nachweise. Beim Löschen eines Zertifikats werden `deleted_at`, Dateizugriffssperre, Widerruf des zugehörigen Nachweises und Audit-Ereignisse gemeinsam gespeichert. Die physische Dateilöschung wird kontrolliert nachgeführt; ein Fehler dabei darf die Datei nicht wieder zugänglich machen. Andere gültige Nachweise können eine Freigabe weiter tragen.

## Geräte, Nutzungsregeln und NFC

| Tabelle | Wesentliche Felder | Beziehungen und Regeln |
|---|---|---|
| `equipment` | `id`, `name`, `equipment_type`, `parent_equipment_id`, `is_active` | Geräte und Gerätegruppen; optionale Gruppenzuordnung, keine Zyklen |
| `activities` | `id`, `code`, `name`, `equipment_id`, `usage_mode`, `is_active` | Tätigkeit etwa Bedienen oder Einrichten; Modus etwa selbstständig oder unter Aufsicht |
| `activity_requirements` | `activity_id`, `training_id` | Zusammengesetzter Primärschlüssel; alle zugeordneten Einweisungstypen müssen durch gültige Nachweise erfüllt sein |
| `nfc_tags` | `id`, `uid_normalized`, `person_id`, `status`, `assigned_at`, `blocked_at`, `blocked_by_account_id` | UID eindeutig, Großbuchstaben ohne Trennzeichen; mehrere Tags je Person möglich |
| `stations` | `id`, `name`, `status`, `created_at`, `revoked_at` | Stationsidentität für Statusabfragen, begrenzte Anwesenheitsbuchungen und den Einstieg zur Mitarbeiteranmeldung; Gerätenachweis über registrierte Client-Zertifikate; allein keine Verwaltungsrechte |
| `station_certificates` | `id`, `station_id`, `fingerprint_sha256`, `valid_from`, `valid_until`, `created_at`, `revoked_at` | SHA-256-Fingerabdruck eindeutig; Zertifikat gehört genau einer Station; mehrere Zertifikate je Station zur Rotation möglich; Gültigkeit und Sperre bei jedem geschützten Aufruf prüfen |

Die Freigabe wird aus Personenstatus, Tätigkeit und gültigen, nicht widerrufenen Nachweisen berechnet. Es wird kein dauerhaftes Freigabe-Boolean als zweite Wahrheit gepflegt. Bei gesperrtem Tag oder nicht prüfbarer Verbindung wird keine Freigabe bestätigt. Die Statusabfrage steuert keine Maschine und keine Tür.

Zusätzlich zur öffentlichen Statusanzeige ist eine optionale Mitarbeitersitzung am Türterminal vorgesehen. Deren effektive Rechte sind die Schnittmenge aus Rolle, Datensatzberechtigung und Terminalumfang: Benutzer suchen, Zertifikate anzeigen und Zertifikate bestätigen. Auch Admins erhalten in diesem Kontext keine weiteren Funktionen. Kontext und Stationsbindung werden serverseitig festgelegt und dürfen nicht durch Request-Parameter aufgewertet werden. Der konkrete Anmeldeablauf und die technische Abgrenzung zum vollständigen Arbeitsplatz-Zugang sind noch offen; ein NFC-Scan erzeugt keine allgemeine Admin-Sitzung. Stationssperre, Kontosperre, Rollenänderung, Abmeldung und Fristablauf müssen beim nächsten geschützten Aufruf berücksichtigt werden. Terminalbestätigungen referenzieren im Audit-Ereignis sowohl `actor_account_id` als auch `actor_station_id`.

Die Geräteerkennung über ein eigenes Client-Zertifikat je Station mit mTLS ist verbindlich festgelegt. `station_certificates` ersetzt im Entwurf das bisherige Stationsgeheimnis `credential_digest`; der Zertifikatsfingerabdruck ist kein Geheimnis und ersetzt nicht die kryptografische Prüfung durch den Proxy. Private Zertifikatsschlüssel gehören nicht in die Datenbank. Die Anwendung muss die vom vertrauenswürdigen Proxy geprüfte Zertifikatsidentität bei jeder neuen Sitzung und jedem geschützten Aufruf einer aktiven Station zuordnen und Gültigkeit sowie Sperrstatus aktuell prüfen. Eine feste IP bleibt optional für zusätzliche Netzregeln; ein IP-basierter Ersatz für mTLS ist nicht vorgesehen. Dieser Stand ist weiterhin ein logischer Entwurf ohne implementierte Tabellen oder Migrationen.

Für 0.5.0 ist zusätzlich eine fachliche Besuchsdokumentation mit Person, Station, Kommen-Zeit und optionaler Gehen-Zeit geplant. Mehrere Besuche pro Tag sind möglich; pro Person darf höchstens ein Besuch gleichzeitig offen sein. Vergessene Abmeldungen bleiben erkennbar. Berechtigte Korrekturen benötigen Begründung und Änderungsverlauf. Dieser eigene Datenbestand dient der Auslastungsauswertung und berechtigten Anwesenheitsnachweisen für einen möglichen Versicherungsfall; konkrete Tabellen, Migrationen, Rechte und Aufbewahrungsregeln sind noch zu entwerfen. Anforderungen und Prüfkriterien stehen in der [Projektdokumentation](MakerLab-Pass_Projektdokumentation.md#anwesenheit-mit-kommen--und-gehen-zeit).

Eine dauerhafte Historie aller NFC-Scans ist davon unabhängig und nicht automatisch Bestandteil der Besuchsdokumentation oder des Audit-Logs. Ihr Bedarf, Umfang und ihre Aufbewahrung bleiben gesondert zu klären. Eine spätere Maschinenanbindung benötigt einen eigenen Entwurf für Authentifizierung, technische Zustände und Fehlerverhalten.

## Datenbedarf für Studierenden Dashboard und Anwesenheitslevel

Der optionale Ausbau verwendet die Besuchsdokumentation als Grundlage. Die [Arbeitsanweisung für Codex](Arbeitsanweisung-Codex.md) beschreibt Umsetzung und Prüfkriterien; konkrete Tabellen und Migrationen sind noch zu entwerfen.

| Datenbereich | Anforderungen an den späteren Entwurf |
|---|---|
| Besuche und Korrekturen | Person, Station, Kommen-/Gehen-Zeit; höchstens ein offener Besuch; Änderungen mit ursprünglichen/neuen Werten, Akteur, Zeitpunkt und Begründung |
| Profilfreigaben | Separate, anfangs ausgeschaltete Freigaben für Anwesenheitsanzeige, Monats-Challenge und öffentliche Ranganzeige; Zeitpunkt und Freigabetextversion je Zweck |
| Anzeigename | Auswahl Vorname oder Alias; nur im freigegebenen Kontext ausliefern; keine internen Personen-/Konto-IDs oder NFC-UIDs veröffentlichen |
| Wertungsberechtigung | Personengruppe getrennt von Rolle prüfen; Mitarbeitende und Externe ausschließen; Doppelstatus und historische Statuswechsel vorab regeln |
| Monatsstunden und Gesamtzeit | Aus zulässigen abgeschlossenen/korrigierten Besuchen ableiten; Monatsintervalle in der festgelegten Zeitzone abgrenzen; Korrekturen berücksichtigen |
| Anwesenheitslevel | Rang aus anrechenbarer Gesamtzeit und ausgewählter Stufendefinition ableiten; keine zweite unabhängige Stundenwahrheit und keine Verknüpfung mit Freigaberechten |

Besuchsdaten, Freigaben und abgeleitete Anzeigen getrennt behandeln. Öffentliche API-Antworten bereits serverseitig auf freigegebene Felder begrenzen; das Ausblenden im Browser reicht nicht. Zwischengespeicherte Anzeigen müssen nach Deaktivierung und Korrekturen aktualisiert werden. Aufbewahrung der Besuchs-, Freigabe- und Wertungsdaten sowie gegebenenfalls historische Rangstände sind vor Verwendung echter Daten festzulegen. Ein Alias wird nicht als vollständige Anonymisierung behandelt.

## Audit-Log für Systemaktionen

`audit_events` protokolliert fachliche Änderungen und sicherheitsrelevante Kontoaktionen serverseitig. Es wird zusätzlich zu technischen Betriebslogs geführt. Ereignisse werden nur angefügt; die Anwendung bietet keine Bearbeitung oder Löschung einzelner Einträge.

| Feld | Inhalt |
|---|---|
| `id` | Stabile Ereignis-ID |
| `occurred_at` | Ereigniszeitpunkt in UTC |
| `actor_type` | `account`, `station`, `system` oder `anonymous` |
| `actor_account_id`, `actor_station_id` | Optionale Fremdschlüssel auf den Akteur; bei Terminalaktionen `actor_type = account` und zusätzlich Stationsreferenz; bei physischer Löschung `SET NULL` |
| `actor_reference` | Stabile interne Referenz zur Nachvollziehbarkeit nach Löschung; keine Kopie von Name oder E-Mail |
| `action` | Fester Ereignisschlüssel aus dem Ereigniskatalog |
| `target_type`, `target_id` | Art und stabile ID des betroffenen Datensatzes; keine löschabhängige Fremdschlüsselbeziehung |
| `outcome` | `success`, `failure` oder `denied` |
| `correlation_id` | Gemeinsame Vorgangskennung für zusammengehörige Ereignisse |
| `changes_json` | Explizit erlaubte alte und neue Werte, beispielsweise alte und neue Rolle |
| `reason_code` | Bereinigter Grund- oder Fehlercode; keine ungefilterten Fehlermeldungen |

### Vorgesehener Ereigniskatalog

| Bereich | Beispiele für Ereignisschlüssel |
|---|---|
| Benutzer | `user.registered`, `user.created`, `user.updated`, `user.approved`, `user.blocked`, `user.deleted` |
| E-Mail und Passwort | `email.verified`, `email.change_requested`, `email.changed`, `password.reset_requested`, `password.reset_completed`, `password.changed` |
| Anmeldung und Sitzung | `auth.login_succeeded`, `auth.login_failed`, `auth.authorization_denied`, `session.logged_out`, `session.revoked`, `session.expired` |
| Rollen | `role.changed` mit altem und neuem Rollenwert |
| Einweisungen | `training.created`, `training.updated`, `training.archived`, `training.deleted`, `training_version.created`, `training_version.updated`, `training_version.published`, `training_version.archived`, `training_version.deleted`, `training.assigned` |
| Teilnahme und Nachweise | `training.reading_confirmed`, `training.quiz_passed`, `training.practice_confirmed`, `training.staff_confirmed`, `training.completed`, `training_record.created`, `training_record.revoked` |
| Zertifikate | `certificate.uploaded`, `certificate.accepted`, `certificate.rejected`, `certificate.deleted`, `certificate.file_deleted` |
| NFC und Stationen | `nfc_tag.assigned`, `nfc_tag.blocked`, `station.created`, `station.credentials_rotated`, `station.revoked` |
| Verwaltung | `activity_requirement.changed`, `organization_unit.changed`, `study_program.changed`, `allowed_email_domain.changed`, `system_setting.changed`, `audit_log.viewed` |

Die Schlüssel beschreiben die Aktion; das Ergebnis steht separat in `outcome`. Ein verweigerter Rollenwechsel kann beispielsweise als `role.changed` mit `denied` erfasst werden und beschreibt dann keine tatsächlich ausgeführte Änderung. Eine Reset-Anfrage ist kein Nachweis eines erfolgreichen Passwortwechsels; dafür ist `password.reset_completed` vorgesehen. Ein Abschluss oder eine Löschung mit Folgewirkungen erzeugt mehrere Ereignisse unter derselben Vorgangskennung.

### Konsistenz, Zugriff und Datenminimierung

- Erfolgreiche fachliche Änderung und Audit-Ereignis werden in derselben Datenbanktransaktion geschrieben. Schlägt das Logging fehl, wird auch die Änderung zurückgerollt. Fehlgeschlagene beziehungsweise verweigerte Vorgänge werden nach dem Rollback in einer eigenen Transaktion protokolliert.
- E-Mail-Versand und physische Dateilöschung sind keine Datenbanktransaktionen. Ergebnisereignisse müssen den tatsächlichen Ausgang wiedergeben; eine Vorgangskennung verbindet die Schritte.
- Protokolliert werden interne IDs und gezielt freigegebene Änderungen. Keine Passwörter, Passwort-Hashes, Token-Digests, Tokens, Sitzungsgeheimnisse, vollständigen Anfrageinhalte oder PDF-Inhalte speichern. IP-Adressen und vollständige Profilkopien sind im Ausgangsentwurf nicht vorgesehen.
- Unbekannte oder nicht angemeldete Akteure können ohne Kontoreferenz protokolliert werden. Bei fehlgeschlagenen Anmeldungen werden keine beliebigen eingegebenen E-Mail-Adressen in das Log übernommen.
- System-Admins lesen das gesamte Protokoll. Admins erhalten eine auf ihre Verwaltungsrechte begrenzte Ansicht, ohne geschützte System-Admin-Konten. Staff und Teilnehmende erhalten keinen allgemeinen Zugriff. Die Einschränkung wird serverseitig auch bei Filtern umgesetzt.
- Konten- und Zertifikatslöschung löschen keine Ereignisse. Verbleibende Referenzen sind weiterhin potenziell personenbezogen. Fristen, Anonymisierung und eine kontrollierte Bereinigung sind vor dem Produktivbetrieb mit der Hochschule festzulegen; eine unbegrenzte Aufbewahrung wird nicht vorausgesetzt.
- Die Anwendung verhindert normale Änderungen am Log. Ein zusätzlicher Schutz gegen direkte Datenbankmanipulation ist eine gesonderte Betriebsentscheidung; der Entwurf behauptet keine Manipulationssicherheit.

## Ablaufbenachrichtigungen und Versandwarteschlange

Die Frist bezieht sich auf den anerkannten Nachweis, nicht auf das bloße Upload-Datum eines PDFs. Bei mehreren gültigen Nachweisen derselben Person und Einweisung bestimmt der am längsten gültige nicht widerrufene Nachweis das maßgebliche Ablaufdatum. Ein neuer anerkannter Abschluss kann dadurch eine vorgemerkte Erinnerung überflüssig machen.

| Tabelle | Wesentliche Felder | Regeln |
|---|---|---|
| `mail_settings` | `id`, `enabled`, `host`, `port`, `transport`, `username`, `secret_ciphertext`, `from_name`, `from_address`, `reply_to`, `updated_at`, `updated_by_account_id`, `last_test_at`, `last_test_result` | Eine aktive Konfiguration; Änderung nur durch System-Admin; Transport `starttls` oder `tls`; Zertifikatsprüfung verpflichtend |
| `notification_rules` | `id`, `training_id`, `enabled`, `threshold_days_json`, `send_after_local_time`, `timezone`, `updated_at`, `updated_by_account_id` | Eine globale Regel ohne `training_id`, höchstens eine Abweichung je Einweisung; eindeutige Indizes für beide Fälle; sortierte, unterschiedliche Vorwarnstufen 1–365 Tage; Standard `[30]`, ab 08:00 Uhr, `Europe/Berlin` |
| `notification_jobs` | `id`, `person_id`, `training_id`, `effective_expires_on`, `threshold_days`, `status`, `planned_at`, `cancelled_at`, `outbox_id` | Eindeutig auf Person, Einweisung, Ablaufdatum und Vorwarnstufe; Status `queued`, `sent`, `cancelled` oder `failed`; Relation zur Outbox eindeutig |
| `mail_outbox` | `id`, `recipient_account_id`, `recipient_email`, `template_key`, `payload_ciphertext`, `message_id`, `status`, `attempt_count`, `next_attempt_at`, `lease_token`, `lease_until`, `created_at`, `sent_at`, `last_error_code` | Dauerhafte Queue auch für Verifizierung/Reset nutzbar; Status `queued`, `sending`, `sent`, `failed`, `cancelled`; Message-ID eindeutig; begrenzte Reservierung gegen parallelen Versand |

SMTP-Geheimnisse und sensible Queue-Nutzdaten werden verschlüsselt gespeichert. Der Schlüssel liegt in der lokalen Laufzeitkonfiguration außerhalb des Git-Repositories und muss mitgesichert werden. Ein leeres Passwortfeld im Backend bedeutet keine Änderung; Entfernen und Ersetzen sind ausdrückliche Aktionen. Protokolle enthalten weder Schlüssel noch Tokens, Mailtexte oder SMTP-Passwörter.

### Planungs- und Versandablauf

1. Ein einzelner stündlicher Prozess liest die Backend-Regeln und die aktuelle Zeit in der eingestellten Zeitzone. Außerhalb des Versandzeitfensters werden keine Erinnerungen versendet. Eine verpasste Prüfung wird beim nächsten Lauf nachgeholt.
2. Für aktive Personen mit bestätigter Mailadresse das maßgebliche Ablaufdatum berechnen. Nur noch gültige, anerkannte Nachweise berücksichtigen. Liegt es innerhalb des Vorwarnfensters, wird die dringendste fällige, noch nicht eingeplante Stufe gewählt. Nach längerer Unterbrechung werden ältere überholte Stufen nicht zusätzlich versendet.
3. `notification_jobs`, `mail_outbox` und das Audit-Ereignis in einer Transaktion anlegen. Der eindeutige Schlüssel verhindert doppelte Planung auch bei konkurrierenden Prozessen. Eine neue Regel oder SMTP-Aktivierung darf keine unkontrollierte Neuplanung bereits versendeter Stufen auslösen.
4. Der Versandprozess reserviert fällige Einträge atomar mit Ablaufzeit und eindeutiger Reservierungskennung. Nach einem Absturz dürfen nur abgelaufene Reservierungen erneut übernommen werden. SMTP-Aufrufe finden außerhalb langer Datenbanktransaktionen statt.
5. Unmittelbar vor Versand Kontostatus, bestätigte Empfängeradresse, aktive Regel und weiterhin bestehende Verlängerungsnotwendigkeit erneut prüfen. Bei Verlängerung, Widerruf, Löschung oder geänderter Empfängeradresse den alten Auftrag abbrechen und gegebenenfalls einen aktuellen Auftrag planen. Beim Kontolöschen noch offene Nachrichten vor dem Entfernen der Referenz abbrechen.
6. SMTP-Annahme als `sent` speichern und die zugehörige Erinnerung abschließen. Fehler bereinigt protokollieren; standardmäßig insgesamt höchstens 5 Versuche mit 1, 5, 30 und 120 Minuten Abstand. Dauerhafte Fehler werden zur manuellen Prüfung als `failed` markiert. Veraltete Nachrichten werden auch vor einem erneuten Versuch verworfen.

SMTP erlaubt bei einem Abbruch nach Serverannahme keine allgemeine Garantie exakt einer Zustellung. Stabile Message-IDs und fachliche Deduplizierung begrenzen Doppelversand, ersetzen aber keine Zustellbestätigung. Bei deaktiviertem Versand erfolgen keine SMTP-Aufrufe; nach Aktivierung werden nur noch relevante Erinnerungen nachgeholt. Weitere transaktionale E-Mails dürfen durch diese Einstellung nicht als erfolgreich versendet gemeldet werden.

Zusätzliche Audit-Aktionen: `mail_settings.changed`, `notification_rule.changed`, `mail.test_requested`, `mail.test_sent`, `notification.queued`, `notification.cancelled`, `mail.sent` und `mail.failed`. Änderungen an Geheimnissen werden nur als geändert/entfernt protokolliert. Outbox-Indizes sind für Status plus Fälligkeit, Reservierungsablauf und Empfängerkonto vorzusehen. Aufbewahrung und Bereinigung der Mailmetadaten sind vor dem Produktivbetrieb festzulegen.

### Mehrere Web-Worker

Alle Worker nutzen dieselbe lokale SQLite-Datenbank mit WAL, aktivierten Fremdschlüsseln, `busy_timeout` von zunächst 5 Sekunden und kurzen Schreibtransaktionen. Mailversand und Scheduler gehören nicht in den Startpfad der Flask-App. Die gemeinsame Datenbank verwaltet Sitzungen und die Queue; prozesslokale Speicherlisten sind dafür ungeeignet. Bei anhaltenden Schreibkonflikten auf PostgreSQL umstellen und die Migration gesondert testen. Der Betriebsplan schlägt zunächst zwei Web-Worker und einen zeitweise aktiven Versandprozess vor.

## Interner Chat, Lesestatus und verzögerte Info-Mails

| Tabelle | Aktueller Inhalt und Regeln |
|---|---|
| `conversations` | Nutzerkonto, Ersteller/Creation-Key, Zeiten, optionaler alter Betreff/Kontext und `merged_into_id`; genau ein aktiver Verlauf je Nutzer, alte Gesprächs-IDs als Alias erhalten |
| `conversation_members` | Logische Nutzerseite mit Konto und Teamseite mit NULL-Konto, je Gespräch/Art eindeutig; `episode_number` steigt erst nach vollständiger Lektüre vor der nächsten neuen Nachricht |
| `chat_messages` | Gespräch, eindeutige serverseitige Folge, logische Absenderseite, tatsächlicher `sender_account_id`, Client-ID, Text/Zeit, optionale alte Herkunft; atomar und unschädlich wiederholbar |
| `chat_message_receipts` | Nachricht/Empfängerseite als zusammengesetzter PK, nullable `read_at`, erste lesende Person `read_by_account_id`; pro Nachricht genau die Gegenseite, Teamstatus gemeinsam |
| `chat_notification_jobs` | Empfängerseite, explizites Empfängerkonto, Phase, erste ungelesene Nachricht, Fälligkeit, eindeutiger Outboxbezug, Benachrichtigung/Phasenabschluss; eindeutig auf Seite/Phase/Konto |
| `system_settings.chat_settings` | Revision, optionale Team-Mailempfänger `contact_ids`, `mail_enabled` und Frist; keine Zusatz-Settings-Tabelle. Keine Auswahl bedeutet alle aktuell berechtigten Team-Mailempfänger; Auswahl steuert nicht den Chat-Zugriff |

Nutzerzugriff nur auf eigenen Verlauf, Teamzugriff über aktuelle Matrix/Konto-Leserechte. Rolle oder Kontaktliste allein erzeugen keine zusätzliche persönliche Mitgliedschaft. Rollen-/Rechteentzug, Pflichtpasswortwechsel und Kontosperren unterbinden Zugriff beziehungsweise Mailplanung sofort bei erneuter Prüfung. Terminal enthält keine Chat-Routen.

Lesebestätigungen benötigen signierte sitzungsgebundene Tickets und CSRF; gesamte Quittungsmenge vor Mutation validieren. Client meldet Fokus und echte Sichtbarkeit innerhalb des Scrollbereichs. Erstes `read_at`/Leserkonto bleibt bestehen. Teamlektüre gilt gemeinsam, mehrere Geräte verwenden dieselbe Quittung. Hintergrund/GET/Inbox/Mail-Link setzen nichts gelesen und Polling verlängert keine Sitzung. Die Browsermeldung belegt keine menschliche Wahrnehmung.

Mailphase und Frist richten sich nach der ältesten noch ungelesenen Nachricht. Teilweises Lesen aktualisiert ausstehende Referenz/Fälligkeit; weitere Nachrichten starten die Frist nicht neu. Ein Job je Empfängerkonto/Seite/Phase, zusätzliche Teamempfänger getrennt, Teamlektüre beendet ausstehende Hinweise aller Empfänger. Vor jedem Versuch aktive Konten, verifizierte Adresse, aktuellen Zugriff, Empfängerauswahl, Aktivierung und Lesestand prüfen. Inhalte bleiben aus Mail und Audit; Link führt nach Login zur konkreten Nachricht. Bereits an SMTP übergebene Mails können nicht zurückgerufen werden.

Audit hält IDs, Akteur, Zeitpunkt und Ergebnis. SQLite-Schreibtransaktionen serialisieren Sequenzen, Quittungen, Phase und Audit. Chatdaten werden nicht automatisch gelöscht. Konten mit Nachrichten-, Mitglieds-, Leser- oder Chat-Mailhistorie sind vor einfacher physischer Löschung geschützt. Aufbewahrung und kontrollierte Bereinigung vor Pilot festlegen; Datenbank und Konfiguration gemeinsam sichern.

## Beziehungen im Überblick

```mermaid
erDiagram
    organization_units ||--o{ study_programs : contains
    organization_units ||--o{ people : groups
    study_programs o|--o{ people : assigns
    people ||--o| user_accounts : has
    people ||--o{ nfc_tags : owns
    user_accounts ||--o{ account_tokens : receives
    user_accounts ||--o{ sessions : opens
    stations o|--o{ sessions : binds
    stations ||--o{ station_certificates : registers
    trainings ||--o{ training_versions : versions
    training_versions ||--o{ training_pages : contains
    training_versions ||--o{ training_attempts : attempted
    people ||--o{ training_attempts : starts
    training_attempts ||--o{ page_progress : tracks
    people ||--o{ certificates : submits
    trainings ||--o{ certificates : accepts
    people ||--o{ training_records : holds
    trainings ||--o{ training_records : qualifies
    certificates o|--o| training_records : supports
    training_attempts o|--o| training_records : produces
    equipment o|--o{ activities : offers
    activities ||--o{ activity_requirements : requires
    trainings ||--o{ activity_requirements : satisfies
    user_accounts o|--o{ audit_events : acts
    stations o|--o{ audit_events : acts
    trainings o|--o| notification_rules : overrides
    people ||--o{ notification_jobs : receives
    trainings ||--o{ notification_jobs : expires
    notification_jobs o|--|| mail_outbox : queues
    user_accounts o|--o{ mail_outbox : receives
    conversations ||--|{ conversation_members : includes
    user_accounts o|--o{ conversation_members : participates
    conversations ||--o{ chat_messages : contains
    conversation_members ||--o{ chat_messages : sends
    chat_messages ||--|{ chat_message_receipts : tracks
    conversation_members ||--o{ chat_message_receipts : reads
    conversations ||--o{ chat_notification_jobs : notifies
    conversation_members ||--o{ chat_notification_jobs : receives
    chat_notification_jobs o|--o| mail_outbox : queues
```

Das Diagramm zeigt die wichtigsten Beziehungen; optionale Quellen und Akteure werden zusätzlich durch die beschriebenen fachlichen Regeln geprüft.

## Indizes, Löschung und Migrationen

- Eindeutige Indizes: normalisierte E-Mail, Konto je Person, NFC-UID, Einweisungscode, Tätigkeitsschlüssel, Einstellungsschlüssel, Domain, Token-Digest und Sitzungs-Digest sowie die beschriebenen zusammengesetzten Schlüssel.
- Suchindizes: Person und Einweisung bei Nachweisen, Ablaufdatum und Widerruf, Zertifikats-Prüfstatus, Einweisungszuweisungen und Kontostatus. Audit-Ansichten benötigen Indizes für Zeitpunkt, Akteur mit Zeitpunkt, Ziel mit Zeitpunkt, Aktion mit Zeitpunkt und Vorgangskennung.
- SQLite-Fremdschlüsselprüfung muss für jede Verbindung aktiviert sein. Versionen und Nachweise dürfen nicht durch Kaskaden unbemerkt verschwinden. Vorhandene Verwendungen blockieren das physische Löschen; Archivierung beziehungsweise Deaktivierung bleibt der Regelfall.
- Ein späterer Kontolöschvorgang muss Sitzungen und Tokens widerrufen, NFC-Tags sperren und die festgelegten Regeln für Profile und Nachweise anwenden. Audit-Akteursreferenzen verwenden `SET NULL` statt `CASCADE`; erforderliche Aufbewahrung und Anonymisierung werden gesondert umgesetzt.
- Schemaänderungen erfolgen ausschließlich über nachvollziehbare Migrationen. Datenbank und private PDF-Ablage sind konsistent zu sichern; Wiederherstellung und Migration werden mit Testdaten geprüft.

## Prüfung bei der Implementierung

Zu prüfen sind insbesondere eindeutige UIDs und E-Mails, die Zuordnung Studiengang/Fakultät, Versionsbindung des Fortschritts, einmaliger Tokenverbrauch, wiederholbare Abschlüsse, doppelte Abschlussanfragen, Zertifikatslöschung mit Widerruf sowie Audit-Rollback bei Schreibfehlern. Ein Rollenwechsel muss alte und neue Rolle erfassen. Konto- und Zertifikatslöschung müssen den berechtigten Audit-Verlauf erhalten. Protokollfilter dürfen keine fremden oder geschützten Datensätze offenlegen und keine Geheimnisse enthalten.

Für Ablaufmails zusätzlich Fristgrenzen, Zeitzone, Ersatznachweise, Verlängerung unmittelbar vor Versand, deaktivierte Regeln/SMTP, Kontolöschung, geänderte Mailadresse, konkurrierende Planer, Wiederanlauf nach Ausfall, abgelaufene Reservierungen und SMTP-Fehler prüfen. Mehrere Web-Worker dürfen keine doppelten Aufträge erzeugen; Zugangsdaten und Mailnutzdaten dürfen in keiner Logausgabe erscheinen.

Für Chats beide Kommunikationsrichtungen, fremde Gesprächs- und Kontextzugriffe, gefälschte Lesebestätigungen sowie Sichtbarkeit/Fokus auf mehreren Geräten prüfen. Hintergrundabrufe und Inbox-Ansichten müssen ungelesen bleiben. Fristgrenze, teilweises Lesen, Lesen während der Queue-Wartezeit, Bündelung, neue Phase nach vollständigem Lesen, Friständerung, deaktivierter Versand, Rollenwechsel und parallele Planung dürfen keine verfrühten oder doppelt geplanten Hinweise auslösen. Der direkte Link muss nach Login zum berechtigten Vorgang führen; fremde Rücksprung-URLs sind abzulehnen.

Dieser Entwurf dokumentiert den vollständigen Zielumfang. Kontenmodell, Portalabläufe und frühe Kontomailqueue mit Migration 0002 und lokalen Tests sind enthalten; die übrigen Modelle und fachlichen Laufzeitprüfungen stehen noch aus. Die Reihenfolge ist in der [Roadmap](Roadmap.md) festgehalten.
