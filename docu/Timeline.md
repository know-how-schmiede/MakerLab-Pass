# Timeline

[README](../README.md) · [Projektdokumentation](MakerLab-Pass_Projektdokumentation.md) · [Roadmap](Roadmap.md) · [Datenbank](Datenbank.md) · [Betrieb](Betrieb.md) · [Design-Guide](Design-Guide.md)

**Aktuelle Version:** 0.5.20

Diese Timeline dokumentiert tatsächliche Änderungen. Neue Einträge stehen immer direkt unter dieser Einführung, vor allen älteren Einträgen. Auch bei mehreren Einträgen am selben Tag steht die neueste Änderung zuerst. Jeder Eintrag nennt Datum, Projektversion, Änderungen und gegebenenfalls offene Prüfungen. Geplante Arbeit gehört in die [Roadmap](Roadmap.md).

## 8. Dezember 2026 — Version 0.5.20 — PC/SC-Lesedienst und erster echter CR393-Test

- Nutzer meldet CR393 und CR392AC als vorhanden und priorisiert deren Betrieb. CR393 am Windows-11-PC, zwei Tag-IDs mit NFC Tools ohne manuell installierten Spezialtreiber gelesen; URL-Schreiben scheiterte. Tagtyp, Fehlertext und Schreibfehlerursache offen. Für den MakerPass-Ablauf ist UID-Lesen ausreichend. Windows als erster Entwicklungsanschluss empfohlen; endgültiger Terminalanschluss bleibt offen.
- Direkte PC/SC-Anbindung in `tools/nfc_reader.py`, optionale Reader-Abhängigkeit pyscard 2.3.2 separat vom Server. Reader auflisten und exakten kontaktlosen Namen auswählen; keine automatische Wahl der ersten Schnittstelle. Diagnose offline, UID nur bei ausdrücklichem Diagnoseparameter anzeigen. Ausschließlich UID-Abfrage, Status-/Längenprüfung und Freigabe der Kartenverbindung.
- Dauerauflage deduplizieren, direkt erkannten Tagwechsel verarbeiten, denselben Tag erst nach bestätigtem Abheben wieder melden. Lese-, Reader- und Übermittlungsfehler erzeugen keine Offline-Warteschlange oder automatische spätere Wiedergabe. Bestehenden mTLS-Adapter für Scans verwenden; keine Richtung senden. Kommen/Gehen bleibt ausdrückliche Terminalbedienung. Kein Portal-/Terminaldienst, Treiber oder Taginhalt verändert.
- Optionale Bibliothek in der lokalen Projektumgebung installiert. PC/SC zeigt kontaktlose und EMV-Schnittstelle sowie die separate YubiKey-Schnittstelle. Nutzer schließt NFC Tools und legt einen Tag auf: `Generic Contactless Card Reader 0` liest erfolgreich 7 Byte UID, Exit-Code 0. Echte Halteprüfung über drei Sekunden: genau ein Scan. Keine UID ausgegeben und keine Serververbindung oder Buchung ausgelöst. Die erfolglose erste Probe ohne erkannten Tag wird dadurch als offener Hardwarefehler nicht fortgeführt.
- 16 synthetische Readerprüfungen erfolgreich: UID-Kommando, Status/Längen, Freigabe bei Fehler, eindeutige Readerwahl, CLI/Datenschutz, gehaltene/gewechselte Tags, Readerausfall/Wiederkehr, keine Wiederholung fehlgeschlagener Übermittlung, Zeitlimit und mTLS-Scanübergabe. Arbeitsanweisung, NFC-Prüfplan, Betrieb und Installationshinweise fortgeschrieben. Schema bleibt 0017; keine neue Serverabhängigkeit.
- Zusätzlich 22 bestehende Stationsprüfungen, ein echter lokaler mTLS-Test und 27 Betriebs-/Kioskprüfungen erfolgreich (zusammen 39 Pythonprüfungen einschließlich der neuen Readerfälle). Dokumentationsprüfung und Whitespaceprüfung erfolgreich.
- Nutzer bestätigt ausdrücklich: bisher nur HTTP-Testinstallation; als nächster abhängiger Schritt getrennte HTTPS-Terminalverbindung mit registriertem Stationszertifikat nötig. Offen: zweiter Tag, CR392AC und Vergleich derselben Tags, reale Kartenzuordnung sowie Windows → registrierte mTLS-Station → bewusste Kommen-/Gehen-Buchung, Abziehen/Wiederanschließen und Rechner-/Dienstneustart an echter Hardware. Endgültiges Linux-/LXC-Terminal separat abnehmen. Kein reales Serverupdate oder produktiver Readerdienst eingerichtet; keine unbelegte Gesamtabnahme ableiten.

## 6. Dezember 2026 — Version 0.5.19 — Individuelle Team-Lesebestätigung für Admin-Absender

- Nutzer präzisiert: Nur Nachrichten, die ein Admin oder Super-Admin an MakerLab sendet, bekommen einen individuellen Lesestatus je berechtigtem Teamkonto. Nachrichten anderer Absender bleiben gemeinsam bestätigt. Modus beim Senden aus der tatsächlichen Rolle und Team-Empfängerseite speichern; spätere Rollenwechsel wirken nicht rückwirkend.
- Eigene Bestätigung in Nachricht, Seitenleiste, Ungelesen-Zähler und Polling verwenden. Lesen durch A bestätigt B nicht. Empfangene Admin-Nachrichten zeigen Von dir gelesen; der Absender erhält bei erster fremder Teamlesung Von einem Teammitglied gelesen. Teamantworten bleiben ihrem persönlichen Empfänger zugeordnet.
- Signierte Lesetickets an Konto und konkrete Sitzung gebunden; wiederverwendbare Sitzungsnummer allein genügt nicht. Sicht-/Fokusmeldung, CSRF und aktuelle Rechte weiterhin erforderlich. Persönliche Lesung, erste Lieferbestätigung und Audit atomar, parallele/wiederholte Bestätigungen idempotent. Endgültiges Löschen entfernt persönliche Quittungen mit.
- Mailhinweise bei Admin-Absendern pro Empfänger nach dessen eigenem Lesestand fortführen, bei anderen Absendern gemeinsames Verhalten erhalten. Lesen durch A beendet keinen offenen Hinweis von B; neuer ungelesener Zugang nach eigener erledigter Episode wieder vorbereitbar. Kein echter Mailversand eingerichtet oder ausgelöst.
- Migration 0017 ergänzt chat_messages.individual_team_reads und chat_reader_receipts. Altbestand anhand aktueller Absenderrolle klassifizieren, nur konkret bekannten früheren Erstleser übernehmen. Nachrichten und vorhandene gemeinsame Quittungen erhalten; fehlende individuelle Altnachweise bleiben ungelesen.
- Zehn neue Fachfälle zu beiden Adminrollen, anderen Absenderrollen, Rollenwechsel, Ticketisolation/Fokus/Audit-Rollback, Rechteentzug, Mailjobs, parallelen Sitzungen, Löschung, persönlicher Teamantwort und befülltem Upgrade erfolgreich. Browser bei 1440/390 px: A liest, B bleibt ungelesen in Nachricht/Poll/Zähler, B bestätigt erst bei eigener sichtbarer Ansicht; normale Nutzernachricht bleibt gemeinsam gelesen. Acht Bilder in [Chat und Nachrichten](Chat-und-Nachrichten.md), zweiter Leser Desktop und erster Leser mobil visuell geprüft.
- Dokumentationsprüfung mit 98 Dokumenten und 738 lokalen Verweisen, JavaScript-Syntaxprüfung und git diff --check erfolgreich. Zentrale Version 0.5.19, Schema 0017. Keine neue Abhängigkeit oder reale Installation, Konten, Chats oder Mailkonfiguration verändert. Reales Update und Nutzerabnahme offen.

## 6. Dezember 2026 — Version 0.5.18 — Persönliches Menü und Verwaltung in getrennten Zeilen

- Auf Nutzerwunsch persönliche Funktionen in die obere und berechtigte Verwaltungsaufgaben in die untere Menüzeile aufgeteilt, sichtbar mit Persönlich/Verwaltung beschriftet. Leere Verwaltungszeile entfällt. Kompakte Verwaltungsabstände halten auf dem Desktop sieben Einträge in der zweiten Zeile; mobil innerhalb der Gruppen umbrechen.
- Eigene Einweisungen, Zertifikate, Fristen, Anwesenheit und Nachrichten oben. Konten, Module, Zertifikatsprüfung, Teamfristen/-besuche, Team-Postfach und Einstellungen unten. Vorhandene Matrixrechte behalten; delegierte Aufgaben auch bei anderen Rollen anzeigen. Modulverwaltung markiert jetzt ihren eigenen Verwaltungseintrag statt Meine Einweisungen.
- Eigene und Teamansichten nutzen bestehende Scope-Routen mit passender aktiver Markierung. Persönlicher Chat bleibt beim Zurückgehen persönlich, Umschalten ins Team-Postfach bleibt möglich. Ungelesen-Zähler nach Kontext getrennt, auf Poll-/Leserückmeldungen gemeinsam aktualisiert. API-Gesamtzahl unverändert, zusätzliche eigene/Team-Zähler ohne neue Schreiblogik.
- 287 Pythonprüfungen einschließlich sechs neuer Fälle zu Rollen, Scope-Zielen/Markierung, dynamischen Matrixrechten, isolierten Ungelesen-Zählern/Leseschritten, gesperrten Einrichtungspfaden und Sprachen erfolgreich. Lokaler Browser mit drei synthetischen Konten bei 1440/1024/390 px: Zeilenposition, Rollenmenüs, Tastaturfolge, eigene/Teamfristen und -anwesenheit, Modulmarkierung, persönliche/Teamnachrichten mit Live-Zählern und Englisch/Deutsch. Zehn Bilder in [Konten und Anmeldung](Konten-und-Anmeldung.md), Admin Desktop/Mobil visuell geprüft. Dokumentationsprüfung mit 98 Dokumenten und 723 lokalen Verweisen sowie git diff --check erfolgreich.
- Zentrale Version 0.5.18, Schema unverändert 0016, keine neue Abhängigkeit. Keine reale Installation, Konten oder Nachrichten verändert. Reale Übernahme und Nutzerabnahme offen.

## 6. Dezember 2026 — Version 0.5.17 — Auf- und Zuklappen der Module bestätigt

- Nutzer bestätigt: Module auf- und zuklappen funktioniert. Diese Funktion als im Nutzerbetrieb bestätigt dokumentiert.
- Keine gesonderte Bestätigung der Standardzustände, Reihenfolge, Tastatur-/Mobilbedienung oder Direktlinks und keine genaue neue Betriebsrevision/Schemaausgabe übermittelt. Weitere Nachtests bleiben separat offen. Version bleibt 0.5.17; keine Codeänderung erforderlich.

## 6. Dezember 2026 — Version 0.5.17 — Reihenfolge und Klappbereiche für Meine Einweisungen

- Auf Nutzerwunsch feste Reihenfolge: Deine Nachweise, Verfügbare Module, Deine Durchläufe, Archivierte Einweisungen. Jeden Bereich einzeln auf-/zuklappbar umgesetzt. Standard: Nachweise und Module offen, Durchläufe und Archiv geschlossen; keine gespeicherte Klapppräferenz. Leeres Archiv mit Hinweis anzeigen.
- Native Details-/Summary-Bedienung mit Tastaturfokus. Direktlinks zu Nachweisen, Modulen und Archivhinweisen öffnen den passenden Bereich automatisch, auch bei erneutem Klick auf denselben Link nach manuellem Zuklappen. Inhalte und Fortschritt unverändert.
- 27 bestehende Nachweis-, Archiv-, Portal- und Sprachprüfungen erfolgreich. Lokaler Browser bei 1440/390 px: Reihenfolge/Standards, unabhängige Maus-/Tastaturbedienung, Neuladen, direkte/wiederholte Archivlinks, Modulziel, leeres Archiv sowie native Bedienung bei deaktiviertem JavaScript. Vier neue synthetische Aufnahmen in [Einweisungen](Einweisungen.md), Standard Desktop und geschlossene Mobilansicht visuell kontrolliert.
- Version bleibt 0.5.17, Schema unverändert 0016, keine neue Abhängigkeit. Keine reale Installation oder echten Konten/Nachweise geändert. Übernahme und Nutzerabnahme der Anzeigeänderung offen.

## 6. Dezember 2026 — Version 0.5.17 — Nutzerbestätigung und Korrektur der Modularchivierung

- Nutzer bestätigt funktionierende Modulfilter, tabellarische Modulverwaltung und richtige Menümarkierung. Archivhinweise als zu ausführlich gemeldet; Screenshot zeigt fehlendes Grundfeld im Abschnitt Modul archivieren. Keine genaue neue Betriebsrevision oder Schemaausgabe mitgeteilt.
- Archivhinweis auf Einweisung, Grund und einen kurzen nächsten Schritt reduziert. Bereits gültige aktuelle Fassung, Zugangspause und fehlender Ersatz bleiben erkennbar. Grund ist unveränderter Klartext des Teams.
- Eigenes Pflichtfeld mit 1–1000 Zeichen direkt bei Modul archivieren ergänzt. Serverseitige Prüfung, offener Fehlerabschnitt und erhaltene Eingaben; Version/Modulzuordnung der Rückanzeige prüfen. Modulgrund atomar mit Status und Revisionsschritt speichern. Wiederholte Archivierung überschreibt ihn nicht; Auditfehler rollt alle Werte zurück. Alle Editorformulare haben explizite Zielrouten, damit die Modul-Fehlerseite keine andere Aktion fehlleitet.
- Migration 0016 ergänzt trainings.archive_reason mit leerem Altwert; bereits vorhandene Versionsgründe aus 0015 bleiben erhalten. Bei archiviertem Modul hat dessen Grund im Nutzerhinweis Vorrang, ohne den Versionsgrund umzuschreiben. Gespeicherten Modulgrund im Editor schreibgeschützt anzeigen.
- 281 Pythonprüfungen einschließlich vier neuer Fälle für Pflichtfeld/Fehler, Speicherung/Priorität/Nachweiserhalt, Rechte/CSRF/Rollback und befülltes Upgrade von 0015 auf 0016 erfolgreich. Lokaler Browser bei 1440/390 px: gekürzte Hinweise, Versionsgrund, Modulpflichtfeld, Modularchivierung, schreibgeschützter Grund und korrekter Nutzerhinweis. Zwölf aktuelle synthetische Aufnahmen in [Einweisungen](Einweisungen.md); Modulgrund Desktop und kompakter Nutzerhinweis mobil visuell geprüft. Dokumentationsprüfung mit 98 Dokumenten und 696 lokalen Verweisen sowie git diff --check erfolgreich.
- Version bleibt 0.5.17, Schema jetzt 0016. Keine reale Installation, Konten oder Nachweise geändert. Übernahme und Nutzerabnahme der gekürzten Hinweise und des Modulgrunds offen.

## 6. Dezember 2026 — Version 0.5.17 — Archivierungsgrund und persönliche Archivhinweise

- Pflichtfeld Archivierungsgrund direkt vor Diese Version archivieren, mit Hinweis auf Anzeige bei betroffenen Teilnehmenden. 1–1000 Zeichen serverseitig validieren, Fehlertext/Entwurf erhalten, gültigen Grund atomar mit Archivstatus/Revision speichern. CSRF, training.manage und Revisionsschutz erhalten. Grund im archivierten Editor schreibgeschützt; Kopien starten ohne alten Grund.
- Meine Einweisungen zeigt persönliche Archivhinweise mit Titel, Sprache, Version und Originalgrund. Eigene Durchläufe/Nachweise und zugewiesene frühere öffentliche Fassungen berücksichtigen; fremde Historien und private Entwürfe auslassen. Texte escapen, Zeilenumbrüche erhalten. Markierungen in Durchläufen/Nachweisen, Hinweis auf der Übersicht und beim geöffneten archivierten Durchlauf.
- Mögliche Inhaltsänderung/Wiederholung erklären; Link zu aktuellen Fassungen desselben aktiven Moduls, ohne Ersatz oder bei Zugangspause Kontakt-Hinweis. Gültigen aktuellen Nachweis erkennen. Keine automatische neue Teilnahme, Fortschrittsübernahme, Nachrichtenzustellung oder Entwertung bestehender Nachweise. Offene archivierte Durchläufe zeigen Archiviert; sie bleiben gesperrt.
- Migration 0015 ergänzt nur training_versions.archive_reason mit leerem Standard für vorhandene Zeilen. Ältere Archivierungen ohne Grund und ganze Modularchivierung passend kennzeichnen. 277 Pythonprüfungen einschließlich acht neuer Fälle für Pflichtgrund, Stale-/CSRF-/Rechteprüfung, Idempotenz, eigene Historie, Ersatzfassung, Zugangspause, gültigen aktuellen Nachweis, Legacy-/Entwurfsisolation, Audit-Rollback und befülltes datenerhaltendes Upgrade erfolgreich.
- Lokaler Browser bei 1440/390 px mit drei synthetischen Konten: Grund eingeben, speichern und schreibgeschützt ansehen, betroffene abgeschlossene/offene Teilnahme, erhaltenes OK, Übersichtshinweis, alte Fassung ohne Grund/Ersatz, Englisch/Deutsch und neuer Durchlauf ohne gelesene Seiten. Acht Bilder in [Einweisungen](Einweisungen.md), persönliche Desktopansicht und Mobilansicht ohne Ersatz visuell geprüft. Keine fehlenden Labels, defekten Bilder oder horizontaler Seitenüberlauf.
- Dokumentationsprüfung mit 98 Dokumenten und 688 lokalen Verweisen sowie git diff --check erfolgreich. Zentrale Version 0.5.17, Schema 0015, keine neue Abhängigkeit. Keine reale Installation, echten Konten oder Nachweise verändert. Reales Schema-Update und Nutzerabnahme offen.

## 6. Dezember 2026 — Version 0.5.16 — Modulfilter, Teiltextsuche und Sortierung

- Kombinierbare GET-Filter für Sprache, genaue Version und effektiven Tabellenstatus. Gemeinsame Teiltextsuche über Titel oder Code, ohne Beachtung der Groß-/Kleinschreibung und mit Unicode-Normalisierung; Prozent/Unterstrich bleiben wörtliche Suchzeichen.
- Sortierung nach allen sechs Datenspalten, auf-/absteigend, Versionsnummer numerisch. Unbekannte Änderungsdaten immer zuletzt, Gleichstände stabil. Standard Code aufsteigend mit bisheriger Sprach-/Versionsreihenfolge.
- Filterauswahl aus dem gesamten Bestand, ausgewählte Werte und Suchtext in URL/Formular erhalten. Treffer/Gesamtzahl, eigene Meldung bei keinen Treffern und Filter zurücksetzen. Bestehende Menümarkierung, Erstell-/Bearbeitungszugänge und training.manage erhalten; keine GET-Mutation oder JavaScript-Pflicht.
- 269 Pythonprüfungen einschließlich fünf neuer Fälle erfolgreich: kombinierte Filter, Titel-/Codesuche, Unicode und wörtliche Sonderzeichen, Sortierung einschließlich 1/2/10 und fehlender Daten, Leermenge/Reset sowie Parametergrenzen, Rechte und unveränderte Daten. Browser bei 1440/390 px mit synthetischen Konten: Kombination/Neuladen, Suche, numerische Richtung, Archivstatus, Reset, Deutsch/Englisch und Teilnehmerabweisung. Sechs Bilder in [Einweisungen](Einweisungen.md), Übersicht Desktop und gefilterte Mobilansicht visuell kontrolliert. Dokumentationsprüfung mit 96 Dokumenten und 672 lokalen Verweisen sowie git diff --check erfolgreich.
- Zentrale Version 0.5.16, Schema unverändert 0014, keine neue Abhängigkeit. Keine reale Installation oder echten Konten verändert. Reale Übernahme und Nutzerabnahme offen.

## 6. Dezember 2026 — Version 0.5.15 — Tabellarische Modulverwaltung und Menüzuordnung

- Modulverwaltung, Erstellformular und Editor markieren Meine Einweisungen; Konten bleibt bei der Kontoverwaltung aktiv. Die falsche Zuordnung aller /admin/training-Seiten zu Konten entfernt.
- Übersicht als Tabelle mit Modulcode, Modultitel, Sprachkürzel, Version, letzter Änderung, Status und Bearbeiten. Eigene Zeile pro Sprach-/Versionsfassung, Code als eindeutiger fachlicher Modulschlüssel; interne IDs/Nachweise unverändert. Archivierte Module erkennbar, leere Liste mit Hinweis, mobile Tabelle seitlich verschiebbar.
- Neues Modul erstellen öffnet eigenes Formular. training.manage, CSRF, Standardbedingungen und atomarer Audit erhalten; doppelte Codes und ungültige Eingaben mit Fehler und erhaltenen Werten behandeln. POST auf der bisherigen Listenroute weiterhin unterstützt. Neue Version/Sprache und Modularchivierung in den Editor übernommen; geöffnete Version beim Kopieren vorausgewählt.
- Letzte Änderung aus erfolgreichen Inhalts-/Versions-, PDF-/Anlagen-Audits und Modularchivierung, Anzeige in Europe/Berlin. Keine Fortschrittsaktionen mitzählen. Vorhandenes Veröffentlichungsdatum als Ersatz, sonst —; keine erfundenen Zeitpunkte oder GET-Mutationen.
- 264 Pythonprüfungen erfolgreich, darunter vier neue Fachprüfungen für Tabelle/Menü, Erstellen/Duplikate, Datums-/Statusdarstellung und Rechte/CSRF/Audit-Rollback. Desktop-/Mobilbrowser bei 1440/390 px: deutscher Tabellenzugang, sieben Spalten, seitliches Scrollen, separates Formular, neuer Entwurf/Editor, doppelter Code, kopierte Sprachfassung, Englisch und Teilnehmerabweisung. Acht Bilder in [Einweisungen](Einweisungen.md), Tabelle Desktop und Erstellformular mobil visuell kontrolliert. Dokumentationsprüfung mit 96 Dokumenten und 658 lokalen Verweisen sowie git diff --check erfolgreich.
- Zentrale Version 0.5.15, Schema bleibt 0014; keine neue Abhängigkeit. Keine reale Installation oder echten Konten verändert. Reale Übernahme und Nutzerabnahme offen.

## 6. Dezember 2026 — Version 0.5.14 — Kompaktere Zeilen im Footer

- Nutzer akzeptiert die Linkblöcke und ihren gegenseitigen Abstand, wünscht aber deutlich kleinere Zeilenabstände. Mindesthöhe der Linkzeilen von 44 auf 26 px reduziert, Zeilenhöhe auf 1,5 gesetzt. Abstände zwischen den Blöcken unverändert.
- Öffentliche und angemeldete Ansicht bei 1440/1024/768/390/320 px erneut im lokalen Browser geprüft: kein Überlauf, Linkgruppen und Tastaturfokus erhalten. Desktop-/Mobilbilder aktualisiert und visuell kontrolliert; Dokumentationsprüfung und git diff --check erfolgreich.
- Version bleibt 0.5.14. Reale Übernahme und Nutzerabnahme der engeren Zeilen offen.

## 6. Dezember 2026 — Version 0.5.14 — Footer in zwei Linkblöcke aufgeteilt

- Frei konfigurierbare Links in einem eigenen Block; Impressum, Datenschutz und Hilfe als zweiter Block ganz rechts. Mobil folgen die Blöcke untereinander. Unterstreichung aller Footer-Links entfernt, Hover-Farbe und sichtbaren Tastaturfokus erhalten.
- Bestehende Rechtstext-/Ersatzlinks, Öffnungsarten und Sprachwahl erhalten. Zentrale Version auf 0.5.14 gesetzt, Schema unverändert 0014, keine neue Abhängigkeit.
- Zwölf Webpage- und neun Hilfeprüfungen erfolgreich. Lokaler Browser mit synthetischen Konten auf öffentlicher und angemeldeter Seite bei 1440/1024/768/390/320 px: Gruppenposition, Reihenfolge, Öffnungsattribute, keine Unterstreichung und kein horizontaler Überlauf. Alt-URLs, leere Konfiguration und Tastaturfokus zwischen den Blöcken geprüft. Zwei neue Footer-Aufnahmen visuell kontrolliert und in [Webpage und Rechtstexte](Webpage-und-Rechtstexte.md) eingebunden. Selektoren der vorhandenen Webpage-Browserprüfung an die Gruppierung angepasst.
- Keine reale Installation oder echten Konten verändert. Reale Übernahme und Nutzerabnahme von 0.5.14 offen.

## 5. Dezember 2026 — Version 0.5.13 — Kurze Einstiegshilfe und Ablaufhilfen

- Nutzer beauftragt kurze Hilfe auf der Startseite nach erster Anmeldung, dauerhaften Footer-Zugang und bei Bedarf weitere Ablaufhilfen. Englisch zuerst und Umschaltung über die vorhandene Profil-Sprachwahl; Version 0.5.13.
- Vier knappe Schritte gemeinsam auf Übersicht und Haupthilfe verwenden. Drei eigene Hilfeseiten zu Profil/Sprache, Einweisungen und Nachrichten. Weiter zur Übersicht blendet die Karte dauerhaft für das eigene Konto aus; Hilfe bleibt im Footer und belegt keinen der fünf freien Linkplätze. Bestehende Konten sehen die Karte ebenfalls beim nächsten Übersichtsaufruf, bis sie ausdrücklich ausgeblendet wird.
- Vorhandene Anmelde-Weiterleitungen, Kontofreigabe und Pflichtpasswortwechsel erhalten. Öffentliche Hilfe und Einrichtungshinweise ohne private Aktionslinks bei nicht bereiten Konten. Englischer Standard bleibt, deutsche Auswahl am eigenen Konto persistent; keine globale/browsergesteuerte Sprachumschaltung. Keine Hilferouten im Terminal.
- Migration 0014 ergänzt AccountHelpState mit account_id/dismissed_at und Kaskadenlöschung. Keine bisherigen Datensätze verändern; kein GET schreibt die Präferenz. Eigener POST mit CSRF, idempotenter Speicherung und atomarem Audit ohne zusätzliche Profildaten. Ausblenden ist keine Lese-/Einweisungsbestätigung.
- 260 Pythonprüfungen einschließlich neun neuer Hilfe-Fälle erfolgreich. Persistenz nach neuer App/Sitzung, Kontoisolation, Audit-Rollback, CSRF, öffentliche Hilfe, Einrichtungsschutz, normale Weiterleitungen, Kaskadenlöschung und Datenerhalt geprüft. Footer-/Sprachprüfungen an obligatorische Hilfe und Schema 0014 angepasst.
- Browser bei 1440/390 px mit synthetischen Konten: englischer Einstieg, alle drei Anleitungen, Deutsch über Profil, Ausblenden/Neuanmeldung, öffentlicher/zweiter Browserkontext, wartendes Konto und kompletter Pflichtpasswortwechsel. Zwölf neue Bilder in [Hilfe und erste Schritte](Hilfe-und-Erste-Schritte.md), englische Startkarte Desktop und deutsche Haupthilfe mobil visuell kontrolliert. Keine fehlenden Formularlabels, defekten Bilder oder horizontaler Überlauf.
- Zentrale Version, Arbeitsanweisung, Datenmodell, Design-Guide, Update-Anleitung und vierteilige Roadmapübersicht aktualisiert. Keine neue Abhängigkeit, reale Installation oder echten Konten verändert. Update auf Schema 0014 und Benutzerabnahme offen.

## 5. Dezember 2026 — Version 0.5.12 — Galerie und Namensprüfung vom Nutzer bestätigt

- Nutzer bestätigt die Einweisungen als Galerieansicht sowie Unterbrechen des Lesens, Verlassen und erneutes Öffnen der Galerie.
- Lesebestätigung mit Benutzernamen funktioniert auch nach einer Leseunterbrechung; ein falscher Name verhindert die Bestätigung. Diese konkreten Abläufe als erfolgreiche Nutzerprüfung dokumentiert.
- Keine genaue neue Betriebsrevision oder Schemaausgabe übermittelt. Andere lokale Browser-/Offline-/Sitzungsszenarien dadurch nicht pauschal als Nutzerabnahme werten. Bedienung, Prüfplan, Roadmap, Arbeitsanweisung und README aktualisiert; Version bleibt 0.5.12, keine Codeänderung.

## 5. Dezember 2026 — Version 0.5.12 — Einweisungen im Galerie-Dialog

- Nutzer wählt ausdrücklich die geplante Galerie-Dialog-Variante innerhalb der Website, Version 0.5.12. Einweisung weiterlesen/ansehen öffnet eine große eingepasste Ansicht ohne Website-Menüs oder Footer im Dialog. Navigation, Seitenzähler, Zoom und × dauerhaft sichtbar; Esc schließt, Pfeiltasten blättern. Mobil fast bildschirmfüllend.
- Native Dialog-Semantik um expliziten Tab-/Umschalt-Tab-Fokuskreislauf ergänzt und im Browser geprüft. Fokus nach Schließen zurück zum aktuellen Einweisungslink oder zur ausdrücklich verbleibenden Namensbestätigung. Selbst eingegebene Bestätigungsdaten beim erneuten Ansehen erhalten; erste Bestätigung bleibt leer und nicht angehakt.
- Vorhandene private Seiten-/Asset-Routen mit optionaler JSON-Fragmentantwort wiederverwendet, ohne Iframe. GET markiert nichts gelesen; POST bleibt CSRF-geschützt, auf eigene Teilnahme beschränkt, geordnet, idempotent und atomar auditiert. Galerieende bestätigt keine Gesamtlektüre. Nach Leseschritten Übersicht aktualisieren, abgeschlossene Versuche schreibgeschützt ansehen und ältere Textseiten weiter unterstützen. Normale Seitenlinks ohne JavaScript/Dialog-Unterstützung erhalten.
- Veraltete Ladeantworten nach Schließen ignorieren, Inhalte bei Fehler entfernen, Wiederholung anbieten. Offline-POST und Schließen behalten die Übersicht mit Hinweis, statt eine fehlgeschlagene Fortschrittsabfrage als Erfolg auszugeben. Nach Kontosperre oder Sitzungsablauf zur Anmeldung wechseln.
- 251 Pythonprüfungen einschließlich acht neuer Galerie-Fälle erfolgreich; nach ergänzter Offline-Meldung neun Sprachprüfungen erneut erfolgreich. Browser bei 1440/390 px mit zwei synthetischen Konten: Größe, Fokus in beide Richtungen, Tastatur, Zoom/Fit, ×/Esc, Ladeabbruch, Offline-Abruf/-POST und Wiederholung, Fortschritt, Bestätigung, Eingabeerhalt, Rückblick, gespeicherter Seitenlink und Kontosperre. Zwölf neue Bilder in [Einweisungen](Einweisungen.md), Galerie Desktop/mobil visuell kontrolliert.
- Zentrale Version, Arbeitsanweisung, Datenmodell, Design-Guide, Update-Anleitung und vierteilige Roadmapübersicht aktualisiert. Keine neue Migration/Abhängigkeit oder CSP-Ausnahme, Schema bleibt 0013. Keine echte Installation oder echten Nachweise verändert; reale Übernahme und Benutzerabnahme offen.

## 5. Dezember 2026 — Version 0.5.11 — Einweisungsnavigation und Nutzerbestätigung

- Nutzer bestätigt: Profillink funktioniert, Avatar wird im Chat und auf der Profilseite angezeigt. Keine genaue installierte Version/Revision oder neue Schemaausgabe genannt; weitere Profil-, Lösch- oder Webpage-Funktionen dadurch nicht pauschal abnehmen.
- Nutzer beauftragt Version 0.5.11: Zurückblättern in Einweisungen und passendere Benennung statt PDF. Bisher nur oberhalb angezeigten Zurück-Link durch gemeinsame Navigation oben/unten ergänzen: Vorherige Seite, Position und zulässige nächste Aktion. Mobil Position oberhalb der beiden Aktionen.
- Freigeschaltete Seiten per GET durchblättern, Fortschritt, Zeitstempel und Audit erhalten. Neue Leseschritte weiter CSRF-geschützt und idempotent per POST; künftige Seiten bleiben gesperrt. Namens-/Hakenbestätigung, Quiz und Praxis-/Teamfreigaben erhalten. Abgeschlossene Einweisungen ohne Änderung erneut ansehen; archivierte/pausierte Versuche nicht fortschreiben. Ältere Textseiten behalten eigene Lesebestätigung.
- Bedienelemente, Editor und zugängliche Seitentexte als Einweisung benennen. Originaldateien, Inhalte und historische Metadaten erhalten; PDF bleibt Dateiformat. Keine neue Migration/Abhängigkeit, Schema 0013.
- 243 Pythonprüfungen einschließlich 18 Einweisungsprüfungen mit fünf neuen Fällen erfolgreich. Nach zusätzlicher deutscher Schutzmeldung für gesperrte Folgeseiten die 18 Einweisungsprüfungen erneut erfolgreich. Browser bei 1440/390 px: Fortschritt, zwei Seiten, Zurück-/Vorwärtsblättern, ausdrückliche Lesebestätigung und abgeschlossener Rückblick; Editorbezeichnungen geprüft. Keine fehlenden Formularlabels, defekten Bilder oder horizontaler Überlauf. Zwölf neue synthetische Bilder in [Einweisungen](Einweisungen.md), Seite 2 mobil und zurückgeblätterte Seite Desktop visuell kontrolliert.
- Zentrale Version, Arbeitsanweisung, Datenmodell, Design-Guide, Update-Anleitung und vierteilige Roadmapübersicht aktualisiert. Keine echte Installation oder echten Nachweise verändert. Reale Übernahme und Benutzerabnahme von 0.5.11 offen.

## 5. Dezember 2026 — Version 0.5.10 — Markdown-Rechtstexte und fünf freie Footer-Links

- Nutzer beauftragt Markdown-Felder für Impressum und Datenschutz, frei benannte Links samt Öffnungsart und mindestens fünf Footer-Links. Fünf eigene Links plus zwei automatische Rechtstextlinks umgesetzt. Eigene Titel/Inhalte unverändert ausgeben, feste UI-Beschriftungen deutsch/englisch.
- Private Vorschau ohne Veröffentlichung, öffentliche Seiten unter /impressum und /datenschutz nach ausdrücklichem Speichern. Auch vor Anmeldung und während Pflichtpasswortwechsel zugänglich. Alte MakerLab-/Rechtstext-URLs verlustfrei interpretieren und beim Speichern übernehmen; Markdown-Seite hat Vorrang vor altem externem Ersatzlink. Keine GET-Mutation.
- Titel-/URL-Paare, Längen und Modi validieren, CSRF und Revisionskonflikte prüfen. Atomarer Audit nur mit Revision, Linkanzahl und Veröffentlichungskennzeichen. Neue Hash-gesperrte Abhängigkeiten markdown-it-py und mdurl; Renderer ohne Raw-HTML, problematische Protokolle abweisen und Bilder als Alternativtext. Schema bleibt 0013.
- Gleiches Fenster, neuer Tab und angefordertes neues Fenster. Neue Ansichten ohne opener/Referrer, bei blockiertem Popup normale geschützte _blank-Navigation beibehalten; eigene Browseraktionen erhalten. Tatsächliche Fensterdarstellung bleibt browserabhängig.
- Zwölf Webpage-Prüfungen mit acht neuen Fällen; insgesamt 238 Pythonprüfungen erfolgreich. Nach präzisierter Webpage-Meldung für zu große Requests alle zwölf Webpage-Prüfungen erneut erfolgreich. Desktop-/Mobilbrowser bei 1440/390 px mit Altwerten, Vorschau, beiden öffentlichen Seiten, fünf Links plus Rechtstextlinks, tatsächlichem Tab-/Fensterwechsel, Popup-Rückfall und veraltetem Formular. Zwölf neue Bilder in [Webpage und Rechtstexte](Webpage-und-Rechtstexte.md).
- Zentrale Version, Arbeitsanweisung, Datenmodell, Design-Guide, Update-Anleitung und vierteilige Roadmapübersicht aktualisiert. Keine echte Installation, echten Texte oder Linkziele geändert. Reales Update einschließlich Abhängigkeiten, Betriebsinhalte und Benutzerabnahme offen.

## 5. Dezember 2026 — Version 0.5.9 — Avatar, Initialen und Postanschrift

- Nutzer beauftragt nach der Planung das optionale Avatar-Bild samt Ersatz bei fehlendem Bild und eine Postanschrift im eigenen Profil. Auf ausdrückliche Zuordnung durch den Nutzer als Version 0.5.9 führen; Navigation und Footer bleiben Version 0.5.8. Erreichbarkeits-/Onlinestatus bleibt ein möglicher späterer Schritt.
- Eigenes Bild mit lokaler Vorschau auswählen, speichern, ersetzen und entfernen. PNG/JPEG/WebP bis 4 MiB/16 Megapixel, keine Animationen; mittig quadratisch, EXIF-Orientierung berücksichtigen, als 256×256-PNG ohne Quellmetadaten speichern. Bestehendes Pillow verwenden, kein externer Dienst. Fehlerhafte Bildabrufe zeigen Initialen.
- Chatliste/-kopf und Nutzerauswahl zeigen Bild oder Vor-/Nachnamensinitialen; tatsächliche Autoren im Verlauf ebenfalls. Gemeinsamer MakerLab-Gesprächspartner bleibt ML. Bildabrufe nur mit aktueller Sitzung und eigenen bzw. bestehenden Konto-/Chatverlaufsrechten; Sitzung dabei nicht verlängern.
- Optionale Anschrift separat speichern/entfernen; Straße/Hausnummer, Zusatz, Text-Postleitzahl, Ort und Land. Teamansicht nur mit vorhandenen Kontoleserechten und schreibgeschützt. Keine Anschrift im Chat. CSRF und atomarer Audit ohne Bild-/Adressinhalte.
- Migration 0013 ergänzt zwei Tabellen mit Kaskadenlöschung, bestehende Datensätze unverändert erhalten. Zwölf neue Fachprüfungen zu Formaten/Metadaten, Limits, Zugriffs-/CSRF-Grenzen, Rechteentzug, Audit-Rollback, Persistenz, Löschung und Migration. Insgesamt 230 Pythonprüfungen erfolgreich; große temporäre Multipart-Testdateien anschließend ausdrücklich schließen, zwölf Profilprüfungen nochmals ohne Ressourcenwarnungen erfolgreich.
- Browser bei 1440/390 px mit drei isolierten synthetischen Sitzungen: Initialen, Blob-Vorschau, Upload, verbotener Fremdzugriff, unabhängige Anschrift, beide Chatansichten, Bildfehler, Bild-/Adressentfernung und berechtigte Teamansicht. Zwölf neue Bilder in [Konten und Anmeldung](Konten-und-Anmeldung.md). Mobile Überdeckung von Avatar und Nachbartext bei Sichtprüfung korrigiert und erneut geprüft. Keine echte Installation oder Mailkonfiguration verändert; reale Übernahme/Abnahme offen.

## 5. Dezember 2026 — Version 0.5.8 — Profillink, Hauptmenü und Footer

- Nutzer beauftragt Version 0.5.8: „Angemeldet als“ entfernen, eigenen Namen in der Titelzeile zum Profil verlinken; bisheriger Profil-Menüpunkt entfällt. E-Mail und Abmelden erhalten, fremde Kontoverwaltung zeigt weiterhin die eigene Sitzungsidentität.
- Hauptmenü mit umrandeten Flächen, passenden SVG-Linienicons, sichtbaren Beschriftungen, aktuellem Bereich, Tastaturfokus und mobilen Umbrüchen. Zusätzlicher Chat-Ungelesenhinweis bleibt erhalten.
- Einstellungen → Webpage für MakerLab-Homepage, Impressum und Datenschutz. Drei dauerhafte URLs in bestehender SystemSetting-Zeile, öffentlich und angemeldet im gemeinsamen Footer. Leere Felder ausblenden; keine ungefragten Linkziele/Rechtstexte vorgeben. Feste System-Admin-Grenze, URL-Validierung, CSRF und atomarer Audit. Schema unverändert 0012.
- Vier neue Fachprüfungen zu Persistenz, Rechte-/URL-Grenzen, Audit-Rollback, eigener Identität und aktivem Menü; insgesamt 218 Pythonprüfungen erfolgreich. Desktop-/Mobilbrowser mit drei synthetischen Sitzungen; zehn Bilder und Bedienungsbeschreibung in [Konten und Anmeldung](Konten-und-Anmeldung.md). Dokumentationsprüfung mit 80 Dokumenten und 518 lokalen Verweisen erfolgreich.
- Zentrale Version, Arbeitsanweisung, Datenmodell, Design-Guide und vierteilige Roadmapübersicht aktualisiert. Keine echte Installation geändert. Reale Übernahme, konkrete Linkziele und Benutzerabnahme offen.

## 5. Dezember 2026 — Version 0.5.7 — Admin setzt ein neues Startpasswort

- Nutzer beauftragt die bisher fehlende administrative Passwortzurücksetzung mit Version 0.5.7. Unter Konto öffnen neues Startpasswort setzen, ohne Mailversand, danach eigenen Passwortwechsel beim Nutzer erzwingen.
- Eigenes Matrixrecht accounts.reset_password, Standard Admins/System-Admins und bestehender Konto-Lesescope. Fehlendes neues Recht in gespeicherten Matrizen für andere Rollen aus; geschützte System-Admin-Konten bleiben System-Admins vorbehalten. Kein administrativer Selbstreset, Link zu Mein Profil.
- Eigenes aktuelles Adminpasswort bestätigt die Aktion, neues Startpasswort zweimal mit 12–256 Zeichen. Bisheriges Benutzerpasswort und eigenes Adminpasswort als Startpasswort abgewiesen. CSRF, Rate-Limit und HMAC-Bindung an Akteursitzung, Zielkonto und aktuellen Zielhash; alte Formulare und Wiederholungen können keinen zwischenzeitlich geänderten Zugang erneut überschreiben. Passwortfelder bei Fehlern geleert; keine Passwortwerte/Hashes in HTML, Flash, Audit oder Mail.
- Passwort-Hash und must_change_password ändern, Portal-/Terminalsitzungen und ungenutzte Kontolinks gemeinsam mit Audit password.reset_by_admin widerrufen. Vollständige Rücknahme bei Fehlern. Kontostatus, Rolle, Sprache, Mailbestätigung und manuelle Einrichtung bleiben erhalten; kein automatisches Freigeben/Entsperren. Schema bleibt 0012, keine Migration.
- Insgesamt 214 Pythonprüfungen erfolgreich, darunter neun neue Fach-/Schutzprüfungen: Ende-zu-Ende-Folgewechsel, Sitzung/Terminal/Tokens, Mail-unabhängige manuelle Konten, fehlende/entzogene Rechte, geschützte Konten, Geheimnisfreiheit, Ticketbindung und Audit-Rollback. Lokaler TLS-Negativtest ohne Client-Zertifikat berücksichtigt zusätzlich Windows-Verbindungsreset als Ablehnung; Zertifikatserfolg 200 und Widerruf 403 bleiben zwingend geprüft.
- Drei synthetische Chrome-Konten bei 1440/390 px: fehlendes Staff-/Selbstresetformular, falsches Adminpasswort, erfolgreicher Reset, alte Sitzung/altes Passwort abgewiesen, erzwungener persönlicher Wechsel, temporäres Passwort danach ungültig und Portal-/Chatzugang wieder verfügbar. Zehn Bedienungsbilder in [Konten und Anmeldung](Konten-und-Anmeldung.md); Resetformular Desktop und erzwungener Wechsel mobil visuell kontrolliert.
- Zentrale Version, Arbeitsanweisung, Datenmodell, Bedienung und vierteilige Roadmapübersicht aktualisiert. Keine echten Passwörter oder Installationen verändert. Reale Übernahme und Benutzerabnahme von 0.5.7 bleiben offen; echte Mailtests weiterhin verschoben.

## 5. Dezember 2026 — Version 0.5.6 — Gründe für fehlende Chataktionen anzeigen

- Nutzer legt Version 0.5.6 fest und fragt anhand der Kontenliste nach fehlenden Chat-Buttons bei einzelnen aktiven Konten. Codeprüfung: Neben Aktivierung und Kontoeinrichtung wird ein noch erforderlicher Startpasswortwechsel ausgeschlossen. „Aktiv“ allein reicht nicht. Vom Team angelegte Konten benötigen dafür keine zusätzliche E-Mail-Bestätigung; eigenes Konto und fehlende Rechte sind weitere Ausschlussgründe. Keine echten Kontoflags aus der Aufnahme ausgelesen oder geändert.
- Kontenliste zeigt jetzt den konkreten Grund statt einer kommentarlos fehlenden Chataktion: eigenes Konto, fehlendes Initiierungs-/Zielrecht, Sperre, ausstehende Freigabe, fehlende Einrichtung/E-Mail-Bestätigung oder Startpasswortwechsel. Deutsche und englische Hinweise. Anzeige und Server verwenden dieselbe Entscheidungsfunktion; bestehende Zugriffsregeln bleiben erhalten.
- Neuer Test mit aktivem, manuell angelegtem, nicht mailbestätigtem Konto: Chat zunächst wegen Startpasswortpflicht nicht möglich, Hinweis in beiden Sprachen; tatsächlicher Erstpasswortwechsel lässt Chat-Button und Serverzugang bei weiterhin unbestätigter E-Mail verfügbar werden. Elf Chatverwaltungs- und neun Sprachprüfungen erfolgreich.
- Chrome mit synthetischen Konten bei 1440/390 px: alle sichtbaren Kontoausschlüsse, bereites manuelles Konto, Erstpasswortwechsel und anschließender direkter Chat erfolgreich. Vier neue Bedienungsbilder; Aktionsspalte für die Aufnahme seitlich sichtbar gescrollt. Kein horizontaler Seitenüberlauf; Umbruch der Hinweistexte begrenzt. Version im gerenderten Seitentitel geprüft.
- Zentrale Version und Dokumentationsstände auf 0.5.6 aktualisiert; Schema bleibt 0012, keine neue Migration oder Kontofreigabe. Keine echte Installation verändert. Abnahme der neuen Hinweise im Nutzerbetrieb offen.

## 5. Dezember 2026 — Version 0.5.5 — direkter Chat aus Konten und Löschung für beide Seiten

- Nutzer beauftragt Chat-Button in den Kontoaktionen sowie Löschmöglichkeit für Nutzer/Admin-Team. Auf Rückfrage ausdrücklich ausgewählt: dauerhaft für Nutzer und gesamtes Team löschen, nach Bestätigung. Bestehende Versionsvorgabe 0.5.5 erhalten.
- Chat öffnen neben Konto öffnen führt zum vorhandenen Verlauf oder bereitet einen neuen Chat mit genau der gewählten Person vor. GET erstellt keine Daten. Konto-Lesescope, Kontobereitschaft und bestehende Team-/Initiierungsrechte gelten für Button und Server identisch.
- Chatverlauf löschen mit eigener Bestätigungsseite, Anzahl und erforderlichem Haken. Nutzer löschen ihren eigenen zugänglichen Verlauf; Teammitglieder benötigen zusätzlich chat.delete_team. Standard Admins/System-Admins, fehlendes neues Recht in gespeicherten Matrizen für andere Rollen aus; unter Einstellungen/Berechtigungen freischaltbar. Neue Nachrichten nach Vorschau erzwingen erneute Entscheidung.
- Nachrichten, Lesequittungen, frühere zusammengeführte Betreffe/Kontexte und zugehörige Mailjobs/verschlüsselte Outbox werden aus dem aktiven Bestand entfernt. Metadaten-Audit ohne Chattexte. Vollständiger Rollback bei Fehlern. Keine Wiederherstellungsfunktion im Portal; neue Chats bleiben möglich. Backups, Offlinekopien und bereits an den Mailversand übergebene Hinweise separat behandeln.
- Migration 0012 ergänzt Chatrevision am Konto und einen nicht personenbezogenen Gesprächs-ID-Zähler. Alte Erstnachrichtenformulare werden abgewiesen, gelöschte URLs nicht wiederverwendet, Lesetickets zusätzlich an die Gesprächs-ID gebunden. Andere geöffnete Ansichten werden beim nächsten erfolgreichen Poll geleert. Befüllte Chats beim Update erhalten, keine automatische Löschung.
- Zehn neue Backendprüfungen, insgesamt 204 Pythonprüfungen erfolgreich. Drei isolierte Chrome-Konten bei 1440/390 px: Kontoaktion, Nutzer-/Teamlöschung, fehlendes Mitarbeiterrecht, neue Historie, Offline-Wiederverbindung und Nachricht während Löschbestätigung erfolgreich. Zehn aktuelle Bedienungsbilder; Desktop-Konten, mobile Bestätigung und neuer mobiler Chat visuell kontrolliert.
- Arbeitsanweisung, Datenmodell, Bedienung, Betrieb und Roadmap fortgeschrieben. Keine echte Installation, Chatdaten oder Mailkonfiguration verändert. Reale Übernahme von Schema 0012 und Bedienungsabnahme offen; Backup-/Auditfristen und Rücksicherungsverfahren weiterhin vor Pilot festlegen.

## 5. Dezember 2026 — Version 0.5.5 — Prüfstatus im Zertifikatsfilter übersetzt

- Nutzer bestätigt „Sprachumstellung funktioniert“ und meldet anschließend die fehlende Übersetzung des Prüfstatus bei Zertifikate prüfen. Damit ist der Sprachwechsel im Nutzerbetrieb bestätigt; daraus keine gesonderte Abnahme von Neustartpersistenz, weiteren Geräten oder exakter Deploymentrevision ableiten.
- Ursache: Das Auswahlfeld zeigte `choice|capitalize` direkt an. Der Übersetzungsaufruf fehlte dort; Liste und Detailansicht übersetzten ihren Prüfstatus bereits. Auswahlbeschriftungen jetzt ebenfalls über den vorhandenen Katalog: Ausstehend, Anerkannt, Abgelehnt, Gelöscht und Alle.
- Nutzer legt für diese Korrektur ausdrücklich Version 0.5.5 fest. Zentrale Version aus `version.py` und Dokumentationsstände entsprechend aktualisiert. Technische Statuscodes `pending`, `accepted`, `rejected`, `deleted` sowie Filterwert `all` bleiben unverändert. Keine Datenbankmigration und kein Überschreiben gespeicherter Statuswerte; Schema bleibt 0011.
- Alle fünf Filter jeweils auf Deutsch und Englisch mit gerenderten Antworten geprüft, einschließlich unveränderter Optionswerte und richtiger ausgewählter Option. Lokale Korrektur; Übernahme und Nachprüfung im realen Nutzerbetrieb offen.

## 5. Dezember 2026 — Version 0.5.4 — Deutsch und persistente Oberflächensprache

- Nutzer akzeptiert die bisherige Gestaltung von 0.5.3 („passt soweit“) und beauftragt Deutsch als zusätzliche Sprache mit dauerhafter Auswahl im eigenen Profil, Version 0.5.4. Keine neue reale Installationsbestätigung daraus abgeleitet.
- Separate Profileinstellung English/Deutsch; Auswahl am Konto, unabhängig von persönlichen Angaben, Rollen und Einweisungsfassungen. Bleibt nach Abmeldung/Appneustart erhalten, gilt in anderen Sitzungen ab der nächsten Anfrage. Englischer Standard; anonyme Anmeldung bleibt Englisch. Fremde Kontoverwaltung verwendet die eigene Sprache.
- Expliziter deutscher Übersetzungskatalog für Portal und Verwaltung, Konto-/Trainings-/Zertifikats-/Anwesenheits-/Chatansichten, Formular- und Statusmeldungen sowie dynamische JavaScript-Texte. HTML-lang und Content-Language setzen Kontosprache. Nutzerdaten, Inhalte, PDFs und Chatnachrichten bleiben unverändert; englischer Fallback für neue oder einzelne technische Meldungen. Kein zusätzlicher Bibliotheks- oder externer Übersetzungsdienst.
- Migration 0011 ergänzt gültigkeitsgeprüfte Kontospalte mit Standard en ohne Tabellenneuaufbau. Sitzungs-/CSRF-Prüfung, nur eigenes Konto und atomarer Audit account.language_changed. Keine neuen Matrixrechte. Befüllte alte Konten, Passwort-Hashes, Sitzungen, Chat und Quittungen bleiben erhalten.
- 194 Pythonprüfungen erfolgreich, darunter neun neue Sprach-, Migrations-, Audit- und Katalogprüfungen. Ältere Migrationstests auf eingefrorene historische Kontospalten angepasst. Chrome bei 1440/390 px mit zwei Konten und zweiter Nutzersitzung: Speichern, erneute Anmeldung, Rückwechsel, PDF-Bedienung, deutschem Chat-Lesestatus/Polling, Offlineentwurf und Matrix-Checkboxtext erfolgreich. Zwölf Bilder in [Sprachen](Sprachen.md); Profil/PDF mobil und Startseite Desktop visuell kontrolliert.
- Anleitungen, Datenmodell, Designregeln und vierteilige Roadmapübersicht aktualisiert. Keine echte Installation oder E-Mail-Konfiguration geändert. Reales Update auf 0.5.4/Schema 0011 und Nutzerabnahme bleiben offen. NFC-Terminal, ausgehende E-Mails und Betriebsausgaben in diesem Schritt nicht lokalisiert; nächster Funktionsmeilenstein bleibt 0.6.0.

## 5. Dezember 2026 — Version 0.5.3 — Login, Kontodaten und Nachrichtenhinweis

- Projektversion auf Nutzerwunsch 0.5.3. Gemeinsame Titelzeile für Homepage und Kontoseiten: rechts Log in beziehungsweise eigener Name, E-Mail und Sign out. Kontodaten aus dem Hauptmenü verschoben; serverseitige Identität und CSRF-Abmeldung erhalten.
- Slogan „Safety. Skills. Making.“ als Text unter MakerLab Pass integriert, auch mobil sichtbar. Kein neues Bildmotiv verwendet. Messages erhält zusätzlich zum Zähler ein kleines Sprechblasensymbol mit Screenreaderbeschreibung. Vorhandenes Polling und explizite Lesebestätigung aktualisieren Symbol und Anzahl gemeinsam.
- Chrome mit zwei isolierten synthetischen Konten: öffentliche Homepage, Login über Titelzeile, angemeldete Kontodaten, Abmeldung, serverseitig ungelesener Zustand, neuer Nachrichteneingang auf der Portalseite und Ausblenden nach tatsächlicher Vordergrundlektüre erfolgreich. Aufnahmen bei 1440/390 px; zusätzlicher Überlaufcheck bei 320 px. Desktop und Mobilansicht visuell kontrolliert, sechs Aufnahmen in der [Oberflächenprüfung](Oberflaechenpruefung.md).
- Vollständiger Lauf: 184 von 185 Pythonprüfungen erfolgreich; lokaler TLS-Test zunächst mit Verbindungsreset. Isolierte Wiederholung dieses Tests außerhalb der eingeschränkten Ausführungsumgebung erfolgreich. JavaScript-Syntax, Dokumentationsprüfung und diff-Prüfung erfolgreich. Keine neue Migration; Schema bleibt 0010.
- Arbeitsanweisung, Bedienung, Designregeln und Roadmap fortgeschrieben. Keine echte Installation oder E-Mail-Konfiguration geändert. Reale Abnahme der Titelzeile und des Nachrichtenhinweises bleibt offen; die Versionsvorgabe ist kein neuer Deploymentnachweis.

## 4. Dezember 2026 — Version 0.5.2 — gemeinsamer MakerLab-Chat statt Einzelkontakte

- Nutzer präzisiert: WhatsApp-ähnlicher Chat zwischen Nutzer und System; berechtigte Admins/Mitarbeitende und optional Hiwis bearbeiten gemeinsam denselben persistenten Verlauf oder schreiben Nutzer zuerst an. Team links, Nutzer rechts, zwei Textfarben. Diese Entscheidung ersetzt das persönliche Zwei-Personen-/Betreffmodell aus 0.5.1.
- Ein Verlauf je Nutzer, gemeinsame Teamseite und Nutzerliste neben dem Gespräch, blau/grüne Textfarben und Blasen mit gleichbleibender Richtung in allen Ansichten. Tatsächlicher Teamautor sichtbar. Neue Nachrichten ohne Betreff oder Kontextwahl. Teamzugriff/Initiierung und optionale Hiwi-Freigabe über Matrix, Zielkonten zusätzlich mit vorhandenen Konto-Leserechten geprüft; keine Chat-Routen am Terminal.
- Gemeinsame Team-Lesequittung speichert die erste lesende Person; aktiver Fokus und Sichtbarkeit innerhalb des scrollbaren Verlaufs erforderlich. Andere Teammitglieder erhalten denselben Status. Reine Listen, GET/Polling und Mail-Links quittieren nichts. Persistente Nachrichten und Autorenzuordnung, atomarer Audit-Rollback, idempotenter und konkurrierender Versand bleiben erhalten.
- Migration 0010 übernimmt bestehende private Gespräche chronologisch in einen Verlauf je Nutzer, erhält Texte, IDs, tatsächliche Autoren, Lesezeiten und alte Links. Alte Betreffe und Kontextdaten bleiben als Herkunft gespeichert. Aktive Alt-Mailaufträge beendet, Infomails beim Modellwechsel ausgeschaltet; Empfängerauswahl steuert nur noch Team-Mailhinweise. Startfrist 60 Minuten, echte Mailtests weiterhin verschoben.
- 24 Chatprüfungen einschließlich befüllter Migration, Persistenz nach neuem Appstart, Rechte-/Hiwigrenzen, gemeinsamer Lesestatus und Mailunterdrückung; insgesamt 185 Pythonprüfungen und 27 Betriebs-/Kiosktests erfolgreich. Drei isolierte Chrome-Sitzungen bei 1440/390 px mit Nutzer-/Teamansicht, tatsächlichem Hintergrund-Tab und Offline-Wiederholung erfolgreich. Zehn Bedienungsbilder, Teamdesktop und Nutzermobil visuell kontrolliert; helle Chatkopfzeile erhielt explizite dunkle Schrift nach visueller Prüfung.
- Anleitungen, Datenmodell, Spezifikation und Roadmap einschließlich Versionsübersicht aktualisiert. Keine echte Installation oder Mailkonfiguration geändert. Reales Update auf 0.5.2, spätere SMTP-Zustellung und organisatorische Aufbewahrung offen; bestätigter Nutzerstand bleibt 0.5.0. Nächster Funktionsmeilenstein 0.6.0.

## 4. Dezember 2026 — Version 0.5.1 — Chat und bestätigtes Update auf 0.5.0

- Nutzer bestätigt das erfolgreiche Update auf 0.5.0 und beauftragt 0.5.1. Auswählbare Kontakte und 60 Minuten als änderbarer Startwert bestätigt; Chat-Infomails zunächst aus. Genaues Deployment-Commit/Schema nicht neu geliefert; Mailtests bleiben ausdrücklich auf später verschoben.
- Privater Chat mit genau zwei Mitgliedern, Betreff, optionalem Einweisungs-/Zertifikatskontext, eigenen Postfächern und Textnachrichten in beiden Richtungen. Zentrale Matrix und Kontaktauswahl, sofortige Prüfung von Konto/Role/Rechten/Kontext; keine allgemeine Admin-Einsicht und keine Chat-Routen am Terminal.
- Persistente Lesestatus mit signierten sitzungsgebundenen Anzeigetickets; explizite Bestätigung nur für sichtbare eingehende Blasen bei Fokus. Hintergrund-Polling setzt weder gelesen noch verlängert es die Sitzung. Idempotenter Versand, eindeutige Folgenummern unter Parallelzugriff und atomarer Audit-Rollback; keine Texte/Betreffe im Audit.
- Schema 0009: fünf Chat-Tabellen, bestehende Mailoutbox um Template chat erweitert. Migration mit befüllter Outbox und vorhandener Erinnerungsreferenz, Wiederholung und Fremdschlüsseln geprüft. Einstellungen in bestehender SystemSetting-Struktur. Optionaler generischer Mailhinweis pro ungelesener Phase über bestehenden Versandtimer; erneute Prüfung vor jedem Versuch, partielle Lektüre und geänderte Frist berücksichtigt, überholte Hinweise verworfen. Login erhält den direkten internen Nachrichtenpfad.
- 22 neue Chatprüfungen und vollständige Pythonregression erfolgreich; 27 Betriebs-/Kiosktests erfolgreich. Chrome mit zwei isolierten Konten bei 1440/390 px prüft Postfach, Auswahl, Antwort, tatsächlich ungelesene Ankunft im Hintergrund-Tab, Vordergrundbestätigung, Status beim Absender und Offline-Wiederholung. Acht synthetische Bedienungsbilder; Gespräch mobil und Einstellungen am Desktop visuell kontrolliert. Dokumentations- und diff-Prüfung ausgeführt.
- Anleitung, Runtime-/Datenbankbeschreibung und Roadmap einschließlich vierteiliger Versionsübersicht aktualisiert. Nächster Meilenstein 0.6.0. Offen: reales Update auf 0.5.1, SMTP-Verbindung/Zustellung, Rücksicherung, Terminalhardware/-proxy sowie Aufbewahrungs-/Löschregeln vor Pilot. Keine echten Container, Konten oder E-Mail-Einstellungen geändert.

## 4. Dezember 2026 — Version 0.5.0 — NFC-Terminal, mTLS und Anwesenheit

- Nutzer beauftragt 0.5.0 und legt ausdrücklich fest: Kommen/Gehen nach Kartenscan bewusst wählen, zunächst große Web-Schaltflächen und Schnittstelle für physische Taster; vorhandenes Mitarbeiterpasswort; persönliche Einweisung/Praxis und externe PDF-Zertifikate am berechtigten Terminal bestätigen. Kein automatisches Flipflop.
- HMAC-Kartenzuordnung, Sperre und kontrollierter Transfer; Stations-/Client-Zertifikatsregistry mit SHA-256, Rotation und Widerruf. Separate Terminalanwendung und Cookie/Sitzungen, Bindung an Station/Zertifikat/Karte, begrenzte Routen selbst für System-Admins. Verifizierte Client-Identität nur vom konfigurierten lokalen Proxy; Arbeitsplatzbereich für Terminalnetze auch ohne Zertifikat gesperrt.
- Anwesenheitsdaten mit expliziter Richtung, kurzlebiger Scanbindung, unschädlichen Wiederholungen und maximal einem offenen Besuch. Gehen ohne offene Ankunft erzeugt keine erfundene Buchung; Browser-/Sitzungsende erfindet keine Gehen-Zeit. Begründete, revisionsgeschützte Korrekturen/Nachträge mit alter/neuer Zeit und atomarem Audit; private Tages-/Auslastungsübersichten inklusive Sommerzeit.
- Mitarbeiterpasswort, Suche, Nachweise, gerenderte private PDF-Seiten und getrennte Praxis-/PDF-Anerkennung umgesetzt. Keine Selbstbestätigung oder übrige Administration am Terminal. Inaktivität, Abmeldung und neue Scans beenden die alte Interaktion; Polling verlängert keine Sitzung. Offlinezustand entfernt Personendaten.
- Migration 0008 mit sieben Tabellen und Stationsbezug im Audit; bestehende Daten erhalten. Neue Rechte in zentraler Matrix, konfigurierbare Erweiterungen in gespeicherten Matrizen zunächst aus. Separater Terminaldienst und Loopback-Bindung bei Aktivierung; Service-Neueinrichtung stoppt alte Listener vor dem Wechsel. NGINX-Vorlage, Reader-/Taster-JSON-Adapter und Kiosk-curl mit Client-Zertifikat vorbereitet; keine Hardwaretreiber ungefragt ausgewählt.
- 161 Pythonprüfungen erfolgreich, darunter echte TLS-Handshakes mit fehlendem/registriertem/widerrufenem Client-Zertifikat, Header-/Netz-/Sitzungsgrenzen, Buchungskonkurrenz, Korrekturen und Migration. 27 Betriebs-/Kiosktests prüfen auch sicheren Bindeadresswechsel. Vollständiger Browserablauf bei 1440/390 px, tatsächliche Formularbuchungen, Bestätigungen, Offline-/Wiederverbindung und echtes Inaktivitätslimit. Origin:null bei no-referrer im Browser gefunden; Terminal auf strict-origin umgestellt, Herkunfts-/CSRF-Prüfungen erhalten. 20 synthetische Bedienungsbilder, Scan-Desktop und Nachweis-Mobil visuell kontrolliert.
- Roadmap-Versionsübersicht erhalten und fortgeschrieben; neue Bedienungs-/Betriebs-/Datenbankanleitung mit Prüfplan. Dokumentationsprüfung und diff-Prüfung ausgeführt.
- Offen: reale HTTPS-Hostnamen/Netze/CA, NGINX-/LXC-Abnahme und Rücksicherung, Reader/Taster/Browserzertifikatsauswahl und fachliche/organisatorische Pilotregeln. Der bestätigte neu installierte Nutzerstand bleibt 0.3.4. E-Mail-Test weiterhin auf später verschoben. Keine echten Container, Karten, Zertifizierungsstellen oder Mailkonfigurationen geändert.

## 4. Dezember 2026 — Version 0.4.0 — Versionsübersicht der Roadmap wiederhergestellt

- Auf Nutzerwunsch die Übersicht mit Zielversion, Status, Umfang und Abschlusskriterium wieder direkt an den Anfang der Roadmap gesetzt. Alle 20 bisherigen Versionsstufen von 0.0.0 bis 1.0.0 aus dem früheren Stand übernommen.
- Statusangaben an vorhandene Nutzerabnahmen angeglichen: Neuinstallation 0.3.4 bestätigt; 0.4.0 lokal umgesetzt und geprüft, LXC-Abnahme offen und echter E-Mail-Test ausdrücklich auf später verschoben. Zukünftige Meilensteine bleiben als geplant gekennzeichnet.
- Dokumentationsprüfung und diff-Prüfung erfolgreich. Keine Laufzeitänderung; zentrale Projektversion bleibt 0.4.0.

## 4. Dezember 2026 — Version 0.4.0 — Neuinstallationsstand 0.3.4 bestätigt

- Nutzer präzisiert: Die erfolgreiche Neuinstallation auf dem neuen LXC war **0.3.4**. Installierten Nutzerstand entsprechend in README, Arbeitsanweisung, Betrieb, Installation, Konten, Projektdokumentation, Roadmap und Prüfplan abgeglichen. Genaue Revision, Schema und neue Containeradresse bleiben ohne zusätzliche Ausgabe offen.
- Der Wechsel auf 0.4.0 bleibt ein separates Update mit dem bereits beschriebenen einmaligen Serviceschritt. Der echte Mailtest bleibt auf Nutzerwunsch auf später verschoben. Keine Installation oder Konfiguration geändert; zentrale Projektversion bleibt 0.4.0.
- Dokumentationsprüfung und diff-Prüfung erfolgreich; keine Laufzeitänderung.

## 4. Dezember 2026 — Version 0.4.0 — Mailtest verschoben und LXC-Übergang erklärt

- Nutzer stellt klar, dass die echten E-Mail-Funktionen erst später geprüft werden können. Versand und Erinnerungsregeln vorerst deaktiviert lassen; SMTP-Abnahme ausdrücklich offen beziehungsweise verschoben dokumentiert.
- Beim Codeabgleich festgestellt: Ein älterer Updater lädt seine bisherigen Servicefunktionen vor dem Releasewechsel. Beim ersten Update auf 0.4.0 deshalb anschließend einmal das neu installierte setupMakerLabPassService ausführen, damit beide Timer tatsächlich aktiviert werden. Frisches 0.4.0-Setup erledigt dies bereits selbst.
- Veraltete Abschlussmeldung des Service-Skripts korrigiert und die aktuelle Updateanleitung auf Schema 0007 sowie den einmaligen Serviceschritt abgeglichen. Zusätzliche Proxmox-Sonderrechte oder ein eigener Mailserver sind nicht erforderlich; DNS und ausgehenden SMTP-Zugriff erst für den späteren Mailtest bereitstellen.
- Dokumentationsprüfung, diff-Prüfung und lokale Betriebs-/Kiosktests ausgeführt. Keine LXC-Konfiguration geändert und keine echte E-Mail versendet. Projektversion bleibt 0.4.0.

## 4. Dezember 2026 — Version 0.4.0 — Zertifikate, SMTP-Backend und Ablaufmails

- Nutzer bestätigt erfolgreiche Neuinstallation in einem neuen LXC und präzisiert anschließend die Version als **0.3.4**. Genaue Revision, Schema und Adresse wurden nicht neu mitgeteilt. Diese erfolgreiche Neuinstallation dokumentiert; keine Abnahme des danach entwickelten 0.4.0 behauptet.
- Admin-Ersteinrichtung unmittelbar nach Installationsabschluss mit vollständigem create-admin-Befehl, verdeckter Passwortabfrage, Login und erster Backendkonfiguration aufgenommen; README und Konsolenabschluss verweisen darauf.
- Auf ausdrückliche Nutzerentscheidung den gesamten Meilenstein 0.4.0 umgesetzt: private externe PDF-Zertifikate, modulweise Zulassung und Praxisvorgabe, Anerkennung/Ablehnung, getrennte Praxis, eindeutige externe Nachweise, Löschvorschau, BLOB-Entfernung und atomarer Widerruf, Tätigkeitsregeln mit allen nötigen Einweisungen und Ablaufübersichten mit Filtern.
- SMTP-Reiter mit STARTTLS/TLS, immer aktiver Zertifikatsprüfung, verschlüsseltem Passwort, ausdrücklichem Entfernen, Testmail an eigene bestätigte System-Admin-Adresse und Aktivierung nach SMTP-Annahme. Backendkonfiguration hat Vorrang; alter lokaler Kontomailtransport bleibt ohne Backendkonfiguration kompatibel.
- Globale und modulbezogene Erinnerungsregeln, Zeitzone/Uhrzeit, längster gültiger Nachweis, dringendste fällige Stufe, eindeutige Planung, verschlüsselte Outbox, atomare Lease, fünf Versuche, bereinigte Fehler und manueller Retry. Vor jedem Versand Überholung, Widerruf, Sperre und Adresse erneut geprüft; SMTP außerhalb der Schreibtransaktion. Beide Timer nach Webbereitschaft aktiv, Entscheidungen bei jedem Lauf aus dem Backend gelesen.
- Neue Funktionen in der zentralen Matrix; neue konfigurierbare Rechte in gespeicherten Matrizen zunächst aus. Migration 0007 erhält vorhandene Nachweise; zusätzliche cryptography-Abhängigkeit mit Hashes gesperrt. Laufzeitsecret und Datenbank bilden die gemeinsame Sicherungseinheit.
- Lokale Pythonprüfungen einschließlich befüllter Migration, Rechte/CSRF, Audit-Rollback, Renderer-Recheck, Ersatznachweis und Planungs-/Versandkonkurrenz sowie 24 Betriebs-/Kiosktests erfolgreich. Vollständiger Browserablauf bei 1440/390 px mit echtem Test-PDF und simuliertem SMTP; 24 Bedienungsbilder ergänzt, SMTP-Desktop und mobile Prüfung visuell kontrolliert. Dokumentationsprüfung und git diff --check ausgeführt.
- Offen: Veröffentlichung/Update und Timerbetrieb von 0.4.0 im LXC, echte Hochschul-SMTP-Verbindung/Anmeldung/Posteingang, fachliche Zertifikats-/Tätigkeitsregeln sowie Rücksicherung. Keine echte Mail versendet, keine Serverinstallation verändert. NFC, Stationszugang, Anwesenheit und Chat bleiben spätere Meilensteine.

## 3. Dezember 2026 — Version 0.3.4 — Originalaufnahmen des Einweisungsablaufs dokumentiert

- Auf Nutzerwunsch fünf Original-PNGs passend benannt und unverändert unter `docu/screenshots/nutzer-0.3.4-01-…` bis `05-…` gespeichert. Reihenfolge: Übersicht vor dem Start, Drohnen-PDF lesen, Lesebestätigung, Abschlussnachweis und Übersicht mit neuem OK. Daten bytegleich mit den Anhängen abgeglichen; Originalabmessungen erhalten.
- In der Bedienungsdokumentation Einweisungen mit fünf beschriebenen Schritten eingebunden und von den bisherigen synthetischen Desktop-/Mobilbeispielen abgegrenzt. Kontenleitfaden und README verweisen auf die neue Bildfolge. Design-Guide unverändert; Projektversion bleibt 0.3.4.
- Nutzeraufnahmen zeigen Version 0.3.4, angemeldetes Konto, Trainingsliste unter den drei Kacheln, 24 geöffnete PDF-Seiten, ausgefüllte Namens-/Hakenbestätigung, gültigen Nachweis und grünes OK mit Ablaufdatum; ein anderer persönlicher Einweisungsanteil bleibt offen. Sichtbare Zustände im Nutzerbetrieb dokumentiert; exakte Revision, Updateverfahren, weitere Rechte und fachliche Abnahmen bleiben separat offen. Dokumentationslinks, UTF-8 und Dateizuordnung geprüft; kein Anwendungscode geändert.

## 3. Dezember 2026 — Version 0.3.4 — Persönliche Startseite mit Trainingsliste

- Nutzer verlangt sichtbares angemeldetes Konto und unter den drei Kacheln der Homepage eine Liste verfügbarer Einweisungen: Name links, Startbutton rechts, bei gültigem Abschluss OK mit Ablaufdatum. Zentral auf Version 0.3.4 gestellt.
- Gemeinsamer Kopfbereich zeigt Name und E-Mail des angemeldeten Kontos neben Sign out; beim Verwalten fremder Konten bleibt die eigene Identität sichtbar. Logo und Homepage-Aufruf mit Sitzung führen zur persönlichen Übersicht; diese validiert die Sitzung regulär. Öffentliche Homepage und Readiness bleiben ohne Anmeldung erreichbar.
- Trainingsübersicht verwendet den bestehenden veröffentlichten Katalog und persönliche Abschlussdaten. Start, Fortsetzen und Wiederholen direkt aus der Zeile; Sprachwahl bei mehreren Fassungen bleibt erhalten. Fortsetzen öffnet die ursprüngliche veröffentlichte Teilnahme. Pausierte Zugänge ohne ausführbaren Startbutton; Entwürfe und archivierte Module ausgeschlossen. Gültiges OK, Ablauf, Widerruf und offener persönlicher Anteil entsprechen My Training.
- 107 Pythonprüfungen erfolgreich, davon sechs neue Prüfungen zu Start/Fortschritt/Bestandsnachweisen, Zugriff und Sprachwahl, fremden Nachweisen, Identität/XSS sowie ausstehenden und abgelaufenen Sitzungen. Chrome bei 1440/390 px prüft die Liste unter den Kacheln, Name links/Aktionen rechts, Status/Ablaufdatum, echten Start/Fortsetzen und Abmeldung. Zwei synthetische Bedienungsbilder ergänzt. Schema unverändert 0006; Serverupdate/Nutzerabnahme offen.

## 3. Dezember 2026 — Version 0.3.3 — OK-Kennzeichen und Homepage-Version

- Nutzer bestätigt Akkus-PDF-Upload und Leselauf als Student Max Musterman und wünscht ein OK-Zeichen bei korrekt erledigten Einweisungen sowie eine Versionsanzeige im Homepage-Footer. Lesende HTTP-Prüfung bestätigt inzwischen Serverversion 0.3.2 und Revision a22c530; die Nutzerangabe 0.3.0 wird nicht als technischer Versionsnachweis übernommen.
- Grüne Kennzeichnung ✓ OK samt Gültigkeit für aktuell gültige Nachweise in Modulübersicht, Versuchen und Nachweistabelle. Online-Teil mit ausstehender persönlicher/Team-Bestätigung bleibt gesondert blau; Ablauf und Widerruf sind getrennt gekennzeichnet. Bereits vorhandene Nachweise zählen; laufende Wiederholungen und ein widerrufener neuerer Nachweis entwerten keinen anderen gültigen Nachweis. Fremde Nachweise beeinflussen die eigene Liste nicht.
- Homepage-Footer verwendet dieselbe zentrale Version wie das Portal. Veralteten Homepage-Hinweis auf noch ausstehende Einweisungen aktualisiert. Nachweistabelle auf kleinen Bildschirmen mit lesbaren Spalten seitlich verschiebbar und per Tastatur fokussierbar.
- 101 Pythonprüfungen erfolgreich, darunter vier neue Statusprüfungen mit tatsächlichem Abschluss, Ablauf, Widerruf, offener Praxis und personenbezogener Abgrenzung. Chrome bei 1440/390 px prüft die vier Zustände und den Homepage-Footer. Vier synthetische Bedienungsbilder ergänzt; Design-Guide enthält weiterhin ausschließlich Gestaltungsvorlagen. Version 0.3.3, Schema unverändert 0006; Serverupdate und Nutzerabnahme der neuen Anzeige offen.

## 3. Dezember 2026 — Version 0.3.2 — Multipart-Upload größerer PDFs korrigiert

- Nutzer meldet Browser-Verbindungsreset am PDF-Upload und benennt die Akkus-Datei. Server lesend geprüft: HTTP-Bereitschaft 200 mit Revision fc66f54016d6f76a7a519a041a55f14dae1ce3f4, Anmeldetitel Version 0.3.1. Lokaler tatsächlicher Upload reproduziert HTTP 413 bei der Akkus-PDF und insgesamt sieben der zehn vorhandenen Beispielunterlagen.
- Ursache im Formularparser vor der PDF-Verarbeitung: 64-KiB-Puffergrenze trifft auf 64-KiB-Leseblöcke plus zurückbehaltene Multipart-Grenzreste. Upload-Endpunkte auf 512-KiB-Parserpuffer umgestellt; Textfelder nach dem Parsen gemeinsam auf 64 KiB begrenzt, höchstens 16 Multipart-Teile. Datei-/Requestlimits unverändert 20 MiB für PDF, 8 MiB für ältere Anhänge plus Formularrahmen. HTTP-413-Antwort erläutert die Grenzen.
- Vier Regressionstests zunächst am alten Code fehlgeschlagen und nach Korrektur erfolgreich: echte 1,6-MB-Akkus-PDF mit 33 Seiten bis zur Datenbankpersistenz, ältere Anhangsroute sowie weiterhin wirksame Feld-, Teile- und Gesamtgrößenbegrenzung. Insgesamt 97 Pythonprüfungen erfolgreich. Zusätzlich alle zehn Original-PDFs durch tatsächliches Multipart-Parsing, Rendering und Persistenz geführt: 231 Seiten, Quellen unverändert. Der vorherige direkte Renderingtest hatte die Uploadstrecke noch nicht abgedeckt.
- Chrome prüft den echten Dateiupload mit der Akkus-PDF gegen eine isolierte lokale Testinstanz; alle 33 Seiten gespeichert, Vorschau bei 1440/390 px erfolgreich. Zwei neue Bedienungs-/Prüfaufnahmen ergänzt. Keine echten Serverkonten/-inhalte angefasst. Version 0.3.2, Schema weiterhin 0006; Korrekturupdate und erneute Nutzerabnahme im LXC offen. Dokumentationsprüfung und `git diff --check` erfolgreich.

## 3. Dezember 2026 — Version 0.3.1 — PDF-Seiten und ausdrückliche Namensbestätigung

- Nutzer verlangt den vereinfachten Ablauf: vorhandene PDF hochladen, seitenweise online lesen, am Schluss vollständigen Namen eintippen und Bestätigungshaken setzen; optionale Kontrollfragen behalten und zusätzliche persönliche Einweisung in der Liste markieren. Textseiten-Editor durch einen kompakten PDF-Editor mit Vorschau und aufklappbaren Bedingungen/Quizfragen ersetzt.
- Original-PDF und gerenderte PNG-Seiten geschützt gespeichert. PDFium-Renderer als eigener Prozess mit Zeit-/Größen-/Seitenbegrenzungen; SQLite-Sperre während des Renderns freigegeben. Vor Übernahme Sitzung, Matrixrecht und Version erneut geprüft. Bei ungültiger/verschlüsselter/zu großer PDF, Konflikt, Rechte-/Sitzungswiderruf oder Audit-Fehler bleibt der bisherige Entwurf erhalten.
- PDF-Seiten mit Vor-/Zurück, Fortschritt, Hoch-/Querformat und Zoom bis 300 %; Vergrößerung scrollt im Lesebereich. Bestätigungsformular erst nach allen Seiten. Name anfangs leer, gegen aktuellen Profilnamen geprüft und mit Zeit/Version gespeichert; nicht zusätzlich im Audit kopiert. Kein Name für historische Bestätigungen erfunden. Veröffentlichte Altversionen/Nachweise bleiben erhalten, neue Veröffentlichungen benötigen eine PDF.
- Nach Lesebestätigung und optionalem Quiz wird der Online-Teil als bearbeitet geführt. Noch erforderliche persönliche Einweisung steht ausdrücklich im Katalog und Bearbeitungsstatus; vollständiger Nachweis erst nach allen konfigurierten Bedingungen. Vorhandene Matrixrechte und Zuweisungs-/Praxisfunktionen weiterverwendet.
- Migration 0006, PDFium-Abhängigkeit mit Hash-Lock, drei synthetische PDF-Testfixtures und 13 zusätzliche Tests ergänzt. Insgesamt 93 Pythonprüfungen sowie 24 Betriebs-/Kiosktests erfolgreich. Vollständiger Chrome-Ablauf bei 1440/390 px inklusive PDF-Import, Seitenformaten, Zoom, leerem/falschem/richtigem Namen, Quiz, offener persönlicher Einweisung und Nachweis erfolgreich. 20 neue Bedienungsbilder erstellt; PDF-Seiten sowie mobile Leseseite und Desktop-Namensbestätigung visuell kontrolliert.
- Zusätzlich die während der Umsetzung im Repo bereitgestellten zehn Originaleinweisungen mit insgesamt 231 Seiten durch den tatsächlichen Import-Renderer geprüft; alle erfolgreich innerhalb der Grenzen. Quelldateien unverändert, erste/letzte Akkuseite visuell kontrolliert, temporäre Resultate nur lokal gespeichert. Keine dieser Einweisungen veröffentlicht oder fachlich geändert.
- Einweisungsanleitung neu auf PDF-Bedienung ausgerichtet; weitere Projekt-, Datenbank-, Betriebs-/Updatehinweise, README, Roadmap und lokale Metadaten aktualisiert. Dokumentationsprüfung und `git diff --check` erfolgreich; lokale Abhängigkeitscaches von der Dokumentationssuche ausgenommen. Keine Veröffentlichung, kein Serverupdate und keine echten Unterlagen/Konten verändert. Abnahme mit eigenen PDFs nach Update bleibt offen.

## 3. Dezember 2026 — Version 0.3.0 — Einweisungen mit eigenen Inhalten und Selbststart

- Nächsten Roadmap-Punkt auf Nutzerauftrag umgesetzt. Rückfragen klären den Ablauf: Teilnehmende dürfen veröffentlichte Module selbst starten; Admins erstellen eigene Einweisungen und laden PDF-Unterlagen/Bilder hoch. Gültigkeitsdauer und Abschlussbedingungen je Version konfigurierbar; neue Settings-Vorgaben belegen neue Entwürfe vor. Keine konkreten fachlichen Sicherheitsinhalte vorausgesetzt oder automatisch installiert.
- Editor für Module und Sprachversionen, Seiten, Dateien und Single-Choice-Fragen ergänzt. Veröffentlichte Versionen sind unveränderlich; Kopien erzeugen neue Entwürfe. Aktuelle Sprachversionen werden angeboten, begonnene Teilnahmen bleiben an ihrer Version. Entwürfe und Dateien sind geschützt; Pflichtseiten werden ausdrücklich als gelesen markiert.
- Abschluss prüft Lesebestätigung, gegebenenfalls Quiz, Praxis und zusätzliche Team-Bestätigung getrennt. Nur vollständige Teilnahmen erhalten einen befristeten Nachweis; Wiederholungen erzeugen neue Nachweise. Präsenzabschlüsse, Widerruf, Ablaufansicht, Zugriffspause und Archivierung ergänzen die Verwaltung. Keine eigene Praxis-/Team-/Präsenzbestätigung; Datensatzgrenzen und Kontostatus bleiben wirksam.
- Neue Rechte in die zentrale Matrix aufgenommen; vorher vorbereitete Rechte angebunden. Gespeicherte Rechteentscheidungen bleiben erhalten und neue konfigurierbare Rechte beginnen aus. Settings-Vorgaben und Inhaltsbearbeitung prüfen Revisionen; Fachänderungen und Audit-Einträge sind atomar. Migration 0005 ergänzt elf Tabellen einschließlich Datei-BLOBs in der gesicherten Datenbank. Pillow 13 und Zeitzonendaten mit Hash-Lock ergänzt.
- 80 Pythonprüfungen sowie 24 Betriebs-/Kiosktests erfolgreich. Darunter Migration mit bestehender Matrix, paralleler Start/Abschluss, fremde Seiten/Antworten, verweigerte Selbstbestätigung, grant/revoke für Hiwi in bestehender Sitzung, Datei-/Abschluss-/Vorgaben-Rollback, Versionserhalt und archivierte Nachweise. Vollständiger Chrome-Ablauf mit synthetischem Editor, PDF/Bild, fehlerhaftem/bestandenem Quiz, getrennter Teamfreigabe und gültigem Nachweis bei 1440/390 px erfolgreich; 14 neue Bedienungs-/Prüfbilder erstellt und ausgewählte Ansichten visuell kontrolliert.
- Bedienungsanleitung Einweisungen, Fach-/Datenbankdoku, Betriebs-/Updatehinweise, Roadmap, README und lokale Metadaten fortgeschrieben. Bilder wie vereinbart außerhalb des Design-Guides. Dokumentationsprüfung und `git diff --check` erfolgreich. Keine Veröffentlichung, kein Serverupdate und keine echten Konten/Nachweise geändert. Fachliche Pilotinhalte, Serverupdate und Nutzerabnahme offen.

## 3. Dezember 2026 — Version 0.2.4 — Bedienungsbilder von Designvorlagen getrennt

- Nutzer korrigiert die Zuordnung: Screenshots der Anwendung gehören in die Bedienungsbeschreibung; der Design-Guide soll nur Bilder als Gestaltungsvorlagen enthalten. Als dauerhafte Projektvorgabe festgehalten.
- Fünf Nutzeraufnahmen in **Konten und Anmeldung** zu Kontoübersicht, eigenem Profil, Accounts-Filter, allgemeinen Settings und Rechtematrix verschoben und mit konkreten Bedienungsschritten verbunden. PNG-Dateien und Dateinamen unverändert erhalten.
- Ältere Laufzeit-, synthetische Prüf- und historische LXC-Aufnahmen samt Prüfanleitungen nach **Oberflächenprüfungen und frühere Teststände** ausgelagert. Im Design-Guide bleiben Gestaltungsregeln und die vier Designvorlagen. README, Arbeitsanweisung und vorhandene Verweise auf die verschobenen Abschnitte angepasst.
- Dokumentations-/Linkprüfung und `git diff --check` erfolgreich. Projektversion bleibt 0.2.4; keine Änderung am Anwendungscode.

## 3. Dezember 2026 — Version 0.2.4 — Fünf Nutzeraufnahmen im Repository dokumentiert

- Auf ausdrücklichen Nutzerwunsch fünf Original-PNGs unverändert unter `docu/screenshots/nutzer-0.2.4-…-desktop.png` gespeichert: Kontoübersicht, eigenes Profil, Accounts mit Hiwi-Rollenfilter, allgemeine Einstellungen und vollständige Rechtematrix. Dateien mit den übermittelten Bilddaten abgeglichen; Abmessungen von 1425 × 1153 bis 1408 × 3086 Pixeln erhalten.
- Alle fünf Bilder mit Bildunterschriften und Einordnung im Design-Guide eingebunden, in der Kontenanleitung und README verlinkt. Nutzeraufnahmen mit sichtbaren Kontodaten klar von synthetischen lokalen Testbildern unterschieden. Projektversion bleibt 0.2.4; keine Laufzeitänderung.
- Die Aufnahmen zeigen Footer-Version 0.2.4, die Matrix und einen passenden Hiwi-Filtertreffer. Keinen weiteren Speichervorgang, SMTP-Erfolg oder genauen Commit-/Schema-/Updateablauf daraus abgeleitet. Dokumentationsprüfung und `git diff --check` erfolgreich.

## 3. Dezember 2026 — Version 0.2.4 — Rechtematrix als dauerhafte Vorgabe bestätigt

- Nutzer bewertet den Stand positiv und weist ausdrücklich an, künftig benötigte Rechte in der Matrix zu ergänzen. Als dauerhafte Projektvorgabe in der Arbeitsanweisung festgehalten: zentraler Rechtekatalog, gemeinsame serverseitige Prüfung für Fachaktionen und Oberfläche, bestehende Entscheidungen erhalten und Erteilen/Entziehen prüfen.
- Keine Laufzeitänderung und kein neuer Versionswechsel. Die positive Rückmeldung ist kein zusätzlicher technischer Nachweis eines Serverupdates.

## 3. Dezember 2026 — Version 0.2.4 — Konfigurierbare Rollenrechte in den Settings

- Nutzer bestätigt die funktionierende Rollenauswahl und verlangt eine durch System-Admin bearbeitbare Matrix: Rollen in Spalten, Rechte in Zeilen. Rollenabnahme aus 0.2.3 geschlossen; neue Matrix als lokale Umsetzung dokumentiert.
- Reiter **Settings → Permissions** mit beschrifteten Checkboxen, festen geschützten Zellen und mobiler horizontaler Tabelle mit feststehender Rechtsspalte ergänzt. Konfigurierbare Kontoaktionen, Teilnehmer-/Teamansicht, Domainpflege und Mailstatus verwenden dieselbe zentrale Prüfung in Navigation, Formularen und direkten Aufrufen. Sofortige Aktivierung bei Benutzeranlage erfordert zusätzlich Kontofreischaltungsrecht.
- Matrix wird in `system_settings` unter `role_permissions` mit Revision gespeichert, zusammen mit detailliertem Audit-Ereignis. Veraltete Formulare werden abgewiesen; Änderungen wirken auch in bestehenden Sitzungen ab der nächsten Anfrage. Keine neue Migration; Schema bleibt 0004. Fehlende zukünftige Rechte bleiben in gespeicherten Matrizen aus. Persönliche Grundrechte und geschützte System-Admin-Rechte bleiben fest.
- Einweisung zuweisen/freischalten, Praxis bestätigen und Module bearbeiten getrennt als vorbereitete Rechte erfasst. Sie sind speicherbar, aber das Einweisungsmodul und seine Fachaktionen folgen später; keine Einweisungsfunktion als fertig dargestellt.
- 64 Pythonprüfungen sowie 24 Betriebs-/Kiosktests erfolgreich. Desktop-/Mobilbrowser bei 1440/390 px: Matrix speichern und erneut laden, Hiwi-Kontofreischaltung erteilen und tatsächlich verwenden, entziehen und direkten POST mit 403 abweisen, Matrixzugriff als Hiwi verweigern. Vier Aufnahmen mit synthetischen Konten ergänzt.
- Version, Anleitungen, Fachentwurf, Prüfplan, Roadmap und lokale Testmetadaten fortgeschrieben. Dokumentationsprüfung und `git diff --check` erfolgreich. Keine Veröffentlichung, kein Serverupdate und keine Änderung echter Konten ausgeführt; Matrix-Nutzerabnahme nach Update offen. Zuletzt separat belegter Serverstand bleibt 0.2.3.

## 3. Dezember 2026 — Version 0.2.3 — Veröffentlichung und laufender Serverstand geprüft

- Nutzer meldet, Hiwi noch nicht auswählen zu können. Veröffentlichung und Server daher unabhängig lesend geprüft: GitHub `main` zeigt Commit `d139bfd168fbf35d82a0164d0922eebdc18bdd27`; `/health/ready` an der bestätigten Serveradresse antwortet mit HTTP 200 und exakt derselben Revision. `/login` liefert HTTP 200 mit Version 0.2.3 im HTML-Titel. Damit ist der zuvor nur lokal dokumentierte Stand inzwischen veröffentlicht und im Nutzerbetrieb erreichbar.
- Ursache einer fehlenden Auswahl damit nicht pauschal auf eine alte Serverversion zurückgeführt. Im geprüften Code steht Hiwi unter **Account role → Role**, unterhalb des Profilformulars und ausschließlich für angemeldete System-Admins. **Person group** bietet weiterhin nur Student/Employee/External. Nutzer auf diese getrennten Felder und **Save role** hingewiesen; die konkrete Auswahl im angemeldeten Nutzerbrowser bleibt noch zu bestätigen.
- Nur Bereitschaft und Versionsseite ohne Anmeldung abgerufen. Keine Konto-/Rollenänderung, Installation oder Veröffentlichung ausgeführt. Neue CLI-/Update-/Sicherungsprotokolle liegen weiterhin nicht vor. Anleitungen und lokale Testmetadaten abgeglichen; Dokumentationsprüfung und `git diff --check` erfolgreich.

## 3. Dezember 2026 — Version 0.2.3 — Rollenfilter und Hiwi mit Leserechten

- Nutzer meldet unklare Rollenfilter/-anzeige und fragt nach Staff/Participant. Nutzeraufnahme zeigt die Accounts-Liste mit separater Personengruppe und Rolle, aber noch ohne Rollenfilter. Keine persönlichen Kontodaten oder Nutzeraufnahme ins Repository übernommen. Ein konkreter Persistenzfehler beim Rollenwechsel wurde lokal nicht reproduziert.
- Auf Rückfrage legt der Nutzer für die neue Rolle **Hiwi – Studentische Hilfskraft** ausdrücklich „Teilnehmende nur suchen und ansehen“ fest. `hiwi` umgesetzt: nur Teilnehmerkonten lesen/suchen, keine Freischaltung, Änderung, Anlage, Sperre, Löschung oder Einladung fremder Konten und kein Zugriff auf Teamkonten/Einstellungen. Eigenes Profil und Passwort bleiben nutzbar; weitere Fachmodulrechte sind damit nicht vergeben.
- Eigenen **Role**-Filter ergänzt, unabhängig von Personengruppe, Studiengang und übrigen Filtern. Lesbare Rollenbezeichnungen und Rechteerklärung im Editor ergänzt. Änderungen über **Save role** speichern; Rückmeldung nennt die Rolle und den unveränderten Personenstatus. Reale Rollenwechsel widerrufen Sitzungen/Tokens und protokollieren alte/neue Rolle; unverändertes Speichern beendet keine Sitzungen.
- Migration 0004 erweitert die Rollenprüfung. Konten und alle Referenzen werden beim SQLite-Tabellenumbau erhalten. Wartungsverbindung schaltet ihre Fremdschlüsseldurchsetzung außerhalb der Transaktion temporär um, prüft alle Referenzen vor Commit und stellt die Durchsetzung auch im Fehlerfall wieder her. Erfolgreicher Umbau, Unterbrechung nach Tabellenkopie und Fehler vor Commit sind lokal geprüft.
- 53 Pythonprüfungen erfolgreich, darunter Rollenfilter mit Personengruppen, Rollenwechsel hin/zurück, Hiwi-GET-/POST-Rechte, unveränderte Student-/Studiengangszuordnung, Sitzungsverhalten sowie Migration mit Audit-, Sitzungs-, Token- und Mailreferenzen. Vollständiger Browserablauf Participant → Hiwi → Participant, Rollenfilter, Anmeldung als Hiwi und Leseansicht bei 1440/390 px erfolgreich. Sieben neue Aufnahmen mit synthetischen Konten im Design-Guide verlinkt.
- Zusätzlich 24 Betriebs-/Kiosktests erfolgreich. Version 0.2.3 und Schema 0004 lokal vorbereitet. Arbeitsanweisung, Fachentwurf, Kontenanleitung/Prüfplan, Datenbank-, Betriebs-/Updatehinweise, README und Roadmap aktualisiert. Reales Update und Nutzerabnahme des neuen Stands bleiben offen. Keine Benutzerrolle in der echten Installation geändert, keine Installation/Veröffentlichung ausgeführt. Dokumentationsprüfung und `git diff --check` erfolgreich.

## 3. Dezember 2026 — Version 0.2.2 — Accounts-Liste nach Gruppe, Studiengang, Organisation und Sperrstatus filtern

- Nutzer bestätigt die Benutzeranlage ohne Mail als funktionierend, benennt Version 0.2.2 und verlangt Filter als Vorauswahl für die Accounts-Liste. Frühere offene Nutzerabnahme der manuellen Benutzeranlage entsprechend fortgeschrieben; neue Filter damit noch nicht als abgenommen behandelt.
- Personengruppe, Fakultät/Organisation und Kontostatus einschließlich „Blocked only“/„Not blocked“ ergänzen die Textsuche. Bei Student erscheint ein optionaler Studiengang, passend zur gewählten Fakultät; bei Fakultätswechsel zurückgesetzt und außerhalb Student auch serverseitig ignoriert. Inaktive Stammdaten bleiben für vorhandene Zuordnungen filterbar.
- Alle gewählten Bedingungen werden serverseitig vor der 100-Treffer-Grenze verknüpft. Standard bleibt „alle“ innerhalb der Rollenrechte. GET/URL erhält die Auswahl beim Neuladen; „Reset filters“ löscht Filter und Suche. Keine global gespeicherten Standardfilter angelegt. Rollenbegrenzung schützt weiterhin System-Admin-Konten vor Admins sowie Nicht-Teilnehmerkonten vor Staff. Ungültige IDs und widersprüchliche Fakultäts-/Studiengangskombinationen werden abgewiesen.
- Personengruppe/Studiengang und Fakultät/Organisation zur Trefferkontrolle in der Tabelle ergänzt. Desktop- und Mobilansicht geprüft; breite Ergebnistabelle auf Mobilgeräten innerhalb des Tabellenbereichs scrollbar. Vier neue lokale Aufnahmen mit synthetischen Konten im Design-Guide verlinkt.
- 45 Pythonprüfungen erfolgreich, darunter fünf neue Filterprüfungen für Kombinationen, Status, inaktive Zuordnungen, Rollenrechte, ungültige Filter und Auswahl vor der Treffergrenze. Vollständiger lokaler Chromecheck für Auswahl/Sichtbarkeit, Fakultätswechsel, kombinierte Treffer, URL-Erhalt und Zurücksetzen bei 1440/390 px erfolgreich.
- Zentrale Version auf vom Nutzer gewünschte 0.2.2 gesetzt. Keine Migration notwendig; Schema bleibt 0003. Arbeitsanweisung, Prüfplan, Roadmap, Fachentwurf, Design-Guide, README und Betriebs-/Updatehinweise fortgeschrieben. Nutzerabnahme/Einspielen der neuen Filter bleibt offen. Keine Installation oder GitHub-Veröffentlichung ausgeführt. Dokumentationsprüfung und `git diff --check` erfolgreich.

## 3. Dezember 2026 — Version 0.2.1 — Benutzeranlage durch Admin ohne E-Mail-Funktion

- Nutzer verlangt, dass Admins neue Benutzer auch ohne E-Mail-Funktion erstellen können. Die bisherige Mailtransport-Sperre der administrativen Anlage durch zwei ausdrücklich wählbare Wege ersetzt: **Create without email** als Vorauswahl und weiterhin **Send email invitation** bei konfiguriertem Transport.
- Manuelle Anlage erfasst zweimal ein Startpasswort, speichert ausschließlich den Hash und erzeugt keine Token/Mailaufträge. Die Adresse bleibt Anmeldekennung; Besitzbestätigung per E-Mail wird nicht fingiert. Migration 0003 ergänzt `admin_provisioned_at` und `must_change_password`; vorhandene Konten, Passwörter und ausstehende Bestätigungen bleiben erhalten.
- Admin kann das neue Teilnehmerkonto ausdrücklich sofort aktivieren oder zur späteren Freischaltung auf `pending` belassen. Manuell provisionierte Konten sind ohne Mailbestätigung durch das Team freischaltbar. Rollenvergabe, geschützte Konten und die Selbstregistrierung behalten ihre bisherigen Regeln.
- Beim Erstlogin muss die Person das Startpasswort durch ein eigenes, zweimal eingegebenes und abweichendes Passwort ersetzen. Bis dahin schützt eine serverseitige Zugangssperre Portal, Profil und Verwaltungsrouten; Wechsel und Abmeldung bleiben möglich. Der Wechsel widerruft alle Sitzungen/Tokens und wird atomar protokolliert. Administrative Anlage allein erlaubt keinen E-Mail-Passwort-Reset.
- 40 Pythonprüfungen erfolgreich, einschließlich manuellem Konto mit deaktiviertem Mailtransport, Erstwechsel, späterer Teamfreigabe, Rollenmanipulation, Validierung, Duplikaten, Audit-Rollback, fehlender Mail-Resetberechtigung und befüllter Migration 0002 → 0003. Lokaler Chromecheck auf Desktop/Mobil erfolgreich: Anlage, Erstwechsel, Startpasswort danach abgewiesen, neues Passwort akzeptiert und Profilzugang. Sechs neue Aufnahmen mit synthetischen Konten im Design-Guide verlinkt; keine E-Mail versendet.
- Zusätzlich 24 Betriebs-/Kiosktests erfolgreich. Arbeitsanweisung, Fachentwurf, Kontenanleitung/Prüfplan, Datenbank-, Betriebs-/Updatehinweise, README und Roadmap auf Version 0.2.1 abgeglichen. Reales Update und Nutzerabnahme des neuen Stands bleiben offen; bestätigte installierte Webversion weiterhin 0.2.0. Keine Installation oder GitHub-Veröffentlichung ausgeführt. Dokumentationsprüfung und `git diff --check` erfolgreich.

## 3. Dezember 2026 — Version 0.2.0 — Einladung neuer Benutzer ohne Mailabnahme bestätigt

- Nutzer bestätigt „neuen User einladen ok, bis auf eMail-Funktion“. Den Einladungsablauf im Backend als erfolgreich geprüft aufgenommen; Versand und Zustellung der Einladungsmail bleiben ausdrücklich offen.
- Aus der Rückmeldung keinen erfolgreichen SMTP-Versuch, bestätigten Empfang, Tokenverbrauch oder Abschluss der Kontofreischaltung abgeleitet. Ob Mailkonfiguration fehlt oder ein Versandfehler vorliegt, ist damit nicht geklärt.
- Konten-Prüfplan, Arbeitsanweisung und lokale Testmetadaten aktualisiert. Nur Dokumentation geändert, Projektversion bleibt 0.2.0. Dokumentationsprüfung und `git diff --check` erfolgreich. Keine E-Mail versendet, keine Installation oder Veröffentlichung ausgeführt.

## 3. Dezember 2026 — Version 0.2.0 — Adminpasswort geändert und erneute Anmeldung bestätigt

- Nutzer meldet „jetzt gehts“ und übermittelt zwei Aufnahmen: Die erste zeigt die Erfolgsmeldung „Password changed. Sign in again on each device.“ auf der Anmeldeseite, die zweite die anschließend angemeldete Kontoübersicht. Beide zeigen Version 0.2.0 im Footer.
- Passwortänderung mit anschließender erneuter Anmeldung im Nutzerbetrieb als erfolgreich abgenommen; zuvor gemeldeten Fehler geschlossen. Die Ursache des vorübergehenden Verhaltens ist nicht belegt; keine Codekorrektur als Ursache behauptet. Das Abweisen des alten Passworts und der Widerruf einer zweiten Sitzung bleiben lokal geprüft, aber nicht zusätzlich durch diese Nutzeraufnahmen nachgewiesen.
- Installierte Webversion 0.2.0 ist nun sichtbar bestätigt. Aktueller Commit, Schemaausgabe und konkreter Update-/Sicherungsablauf bleiben ohne neuen technischen Nachweis. Die Aufnahmen wurden im Chat geprüft; keine neue Bilddatei ins Repository übernommen.
- Konten-Prüfplan, Arbeitsanweisung, Roadmap, README, Design-Guide und lokale Testkonfiguration aktualisiert. Nur Dokumentation/Testmetadaten geändert, Projektversion bleibt 0.2.0. Dokumentationsprüfung und `git diff --check` erfolgreich; keine Installation oder Veröffentlichung ausgeführt.

## 3. Dezember 2026 — Version 0.2.0 — Profilprüfung bestätigt und Passwortproblem aufgenommen

- Nutzer bestätigt das Aufrufen des Benutzerprofils, die Eingabe der Telefonnummer und die Änderung des Geburtstags. Diese drei Punkte als weitere Teilabnahme aufgenommen.
- Nutzer meldet, dass eine Passwortänderung des Admins nicht übernommen wird. Der konkrete Ablauf und eine eventuelle Fehlermeldung sind angefragt; keine Passwörter angefordert. Der Fehler ist weiterhin offen und nicht als behoben dokumentiert.
- Bestehenden Passwortänderungstest erweitert: Rückmeldung bei falschem aktuellem Passwort, erfolgreiche Änderung mit Abmeldung, Widerruf einer zweiten Sitzung sowie tatsächliche Anmeldung mit altem/neuem Passwort. Der lokale Test besteht.
- Zusätzlich den Ablauf im isolierten lokalen Chrome mit synthetischem System-Admin vollständig geprüft: Änderung über das Profilformular, Abmeldung, altes Passwort abgewiesen, neues Passwort akzeptiert. Der gemeldete Fehler konnte unter diesen Bedingungen nicht reproduziert werden. Anwendungscode und installierter Stand bleiben unverändert; zur weiteren Eingrenzung die Nutzerrückmeldung abwarten.
- Prüfplan, Arbeitsanweisung und lokale Testmetadaten fortgeschrieben. Dokumentationsprüfung und `git diff --check` erfolgreich. Projektversion bleibt 0.2.0; keine Installation oder Veröffentlichung ausgeführt.

## 3. Dezember 2026 — Version 0.2.0 — Admin-Grundfunktionen im Nutzerbetrieb bestätigt

- Nutzer bestätigt vier erfolgreiche Prüfungen: Admin-User erzeugen, Anmeldung als Admin, Abweisung eines nicht angelegten Benutzers und Erreichbarkeit des Backends.
- Diese Rückmeldung als Teilabnahme der Kontenfunktionen aufgenommen. Die Anmeldung und das Backend sind damit im Nutzerbetrieb bestätigt; die frühere Aussage „nur lokal umgesetzt“ beschreibt nicht mehr den aktuellen Funktionsnachweis. Eine aktuelle Versions-/Revisions- oder Migrationsausgabe wurde nicht übermittelt; der genaue technische Installationsstand und der Updateablauf sind dadurch nicht zusätzlich nachgewiesen.
- Konten-Prüfplan, Arbeitsanweisung, Roadmap, README und ignorierte lokale Testkonfiguration abgeglichen. Nicht daraus abgeleitet: vollständige Rollen-/Datensatzprüfung, Domainpflege, Registrierung, Mailzustellung, Freischaltung, Passwort-Reset, Sitzungslimits, Datenerhalt oder Wiederherstellung. Diese Nachtests bleiben offen.
- Nur Dokumentation und lokale Testmetadaten geändert; Projektversion bleibt 0.2.0. Dokumentationsprüfung und `git diff --check` erfolgreich. Keine Installation oder Veröffentlichung ausgeführt.

## 3. Dezember 2026 — Version 0.2.0 — Registrierung und Kontoverwaltung lokal umgesetzt

- Nutzer bestätigt die Installation erneut allgemein und beauftragt den nächsten Roadmap-Punkt. Der belegte installierte Serverstand bleibt 0.1.2, Schema 0001; Kiosk-Setup bleibt 0.1.1. Keine neue Versions- oder Statusausgabe und keine Abnahme von 0.2.0 daraus abgeleitet.
- Nutzer legt `@hs-pforzheim.de` als erste erlaubte E-Mail-Domain fest und verlangt ausdrücklich eine im Backend von Admins bearbeitbare kommagetrennte Liste. Migration und Backend setzen diese Entscheidung um; Normalisierung, doppelte Einträge, leere Liste und exakte Domains sind geprüft. Rollen-/Systemeinstellungen bleiben beim System-Admin.
- Version 0.2.0 implementiert Anmeldung/Abmeldung, serverseitige Sitzungen, CSRF-/Anfragelimits, Registrierung mit einmaliger E-Mail-Bestätigung und separater Freischaltung, Passwort-Reset, Profil sowie E-Mail-/Passwortänderungen. Benutzerverwaltung ergänzt Suche, Einladung, Freischaltung, Sperre, Entsperrung, Löschung und System-Admin-Rollenvergabe; geschützte Konten und der letzte aktive System-Admin werden serverseitig berücksichtigt.
- Organisationen und Studiengänge sind pflegbar/deaktivierbar. Die Fakultät für Technik bleibt eine änderbare Vorauswahl; es werden keine realen Studiengänge erfunden. Geburtsdatum und Rückrufnummer sind vorläufig optional. Migration 0002 erhält bestehende Daten; aktive administrativ provisionierte Bootstrap-Konten werden als bestätigt übernommen.
- Frühe dauerhafte Kontomailqueue mit Tokenreferenzen, HMAC-Rekonstruktion statt Klartext-Bearern, begrenzten Wiederholungen und atomaren Leases implementiert. TLS-SMTP ist lokal konfigurierbar; ein Dateitransport dient ausschließlich synthetischen Homeoffice-Tests. Ohne Transport bleibt Registrierung gesperrt. Der bestehende Mailtimer startet nur bei konfiguriertem Transport; Erinnerungen und allgemeines SMTP-Backend/Outbox folgen weiterhin in 0.4.0. Gunicorn-Zugriffslogs lassen Tokenpfade aus.
- 32 lokale Konto-/Runtimeprüfungen erfolgreich, einschließlich befülltem Upgrade 0001 → 0002, parallelem Tokenverbrauch/Versand, Rollen- und Datensatzrechten, Sitzungssperren, SMTP-Simulation, auditbedingtem Rollback und Kontolöschung mit erhaltenem Audit. 24 Betriebs-/Kiosktests ebenfalls erfolgreich. Browsercheck für sechs Kontoseiten bei 1440/390 px sowie Statusseite erfolgreich; Aufnahmen im Design-Guide aktualisiert. Der lokale Chromecheck benötigte Ausführung außerhalb der Sandbox. Dokumentationsprüfung und `git diff --check` erfolgreich.
- [Kontenanleitung und Prüfplan](Konten-und-Anmeldung.md), Datenbankdokumentation, Arbeitsanweisung, Roadmap, Betrieb und Einsteigeranleitung abgeglichen. Offen: Veröffentlichung/Update von 0.2.0 im realen LXC, echte SMTP-TLS-Verbindung und Zustellung, reale Studiengänge, Nutzerabnahme, Wiederherstellung sowie die weiter getrennten Kiosk-/mTLS-/NFC-Nachweise. Keine Installation oder GitHub-Veröffentlichung ausgeführt.

## 2. Dezember 2026 — Version 0.1.2 — Webanzeige nach dem Serverupdate bestätigt

- Nutzer bestätigt nach dem angeforderten Neuladen die passende Webanzeige mit Version 0.1.2 und „Application ready“. Zusammen mit den bereits übermittelten Update-/Statusausgaben sind Versionswechsel, erwartete Revision, aktiver Dienst, Bereitschaft und sichtbare Versionsanzeige bestätigt.
- Dokumentation und lokale Testumgebung auf diese Abnahme abgeglichen. Der Kiosk behält Setupversion 0.1.1; seine sichtbare Anzeige, Dienste, Loopback-Bindung und automatischer Browser-Wiederanlauf sind bereits belegt. Datenerhalt anhand befüllter fachlicher Testdatensätze, Rücksicherung und die übrigen benannten Kiosk-/Sicherheits-/Hardwareprüfungen bleiben offen.
- Nur Dokumentation ergänzt, Version bleibt 0.1.2. Dokumentations- und Formatierungsprüfung erfolgreich. Kein weiterer Installationslauf und kein GitHub-Push ausgeführt.

## 2. Dezember 2026 — Version 0.1.2 — Erstes echtes Serverupdate auf den korrigierten Stand erfolgreich

- Commit `9d2da8f3e9dcf158e13404933a9d5cbd9073ab6b` nach konkreter Nutzerfreigabe nach GitHub auf `main` übertragen und Remote-Revision geprüft. Nutzer führt anschließend den ersten Versionswechsel mit dem korrigierten Skript aus dem aktualisierten Download-Checkout durch.
- Übermittelte Updateübersicht bestätigt Version 0.1.2, erfolgreiche Migration und Commit-/Bereitschaftsprüfung, Exit-Code 0 sowie aktiven Webdienst. Die anschließende Statusprüfung bestätigt erneut Version 0.1.2, Schema `0001`, Homeoffice-Modus und exakt die veröffentlichte Revision. Vorheriger installierter Serverstand war 0.1.0, Revision `5a1ee6fb00074d0cd20a07bacfaaa640f5803ad2`; damit ist ein tatsächlich neuer Stand einschließlich Dienstneustart über den Updateweg nachgewiesen.
- Das Skript meldet `/var/backups/makerlab-pass/20261202T202717Z-tTMu0e` als vollständige lokale Sicherung. Zwei Web-Worker, Port 8080 und ausgeschaltete automatische Updates bleiben bestätigt. Der Kiosk behält seinen separat installierten Setupstand 0.1.1.
- Aktuelle Dokumentation und lokale Testumgebung fortgeschrieben. Datenerhalt anhand befüllter fachlicher Testdatensätze und eine tatsächliche Wiederherstellung sind nicht durch diese Konsolenübersicht nachgewiesen und bleiben offen. Eine neue Browser-/RDP-Aufnahme mit angezeigter Version 0.1.2 steht noch aus. Nur Dokumentation geändert; Dokumentations- und Formatierungsprüfung erfolgreich, kein weiterer Installationslauf oder GitHub-Push durch Codex ausgeführt.

## 2. Dezember 2026 — Version 0.1.2 — Remote Rückmeldung aufgenommen und Korrekturstand zur Veröffentlichung vorbereitet

- Im Anschluss an die Anleitung zur kurzen Serverunterbrechung meldet der Nutzer erneut die funktionierende Remote-Anzeige. Die Rückmeldung ist aufgenommen; konkrete Stop-/Start-Ausgabe, Ausfallanzeige und abschließender Serverstatus wurden nicht mitgeliefert. Keine vollständige unabhängige Fehlerpfadabnahme daraus abgeleitet.
- Aktuellen Projektstatus auf die belegten Tests abgeglichen: Serverreparatur und Bereitschaft, sichtbare RDP-Anzeige, aktive Kiosk-Dienste, Loopback-Bindung und automatischer Browser-Wiederanlauf mit erneuter Anzeige sind bestätigt. Einzelne Startzeit-/Auflösungs-/TLS-Nachweise sowie weitere Betriebs- und Hardwaretests bleiben offen.
- Korrekturstand 0.1.2 mit ausdrücklich lesbarer `REVISION` bei Erstinstallation und Update sowie dokumentiertem ersten Wechsel über das neue Updateskript für die Veröffentlichung vorbereitet. Die bereits erfolgreichen 31 lokalen Betriebs-/Kiosk-/Backendtests gelten unverändert; Dokumentations- und Formatierungsprüfung erneut erfolgreich. Noch kein GitHub-Push dieses Korrekturstands und keine Installation von 0.1.2 im Nutzer-LXC ausgeführt.

## 2. Dezember 2026 — Version 0.1.2 — Sichtbare Wiederherstellung nach Browserende bestätigt

- Nach dem bereits nachgewiesenen automatischen Chromium-Prozessneustart bestätigt der Nutzer auch die wieder funktionierende Remote-Anzeige. Browser-Wiederanlauf einschließlich sichtbarer Serverseite damit im realen Kiosk-LXC erfolgreich geprüft.
- Prüfplan und lokale Testumgebung auf den vollständigen Browser-Wiederanlauf abgeglichen. Nächster noch offener Funktionsnachweis ist die kurze Serverunterbrechung mit selbstständiger Wiederherstellung der Kiosk-Anzeige; die manuellen Testschritte sind dokumentiert, aber noch nicht als durchgeführt gewertet.
- Nur Dokumentation ergänzt, Version bleibt 0.1.2. Dokumentations- und Formatierungsprüfung erfolgreich. Kein Serverdienst durch Codex gestoppt, keine Installation verändert und kein GitHub-Push ausgeführt.

## 2. Dezember 2026 — Version 0.1.2 — Automatischen Chromium Neustart nach Beenden nachgewiesen

- Nutzer beendet die Chromium-Prozesse des Kioskkontos mit `pkill -TERM -u makerlab-kiosk -x chromium`, wartet 15 Sekunden und übermittelt neue Chromium-PIDs ab 826 statt zuvor 465. Der automatische Prozessneustart nach gezieltem Browserende ist damit im realen Kiosk-LXC nachgewiesen.
- Die erneut sichtbare Seite nach genau diesem Wiederanlauftest ist noch vom Nutzer zu bestätigen. Prozesswiederanlauf und sichtbare Seitenwiederherstellung im Prüfplan getrennt gehalten; weitere Verbindungs-/Sicherheits-/Hardwaretests bleiben offen.
- Nur Dokumentation und lokale Testumgebung ergänzt, Version bleibt 0.1.2. Dokumentations- und Formatierungsprüfung erfolgreich. Kein weiterer Prozess durch Codex beendet, keine Installation verändert und kein GitHub-Push ausgeführt.

## 2. Dezember 2026 — Version 0.1.2 — Chromium Prozesskette des Kiosks bestätigt

- Nutzer übermittelt erneut erfolgreichen Kioskstatus, nun vollständige Chromium-PIDs und die Prozessliste des Kioskkontos. Nachgewiesen sind `tigervncserver` PID 88, D-Bus-/Openbox-Sitzung, `browser.sh` PID 183 und dessen Chromium-Hauptprozess PID 465 einschließlich Renderer-/GPU-/Hilfsprozessen.
- Browserprozessprüfung damit erfolgreich; der zuvor unvollständige `pgrep`-Auszug begründet keinen anhaltenden Fehler. Als nächster Funktionsnachweis ist das gezielte Beenden der Chromium-Prozesse des Kioskkontos mit anschließender automatischer Wiederanzeige vorgesehen. Die genaue Startzeit vor der ersten RDP-Anmeldung ist nicht separat protokolliert.
- Prüfplan und lokale Testumgebung fortgeschrieben. Nur Dokumentation geändert, Version bleibt 0.1.2. Dokumentations- und Formatierungsprüfung erfolgreich; keine Prozesse durch Codex beendet und kein neuer GitHub-Push ausgeführt.

## 2. Dezember 2026 — Version 0.1.2 — Aktive Kiosk Dienste und Loopback Bindung nachgewiesen

- Nutzer übermittelt den Kioskstatus mit installierter Version 0.1.1, aktiven Diensten `makerlab-pass-kiosk.service` und `xrdp.service` sowie Serververbindung „OK“.
- Tatsächliche Listener belegt: VNC ausschließlich auf `127.0.0.1:5901` und `[::1]:5901`, RDP auf `*:3389`. Dies bestätigt die vorgesehenen Bindungen; keine zusätzliche Firewallabnahme daraus abgeleitet.
- In der Kopie des exakten Chromium-Prozessaufrufs sind keine PIDs enthalten. Die Browser-Prozessprüfung bleibt offen; als nächster Diagnoseschritt ist die vollständige Prozessliste des Kioskkontos vorgesehen. Kein Absturz und kein erfolgreicher Browserstart vor einer RDP-Anmeldung allein aus der leeren Kopie behauptet.
- Prüfplan und lokale Testumgebung ergänzt, Dokumentations- und Formatierungsprüfung erfolgreich. Version bleibt 0.1.2; keine Runtime- oder Installationsänderung und kein GitHub-Push ausgeführt.

## 2. Dezember 2026 — Version 0.1.2 — Bereite Anwendung auch in der Kiosk Fernanzeige bestätigt

- Im angeforderten Kiosk-Neustarttest übermittelt der Nutzer die Konsolenanmeldung an `makerLab-Pass01T` und eine neue RDP-Aufnahme zu `192.168.1.199`. Sichtbar sind die Seite ohne Browserleisten, Serverversion 0.1.0 und „Application ready“. Die Serverreparatur ist damit auch in der Kiosk-Anzeige sichtbar.
- Die angeforderten Ausgaben des Kiosk-Statusskripts und der Chromium-Prozessprüfung wurden noch nicht übermittelt. Der genaue Browserstart vor einer RDP-Anmeldung nach Containerboot bleibt separat nachzuweisen; keine vollständige Neustartabnahme allein aus Logintext und Bild abgeleitet.
- Kiosk-Prüfplan und lokale Testumgebung ergänzt; nur Dokumentation geändert. Version bleibt 0.1.2, installierte Stände weiter Server 0.1.0 und Kiosk 0.1.1. Dokumentations- und Formatierungsprüfung erfolgreich. Keine neue Installation, kein Neustart durch Codex und kein GitHub-Push ausgeführt.

## 2. Dezember 2026 — Version 0.1.2 — Serverbereitschaft nach gezielter Rechtekorrektur bestätigt

- Nutzer führt im Server-LXC `chmod 0644 /opt/makerlab-pass/current/REVISION` aus und übermittelt danach einen erfolgreichen Statuslauf: Version 0.1.0, Schema `0001`, aktiver Webdienst, Exit-Code 0 und Antwortrevision `5a1ee6fb00074d0cd20a07bacfaaa640f5803ad2`.
- Neue Nutzeraufnahme des Arbeitsplatzbrowsers unter `http://192.168.1.167:8080` zeigt „Application ready“. Die zuvor offene Serverbereitschaft und die gezielte Reparatur sind damit nachgewiesen. Die Aufnahme wurde im Chat geprüft; keine neue Bilddatei angelegt. Aktuell installierte Serverversion bleibt 0.1.0, Kiosk-Setupversion 0.1.1; die lokale Quellversion 0.1.2 wurde noch nicht veröffentlicht oder installiert.
- Dokumentation, Prüfplan und lokale Testumgebung auf den erfolgreichen Befund abgeglichen. Die Anzeige von null aktiven Timern entspricht dem bestätigten Homeoffice-Modus mit ausgeschalteten automatischen Updates und noch deaktivierten Mail-/Erinnerungsmodulen.
- Offen bleiben der erste Anwendungsupdate-Test mit dem korrigierten Skript, Datenerhalt und Serverneustart sowie Kiosk-Browserstart vor einer RDP-Anmeldung nach Containerneustart, Wiederverbindung, Browser-/Verbindungswiederanlauf und die weiteren Sicherheits-/Hardwareprüfungen. Dokumentations- und Formatierungsprüfung erfolgreich; keine weitere Änderung im Nutzer-LXC durch Codex ausgeführt.

## 2. Dezember 2026 — Version 0.1.2 — Leserechte der Revisionsdatei für Installation und Updates korrigiert

- Nutzer übermittelt aus dem Server-LXC Version 0.1.0, erfolgreiche Datenbankprüfung mit Schema `0001`, aktiven Webdienst, fehlgeschlagenen Bereitschaftsstatus mit Exit-Code 22 sowie `640 root:root` für `/opt/makerlab-pass/current/REVISION`. Der Webdienst unter `makerlab-pass` kann die Datei dadurch nicht lesen. Das Schließen des Windows-RDP-Clients ist davon unabhängig; ein Wiederverbindungsnachweis liegt noch nicht vor.
- Ursache in den Betriebsskripten bestätigt: `REVISION` wird nach `build_release` unter umask `027` angelegt und erhält deshalb zunächst unzureichende Leserechte. Erstinstallation und Update setzen nun unmittelbar nach dem Schreiben ausdrücklich Modus `0644`. Eigentümer bleibt root; Datenbank-, Konfigurations- und Sicherungsrechte bleiben unverändert.
- Zentrale Quellversion auf 0.1.2 erhöht. Gezielte Reparatur des laufenden Serverstands mit `chmod 0644` ausschließlich für `REVISION` dokumentiert. Kein Dienstneustart dafür nötig, da die Datei pro Bereitschaftsanfrage neu gelesen wird. Für den ersten späteren Versionswechsel aus 0.1.0/0.1.1 das neue Updateskript aus dem aktualisierten Download-Checkout verwenden; der alte installierte Updater enthält den Fehler weiterhin.
- Lokal geprüft: Installations- und erfolgreicher Updatepfad mit restriktiver umask, Lesefreigabe vor Runtime-/Bereitschaftsprüfung sowie die bisherigen Betriebs-/Kioskprüfungen. Auf Windows wird die explizite Rechtefreigabe im Test nachvollzogen; eine zusätzliche tatsächliche POSIX-Modusprüfung ist für Linux enthalten und hier nicht ausgeführt. Backend-, Dokumentations- und Formatierungsprüfungen erfolgreich. Keine neue Installation oder Rechteänderung im Nutzer-LXC durch Codex ausgeführt.
- Offen: Rückmeldung nach der gezielten Serverreparatur, Bereitschaft und sichtbares „Application ready“, tatsächlicher Versionswechsel mit Datenerhalt und Neustart sowie die übrigen Kiosk-Nachtests. Korrektur lokal vorbereitet, noch nicht nach GitHub übertragen. Installierte Stände bleiben laut Nachweis Server 0.1.0 und Kiosk 0.1.1.

## 2. Dezember 2026 — Version 0.1.1 — Sichtbare RDP Anzeige bestätigt und Serverbereitschaft wieder offen

- Nutzer bestätigt die Remote-Verbindung und zeigt eine Aufnahme der RDP-Sitzung zu Kiosk-IP `192.168.1.199`. Die MakerLab-Pass-Seite ist ohne Browserleisten sichtbar; äußere RDP-Fensterleiste und Scrollbalken bleiben erkennbar. Sichtbare Fernanzeige damit belegt; keine vollständige Auflösungs-, TLS-, Passwort- oder Neustartabnahme daraus abgeleitet.
- Die Seite zeigt Serverversion 0.1.0 und weiterhin „Setup needs attention“. Kiosk-Setupversion 0.1.1 und angezeigte Serverversion getrennt dokumentiert. Die frühere Bestätigung des Setupabschlusses ersetzt nicht die aktuell offene Serverbereitschaft.
- Arbeitsanweisung, Prüfplan, Roadmap, aktueller Projektstatus und lokale Testumgebung fortgeschrieben. Nächster Diagnoseschritt ist die Statusprüfung im Server-LXC einschließlich Leserechten der Datei `REVISION`. Der Installer schreibt diese Datei nach der allgemeinen Freigabe der Release-Dateien unter restriktiver umask; dies ist ein konkreter Prüfhinweis, aber noch kein Nachweis der tatsächlichen Dateirechte auf dem Nutzerrechner. Keine Serverdateien verändert.
- Version bleibt 0.1.1. Dokumentations- und Formatierungsprüfung erfolgreich. Serverbereitschaft, separate Listenerprüfung, Containerneustart, Browser-/Verbindungswiederanlauf sowie TLS-/Passwortprüfung bleiben offen.

## 2. Dezember 2026 — Version 0.1.1 — Erfolgreichen Kiosk Setupabschluss im LXC aufgenommen

- Commit `ae86c90` nach ausdrücklicher Nutzerfreigabe nach GitHub auf `main` übertragen und Remote-Revision geprüft. Das zuvor fehlende Kiosk-Skript ist damit veröffentlicht.
- Nutzer übermittelt aus `makerLab-Pass01T` den erfolgreichen Setupabschluss mit Exit-Code 0 und Quellversion 0.1.1. Gemeldete Konfiguration: Server `http://192.168.1.167:8080`, Bildschirm 1280x800, RDP TCP 3389 und VNC localhost:5901. Anschließendes `git pull` meldet aktuell; die erneute Vorschau endet ebenfalls mit Exit-Code 0 ohne Zieländerung.
- Arbeitsanweisung, Prüfplan, Roadmap und aktueller Projektstatus abgeglichen. Der Setupabschluss ist bestätigt; Kiosk-IP, unabhängige Dienst-/Listenerprüfung, sichtbare Vollbildanzeige, TLS-/Passwortprüfung, Containerneustart sowie Browser-/Verbindungswiederanlauf bleiben offen. Keine vollständige Kiosk-Abnahme oder tatsächliche Portbindung allein aus der Abschlussübersicht abgeleitet.
- Nur Dokumentation und lokale Testumgebung fortgeschrieben; Version bleibt 0.1.1. Dokumentations- und Formatierungsprüfung erfolgreich. Kein erneuter Installationslauf und keine Containeränderung durch Codex ausgeführt.

## 2. Dezember 2026 — Version 0.1.1 — Fehlendes Kiosk Skript beim ersten Download eingegrenzt

- Nutzer meldet erfolgreichen Git-Clone im Kiosk-Container und anschließend `script/setupMakerLabPassKiosk: No such file or directory`. Die neue Version war zu diesem Zeitpunkt nur lokal vorbereitet; der geklonte GitHub-Stand enthielt das Skript noch nicht. Dadurch hat keine Kioskinstallation begonnen.
- Anleitung um die Aktualisierung des bestehenden sauberen Checkouts mit `git pull --ff-only`, Dateiprüfung und erneute schreibfreie Vorschau ergänzt. Die eingegebene Adresse `192.168.1.167:8080` benötigt zusätzlich das Präfix `http://`; vollständige Beispieladresse dokumentiert.
- Kiosk-Implementierung unverändert; die zuvor erfolgreichen 30 lokalen Tests bleiben gültig. Dokumentations- und Formatierungsprüfung erneut erfolgreich. Reale Kioskinstallation und RDP-Abnahme bleiben offen.

## 2. Dezember 2026 — Version 0.1.1 — Kiosk Testterminal vorbereitet und Serverinstallation bestätigt

- Nutzer bestätigt die erfolgreiche Serverinstallation im Homeoffice-LXC. Lokalen Testumgebungsstatus und aktuelle Dokumentation fortgeschrieben; frühere Originalaufnahme unverändert als Zwischenstand erhalten. Neue Diagnoseausgaben wurden nicht vorgelegt. Echter Serverupdate-Test mit Datenerhalt und Neustart bleibt offen.
- Nutzer hat Chromium, Openbox und Windows-Remotedesktop (xrdp) ausgewählt. Erstsetup für einen separaten Debian-13-LXC implementiert: dauerhafter virtueller TigerVNC-Bildschirm, Browserstart per systemd unabhängig von einer RDP-Anmeldung, Wiederanlauf nach Browserende und Wechsel der Server-Erreichbarkeit, RDP mit lokalem TLS-Zertifikat und interaktiv gewähltem Fernanzeige-Passwort. VNC bleibt auf Loopback beschränkt.
- Schreibfreie Vorschau, ausdrückliche Bestätigung vor Installation, Prüfung auf Server-/Kiosk-Zielkonflikte, dediziertes Kioskkonto, Statusskript und Anleitung mit Prüfplan ergänzt. Die Erstinstallation überschreibt keine vorhandene Einrichtung. Zentralversion auf 0.1.1 erhöht; Statusseite kennzeichnet das verfügbare Kiosk-Setup.
- Lokal geprüft: Shell-Syntax, Vorschau, Abbruch, URL-/Bildgrößenvalidierung, Zielkonflikte, erzeugte Dateien, simulierter bestätigter Installationslauf und Browser-Wiederanlauf mit simulierten Netzwerkzuständen. Server-Betriebsskripttests, Backendtests, Dokumentationsprüfung und Formatierung ebenfalls erfolgreich. Linux-Pakete, Konten, Besitzrechte, systemd und RDP sind dabei simuliert; keine reale Kioskinstallation durchgeführt.
- Offen: Debian-LXC-Installation, Chromium-Sandbox und sichtbare RDP-Anzeige, TLS-/Passwortprüfung, Loopback-Bindung, Containerneustart ohne vorherige RDP-Anmeldung, Browser-/Verbindungswiederanlauf. Stations-mTLS, NFC und geschützte Terminalfunktionen noch nicht implementiert; sie werden separat abgenommen. Keine automatische Übertragung auf Server oder Kiosk und kein GitHub-Push ausgeführt.

## 2. Dezember 2026 — Version 0.1.0 — GitHub Freigabe für lokale Netzwerkadressen festgehalten

- Nutzer hat die GitHub-Übertragung des Original-Screenshots einschließlich der sichtbaren lokalen Homeoffice-Adresse ausdrücklich freigegeben. Die Freigabe gilt in diesem Projekt auch künftig für lokale Netzwerkadressen in Dokumentation und Screenshots.
- Freigabe in der Codex-Arbeitsanweisung dauerhaft dokumentiert. Die unveränderte Aufnahme und ihre Dokumentationsverweise sind damit zur Übertragung in das Projekt-Repository freigegeben. Die offene Bereitschaftsprüfung des LXC bleibt davon unberührt.
- Nur Dokumentation ergänzt; Version bleibt 0.1.0. Dokumentations- und Formatierungsprüfung erfolgreich.

## 2. Dezember 2026 — Version 0.1.0 — Nutzer Screenshot des LXC Teststands aufgenommen

- Vom Nutzer bereitgestellte Originalaufnahme unverändert unter `docu/screenshots/lxc-homeoffice-0.1.0-bereitschaft-offen.png` gespeichert und in Design-Guide sowie Einsteigeranleitung eingebunden.
- Screenshot zeigt die im Browser erreichbare Startseite im Homeoffice-LXC mit Version 0.1.0 und der Meldung „Setup needs attention“. Erreichbarkeit dokumentiert; keine vollständige Installations-/Bereitschaftsabnahme daraus abgeleitet.
- README und Betriebsleitfaden auf den beobachteten Teststand bezogen. Prüfung von Dienststatus, Journal und Bereitschaftsendpunkt bleibt offen; keine konkrete Fehlerursache behauptet und keine Installation verändert.
- Nur Dokumentation und Bilddatei ergänzt; Projektversion bleibt 0.1.0. Lokale Verweise, unveränderte Bilddatei und Formatierung geprüft. Die Übertragung dieser Originalaufnahme nach GitHub ist noch nicht erfolgt.

## 2. Dezember 2026 — Version 0.1.0 — Installations und Update Anleitung für Einsteiger ergänzt

- Anleitung unter `docu/Installation-und-Updates.md` erstellt: Container-/Benutzerprüfung, IP-Ermittlung, Konsolenbedienung, Projekt-Download, vorhandener Checkout, schreibfreie Vorschau, Setup-Rückfragen und erster Browseraufruf erklärt.
- Manuellen Updateablauf mit vorheriger Status-/Speicherprüfung, sofortiger Ausführung ohne Rückfrage, Sicherung und Kontrolle danach dokumentiert. Debian-Paketpflege von Anwendungsupdates getrennt und typische Fehlermeldungen erläutert.
- Grenzen der lokalen Updatesicherung und gemeinsamer Wiederherstellung von Daten/Konfiguration/Programmstand beschrieben. Anleitung mit den vorhandenen Skripten und offiziellen Linux-/Git-Dokumentationen abgeglichen; keine Wiederherstellung oder Installation im echten LXC als bereits geprüft ausgegeben.
- README, Betriebsleitfaden und Codex-Arbeitsanweisung verlinken die neue Anleitung. Nur Dokumentation geändert; Projektversion bleibt 0.1.0. Dokumentations- und Formatierungsprüfung sowie Syntaxprüfung aller 22 Bash-Beispiele erfolgreich; keine Installations-/Updatebefehle dabei ausgeführt.

## 2. Dezember 2026 — Version 0.1.0 — Ersten Installationsstand mit Webseite implementiert

- Nutzer hat einen Debian-13-LXC im Homeoffice erstellt und arbeitet als root über die Proxmox-Konsole. Bestätigte Testadresse ausschließlich in ignorierter lokaler Konfiguration gespeichert. GitHub-Commit und Push für diesen Stand ausdrücklich beauftragt.
- Flask-Startseite, WSGI, reproduzierbare Hash-Lockdatei, SQLAlchemy-Grundmodelle für Personen/Konten/Audit und Alembic-Migration `0001` implementiert. Startseite zeigt zentrale Version und tatsächliche Bereitschaft; Anmeldung und Fachmodule bleiben offen.
- Runtime-CLI für sichere Konfiguration, Migration, Prüfung, optionale interaktive Adminanlage und Diagnose umgesetzt. Adminpasswort nur als Hash, Kontoanlage und Audit gemeinsam gespeichert. Nicht verfügbare Mailbefehle melden einen Fehler; zugehörige Timer bleiben deaktiviert.
- Setup um ausdrücklichen Homeoffice-Modus mit privater HTTP-Adresse, Quellenprüfung, Dienststart und Webseitenprüfung erweitert. Produktionsmodus behält HTTPS bei. Automatische Updates im Homeoffice standardmäßig aus; echte Installation verlangt weiterhin `JA` im Skript.
- README, Betriebsanleitung, Arbeitsanweisung, Datenbankentwurf, Design-Guide und Roadmap auf tatsächlichen Umfang abgeglichen. Der Meilenstein 0.1.0 bleibt bis zu den offenen Modellen/Übersetzungsarbeiten und der realen LXC-Installations-/Updateabnahme in Umsetzung.
- Lokal geprüft: Backend-Konfiguration, Migrationen mit Datenerhalt, Statusseite/Bereitschaft, optionale Adminanlage sowie Skriptvorschau, Abbruch und ausgewählte Updatefehlerpfade. Browserprüfung der tatsächlichen Startseite mit separatem Headless-Chrome bei 1440 und 390 Pixeln; Screenshots im Design-Guide ergänzt. Installation, Neustart und Update im echten LXC bleiben offen.

## 2. Dezember 2026 — Version 0.0.0 — Arbeitsanweisung für Codex erstellt und Anforderungen abgeglichen

- Arbeitsanweisung unter `docu/Arbeitsanweisung-Codex.md` angelegt: Reihenfolge für frühen Server-/Kiosk-LXC-Betrieb, USB-NFC-Test, Besuche, Profilfreigaben, Dashboard, Monatswertung und Anwesenheitslevel beschrieben.
- Nutzerentscheidungen einschließlich Ausschluss von Mitarbeitenden festgehalten. Personengruppe von Kontorolle getrennt; Doppelstatus, Wertungsbeginn, Rangnamen/-schwellen und weitere offene Regeln als noch zu klären ausgewiesen.
- Datenbankentwurf um Datenbedarf für Besuche, Freigaben und abgeleitete Wertungen ergänzt. Design-Guide um die geplanten Dashboard-/Profilzustände erweitert; keine neuen Screenshots oder Laufzeitoberflächen erstellt.
- USB-Anschluss am Proxmox-Host gegenüber entferntem Arbeitsplatz-PC im Betriebsleitfaden unterschieden; gezielte Gerätefreigabe, lokaler Lesedienst und konkrete Reader-/Wiederanlaufprüfungen dokumentiert. Keine Gerätefreigabe eingerichtet oder Hardwareabnahme behauptet.
- README, Roadmap und Projektdokumentation verlinken die Arbeitsanweisung. Dokumentationsprüfung und Prüfung auf Formatierungsfehler ausgeführt; offene LXC-, Hardware- und Funktionsnachweise bleiben in der Arbeitsanweisung benannt. Projektversion bleibt 0.0.0.

## 2. Dezember 2026 — Version 0.0.0 — Studierenden-Dashboard und Erfahrungsränge als Entwurf ergänzt

- Nutzerentscheidung dokumentiert: öffentliche Anwesenheitsanzeige und Challenge ausschließlich für Studierende; Mitarbeitende und deren Stunden bleiben ausgeschlossen. Behandlung von Doppelstatus und Statuswechseln noch offen.
- Optionalen Ausbau um Monats-Challenge und kumulatives Anwesenheitslevel aufgenommen. Rookie, Explorer, Maker, Veteran und Senior Maker mit Stundenschwellen als unbestätigte Vorschläge festgehalten; keine Zielversion zugesagt.
- Separate, zunächst ausgeschaltete Profilfreigaben für Anwesenheitsanzeige, Challenge und öffentliche Ranganzeige vorgesehen. Eigene Dashboard-Seite von der unveränderten Logoanzeige am NFC-Terminal getrennt; Publikum und Datenschutzabstimmung bleiben offen.
- Anwesenheitslevel ausdrücklich von Qualifikation und Berechtigungen getrennt. Offene Besuche, Korrekturen, Monatswechsel, Ranggrenzen und Schutz ausgeblendeter Namen als spätere Prüfpunkte aufgenommen.
- Roadmap, Projektdokumentation und README ergänzt. Nur Dokumentation geändert; keine Dashboard-, Challenge- oder Rangfunktion implementiert. Projektversion bleibt 0.0.0.

## 2. Dezember 2026 — Version 0.0.0 — Frühen LXC-Testbetrieb und Anwesenheit eingeplant

- Server-LXC-Einrichtung und Betriebssystem-Updates an den Projektanfang gesetzt; Erstinstallation und erster Anwendungsupdate-Test einschließlich Datenerhalt und Neustart bereits in 0.1.0 eingeplant. Die vertiefte Fehler- und Wiederherstellungsabnahme bleibt in 0.6.0.
- Eigenen Kiosk-Testcontainer in 0.1.1 aufgenommen: minimale grafische Sitzung mit Fernanzeige und automatisch gestarteter Browser als Simulation eines Raspberry Pi mit Bildschirm. Browser-/Anzeigeverfahren und Ressourcen bleiben festzulegen; NFC zunächst simuliert, reale Hardware später separat prüfen.
- Anwesenheitsbuchungen mit Kommen-/Gehen-Zeiten je Besuch, Auslastungsauswertung und geschützten personenbezogenen Nachweisen für einen möglichen Versicherungsfall in 0.5.0 eingeplant. Mehrfachscans, vergessene Abmeldungen und nachvollziehbare Korrekturen in die Anforderungen und Pilotabnahme aufgenommen.
- Roadmap, Projektdokumentation, Betriebsleitfaden, Datenbankentwurf und README abgeglichen. Bedienung, Rechte, Aufbewahrung, Löschung und Auswertungen/Exporte vor dem Pilot mit echten Anwesenheitsdaten abstimmen. Eine vollständige Historie aller NFC-Scans bleibt eine separate offene Entscheidung.
- Dokumentationsprüfung erfolgreich: lokale Verweise, UTF-8, Formatierung, Version und Timeline-Reihenfolge geprüft. Nur Planung und Dokumentation geändert; keine Container installiert oder aktualisiert und keine Laufzeitfunktion implementiert. Projektversion bleibt 0.0.0.

## 1. Dezember 2026 — Version 0.0.0 — Weiteren Kartenleser als Kandidaten aufgenommen

- Nutzerlink mit ASIN `B0H8CRTRMV` ohne Such-/Trackingparameter dokumentiert. Die übermittelte URL bezeichnet einen schwarzen Chipkartenleser für Personalausweis und Bankkarten; als weiteren Reader-Kandidaten aufgenommen.
- Produktseite war nicht auslesbar; kontaktloses NFC, Tag-UID-Auslesung, Hersteller/Modell, Anschluss und Terminal-Unterstützung bleiben zu verifizieren. Keine Daten ähnlich benannter Angebote übernommen und keine Gleichsetzung mit dem ACR1252U vorgenommen.
- Hardwareliste und Prüfplan, Projektdokumentation, Roadmap und README ergänzt. Reader-Auswahl bleibt bis zum Nachweis der benötigten Funktionen offen. Dokumentationsprüfung erfolgreich; keine Hardware bestellt oder getestet. Projektversion bleibt 0.0.0.

## 1. Dezember 2026 — Version 0.0.0 — Produktverweis B0GWH8XZDP aufgenommen

- Vollständigen Amazon-Produktlink mit ASIN `B0GWH8XZDP` ohne Such-/Trackingparameter in die zentrale Hardwareliste aufgenommen. Die Produktseite war nicht auslesbar; die Suche nach der ASIN lieferte keine Produktidentifikation.
- Produktname, Kategorie und technische Daten bleiben offen. Keine Zuordnung zum Reader oder zu den Tags und keine Übernahme von Angaben anderer Artikel. Dokumentationsprüfung erfolgreich; Projektversion bleibt 0.0.0.

## 1. Dezember 2026 — Version 0.0.0 — Eltichorix Anti-Metall-Tags ergänzt

- Nutzerlink mit ASIN `B0HKVJ41SZ` ohne Such-/Trackingparameter aufgenommen. Laut URL-Bezeichnung handelt es sich um einen wiederbeschreibbaren Eltichorix-Artikel mit Anti-Metall-Schicht; als NFC-Tag-Kandidat für Aluminiumkarten `B0HGPYQF99` dokumentiert.
- Produktseite war nicht auslesbar. Chiptyp, Funkstandard, UID-Eigenschaften, Maße und Schichtaufbau bleiben unbestätigt; weder Daten anderer Eltichorix-ASINs noch des NTAG215-Artikels übertragen.
- Hardwareliste und Prüfplan sowie README, Projektdokumentation und Roadmap um den konkreten Kandidaten ergänzt. Produktdaten, Reader-Kompatibilität, Befestigung und Lesbarkeit auf Aluminium praktisch prüfen. Keine Hardware bestellt oder getestet; Projektversion bleibt 0.0.0.

## 1. Dezember 2026 — Version 0.0.0 — Aluminiumkarten als möglichen NFC-Träger aufgenommen

- Vollständigen Nutzer-Produktlink mit ASIN `B0HGPYQF99` ohne Such-/Trackingparameter in die Hardwareliste aufgenommen. Die URL-Bezeichnung nennt Aluminiumkarten/-blech zur Laserbeschriftung; die Produktseite bleibt nicht auslesbar und es gibt keine bestätigte integrierte NFC-Funktion.
- Artikel als möglichen beschriftbaren Träger eingeordnet. Keine unbestätigten Produktmaße, Mengen, Beschichtungen oder Zuordnungen zu früheren Kurzlinks übernommen.
- Einfluss von Metall auf NFC anhand der Herstellerinformationen von STMicroelectronics dokumentiert. Metallentkopplung, Befestigung und Lesbarkeit im fertigen Aufbau sowie Funktion nach der Beschriftung in den Hardware-Prüfplan aufgenommen.
- README, Projektdokumentation und Roadmap ergänzt. Konkrete Produktdaten, Laserbeschriftbarkeit und NFC-Aufbau bleiben zu prüfen. Keine Hardware bestellt oder praktisch getestet; Projektversion bleibt 0.0.0.

## 1. Dezember 2026 — Version 0.0.0 — Weiteren nicht auflösbaren Produktverweis ergänzt

- Amazon-Kurzlink `https://link.amazon/B0clUO8Xd` aufgenommen. Direkter Webabruf und Suche liefern keine Produktidentifikation; Zuordnung und Beschreibung bleiben bis zum Produktnamen oder vollständigen Produktlink offen.
- Roadmap und offene Hardwareentscheidungen auf die zentrale Liste der Kurzlinks bezogen. Dokumentationsprüfung erfolgreich; keine Hardware- oder Installationsänderung. Projektversion bleibt 0.0.0.

## 1. Dezember 2026 — Version 0.0.0 — Weiteren Hardware-Produktlink aufgenommen

- Nachgereichten Amazon-Kurzlink `https://link.amazon/B09VMNb1o` in die Hardwareliste aufgenommen. Direkter Webabruf und Suche konnten das Produkt nicht identifizieren; keine Produktbeschreibung oder Zuordnung zum Reader geraten.
- Projektdokumentation und Roadmap auf fünf unterschiedliche, noch zuzuordnende Kurzlinks aktualisiert. Reader-Bestätigung und vollständiger Produktlink beziehungsweise Produktname bleiben offen. Projektversion bleibt 0.0.0.

## 1. Dezember 2026 — Version 0.0.0 — Reader, Tags und Produktverweise dokumentiert

- Hardwareliste im Betriebsleitfaden ergänzt: bisher besprochene Reader-Option ACS ACR1252U mit Herstellerbeschreibung sowie vom Nutzer verlinkte NTAG215-Tags unter Amazon-ASIN `B0CSW9R7P7`.
- Reader-Daten anhand ACS und NTAG215-Chipdaten anhand NXP dokumentiert. Erwartete Kompatibilität als Ableitung aus den Funkstandards gekennzeichnet; konkrete Terminal-/Reader-/Tag-Kombination noch nicht getestet.
- Vier unterschiedliche Amazon-Kurzlinks erhalten; den dreifach genannten Link nur einmal aufgenommen. Beide nachgereichten langen Produktlinks anhand derselben ASIN zu einem Produkt zusammengeführt und ohne Such-/Trackingparameter dokumentiert. Die Zuordnung der Kurzlinks zum Reader beziehungsweise zu Tags bleibt offen.
- Amazon-Seiten waren nicht auslesbar und der Browserzugriff nicht verfügbar. Deshalb keine unbestätigten Angaben zu Liefermenge, Tag-Abmessungen, Material oder Klebeschicht übernommen und keine Reader-Zuordnung aus den Kurzlinks geraten.
- Hardware-Prüfplan um Modell-/Anschlusskontrolle, UID-Auslesung, Reader-Wiederanlauf, Tagwechsel und Test im fertigen Schlüsselanhänger ergänzt. README, Projektdokumentation und Roadmap verweisen auf die Hardwareliste.
- Offen: Reader-Bestätigung und Anschlussvariante, Produktnamen beziehungsweise vollständige Links für die verbleibenden Kurzverweise, Tag-Bauform und praktische Abnahme. Keine Hardware bestellt und keine Installation geändert. Projektversion bleibt 0.0.0.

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
