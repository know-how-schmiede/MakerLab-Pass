# Oberflächenprüfungen und frühere Teststände

[README](../README.md) · [Bedienung: Konten und Anmeldung](Konten-und-Anmeldung.md) · [Betrieb](Betrieb.md) · [Designvorlagen](Design-Guide.md) · [Timeline](Timeline.md)

**Version:** 0.6.18 · **Stand:** 15. Dezember 2026 · **Status:** Lokale Prüfaufnahmen und historische Betriebsnachweise

Dieses Dokument sammelt lokale Browserprüfungen, synthetische Testbilder und frühere Betriebsbeobachtungen. Die aktuellen Nutzeraufnahmen erläutern die [Bedienung der Anwendung](Konten-und-Anmeldung.md#bedienung-mit-bildschirmaufnahmen-024). Gestaltungsvorlagen stehen ausschließlich im [Design-Guide](Design-Guide.md).

## Lokale Prüfung 0.6.18: Startseitenlisten und 100 Logeinträge

Synthetische Daten in temporären Installationen: anstehende Termine korrekt auf drei begrenzt und chronologisch sortiert; vergangene, abgeschlossene, abgesagte Termine sowie unveröffentlichte/archivierte Inhalte ausgeschlossen. Winter- und Sommerzeit für Europe/Berlin geprüft. Drei aktuelle veröffentlichte Einweisungen verschiedener Module, Sprachvorzug und neueste Version je Sprache, korrekte Veröffentlichungssortierung, fehlendes Veröffentlichungsdatum und HTML-Escaping abgedeckt. Öffentliche Ausgabe enthält weder interne Beschreibungen/Kontakte noch Ersteller, Notizen oder Checklisten. Geschützte Übersichten bleiben hinter der Anmeldung. Englische Leermeldungen und deutsche Sprachwahl sowie gesonderte Datenbankfehlermeldung mit HTTP 503 geprüft.

Logvorschau anhand von mehr als 100 Ereignissen einschließlich unterbrochenem Export und noch ausstehenden Einträgen geprüft: exakt 100 eindeutige Export-IDs, neueste zuerst, keine Duplikate. Downloadliste und Rechteprüfungen bleiben erhalten. Gesamtergebnis der lokalen Regressionen siehe [Timeline](Timeline.md). Visuelle Prüfung bei breitem und schmalem Browserfenster sowie reale Serverübernahme noch offen; keine neue Bildschirmaufnahme oder Produktionsabnahme behauptet.

## Lokale Prüfung 0.6.17: Englisch und anonyme Sprachwahl

Sechs neue synthetische Sprachprüfungen decken den englischen Standard einschließlich Startseite, Anmeldung, Registrierung, Passwort- und Hilfeseiten ab. Deutsch wird ausschließlich nach explizitem POST für dieselbe Browsersitzung verwendet; unabhängige Sitzungen bleiben englisch. Root-Formular erzeugt einen gültigen CSRF-Wert, Auswahl und lokales Rückleitungsziel werden geprüft, ungültige/multiple Werte, GET und fehlendes CSRF abgewiesen. Sichere lokale Login-Query bleibt erhalten. Anmeldung rotiert die Sitzung, gespeicherte Profilsprache gewinnt, neue Profile bleiben Englisch. Authentifizierte öffentliche Umschaltung verändert keine Kontopräferenz, und der Terminaldienst enthält keine Sprachroute. Bestehende Homepage-/Hilfe-/Footer-/Spamhinweisprüfungen an den wieder konsistenten Standard angepasst.

Browserzugang für die visuelle Prüfung erneut versucht; nach Inaktivitätsreset weiterhin **browser access host is unavailable**. Keine visuelle Desktop-/Mobilabnahme oder neuen Screenshots behaupten. Kein Vorschauprozess gestartet, keine Produktionsanmeldung, tatsächliche E-Mail oder Einstellung durch Codex ausgelöst. Alle **535 Pythonprüfungen ohne Fehler oder ausgelassene Tests** in vier isolierten Testprozessen erfolgreich. Zusätzlich alle **23 Betriebs-/Updateprüfungen**, JavaScript-Syntaxprüfung, Dokumentationsprüfung mit 144 Markdown-/HTML-Dokumenten und 1147 lokalen Verweisen sowie git diff --check erfolgreich. Die öffentliche Kopfgestaltung benötigt nach Serverübernahme den visuellen Nachtest.

## Lokale Prüfung 0.6.16: öffentliche Startseite

Drei neue Startseitenregressionen prüfen die freigegebenen deutschen Nutzentexte, genau drei Kacheln, Hinweis auf zukünftige Daten, echte Registrierungs-/Anmeldelinks, bestehende Logoreferenz, Spamhinweis, Version nur im Footer/Haupttitel, Ausschluss von Personen-/Installationsdetails und unveränderte Bereitschaftsantworten. Sprachabgrenzung zwischen deutscher öffentlicher Startseite, englischer anonymer Anmeldung und persönlicher Kontopräferenz geprüft. Bestehende Hilfe-/Footerprüfungen berücksichtigen nur für / die geänderte Sprache. Capture-Runtime-Werkzeug erwartet die neue Nutzentitelzeile statt Application ready; JavaScript-Syntaxprüfung erfolgreich.

Browserzugang zur visuellen Prüfung erneut abgefragt, jedoch technisch nicht verfügbar. Keine Screenshots erzeugt oder Desktop-/Mobilabnahme behauptet. Kein lokaler Vorschauprozess gestartet, keine echte Registrierung oder Mail ausgelöst und keine Produktionskonfiguration verändert. Alle **529 Pythonprüfungen ohne Fehler oder ausgelassene Tests** in vier isolierten Testprozessen erfolgreich. Zusätzlich alle **23 Betriebs-/Updateprüfungen**, JavaScript-Syntaxprüfung, Dokumentationsprüfung mit 134 Markdown-/HTML-Dokumenten und 1118 lokalen Verweisen sowie git diff --check erfolgreich. Reales Serverupdate sowie visuelle Desktop-/Mobilprüfung bleiben offen.

## Lokale Prüfung 0.6.15: Spamhinweis und SMTP-Auswahl

Öffentliches HTML von /login enthält den wichtigen deutsch-/englischsprachigen Spam-/Junkhinweis vor dem Passwortfeld. Neue SMTP-Auswahl und Hilfetexte sind im deutschen Katalog enthalten; alle 526 Pythonprüfungen inklusive Sprachkatalogabdeckung erfolgreich. Versuch der visuellen Browserprüfung an einer eigenen temporären Loopback-Testinstanz mit synthetischen Konten technisch abgebrochen: Browserzugang nicht verfügbar, anschließender nativer Zugriff mit abgelaufener Tool-Fortsetzung fehlgeschlagen. Keine Desktop-/Mobil-Sichtprüfung oder Screenshotabnahme behaupten. Reale Anmeldeseite und Mailauswahl nach Serverupdate sowie visueller Nachtest bleiben offen. Keine echte Mail oder Produktionsänderung durch Codex.

## Lokale Prüfung 0.6.14: Teilnehmergrenze und ausgebuchte Termine

tools/preview_appointments.py und tools/capture-appointments.mjs verwenden ausschließlich synthetische Konten/Termine auf Loopback ohne SMTP. Der Browser trägt bei der Neuanlage 8 Teilnehmer ein und setzt beim Bearbeiten eines anderen Termins die Grenze auf 1. Nach einer Buchung sieht ein weiterer berechtigter Nutzer Ausgebucht ohne Buchungsbutton. Die registrierte Person kann weiterhin stornieren; nach Neuladen ist der Platz frei und der andere Nutzer kann buchen. Grenzen erscheinen auch in der persönlichen Tabelle. Deutsch/Englisch bei 1440/390 px, Version 0.6.14 im Titel, beschriftete Felder und fehlender horizontaler Seitenüberlauf geprüft. Acht neue synthetische Bilder bei den [Bedienungsschritten](Einweisungen.md#maximale-teilnehmerzahl-ab-0614); Erstellung auf Desktop, volle Belegung mobil und Desktop-Tabelle visuell kontrolliert. Reale Serverübernahme und fachliche Abnahme offen.

## Lokale Prüfung 0.6.13: Termine im persönlichen Menü

Mit tools/preview_appointments.py und tools/capture-appointments.mjs ausschließlich synthetische Konten und Termine auf Loopback geprüft; SMTP deaktiviert. Deutsch-/Englischbrowser bei 1440/390 px zeigt nach tatsächlicher persönlicher Bestätigung weiterhin alle drei Termine in der neuen Tabelle, obwohl die persönlichen Hinweise erledigter Einweisungen leer sind. Tabelle entspricht dem Nachweisaufbau, zeigt keine fremden Teilnehmernamen, hat beschrifteten Scrollbereich und verhindert horizontalen Seitenüberlauf. Details markieren ausschließlich den persönlichen Menüpunkt Termine und führen zurück zur Tabelle. Browser-Seitentitel zeigt Version 0.6.13. Vier neue synthetische Bilder bei den [Bedienungsschritten](Einweisungen.md#persönliches-menü-termine-ab-0613), deutsche Desktop-/Mobilansicht visuell kontrolliert. 51 gezielte Pythonprüfungen erfolgreich; reales Backendupdate und Nutzerabnahme offen.

## Lokale Prüfung 0.6.12: persönliche Einweisungstermine

tools/preview_appointments.py erzeugt eine isolierte Installation auf Loopback mit synthetischem Mitarbeiter, Admin und drei Teilnehmern; SMTP ist deaktiviert. tools/capture-appointments.mjs verwendet getrennte unsichtbare Browsersitzungen. Chrome bei 1440/390 px prüft beschriftete Eingaben, fehlenden horizontalen Überlauf, geladene Bilder und zentrale Version 0.6.12 im Seitentitel. Echte Erstellung/Bearbeitung/Buchung, geschlossenen Übersichtsbereich und Direktlink, Zahl und sichtbare Teilnehmer, persistierten Gruppenentwurf mit nur einem Anwesenden, gemeinsame Bestätigung, anschließende persönliche Namensbestätigung sowie fehlende Bestätigung beim No-Show durchgeführt. Deutsch/Englisch geprüft, 16 synthetische Bilder bei den [Bedienungsschritten](Einweisungen.md#persönliche-einweisungstermine-ab-0612) eingebunden. Deutsche Desktop-Anwesenheit und mobile Verwaltung visuell kontrolliert.

Die lokale Prüfung ist keine reale Nutzer- oder Serverabnahme. Schema 0025 wird nur in temporären Installationen migriert; reale Übernahme und fachliche Abnahme offen. Keine echte Installation, echten Konten oder Mailkonfiguration verändert.

## Lokale Prüfung 0.6.11: nur unbearbeitete Module zuweisen

Mit tools/preview_module_access.py ausschließlich synthetische Konten und Einweisungen auf Loopback angelegt. tools/capture-module-access.mjs bestätigt bei 1440/390 px: bereits begonnene und abgeschlossene Module fehlen im Auswahlfeld training_id, das neue Modul erscheint trotz mehrerer Sprachen genau einmal. Die Sprache der Beschriftung folgt dem Teilnehmerkonto, die Oberfläche dem angemeldeten Admin. Ein Konto mit Nachweisen für alle Module erhält den Leerhinweis und keinen leeren Zuweisungsselect; die separate Präsenznachweisauswahl bleibt vorhanden. Tatsächliche Zuweisung des neuen Moduls erfolgreich.

Deutsch und Englisch, beschriftete Eingaben, Bildressourcen, Versionsanzeige und fehlender Gesamtseitenüberlauf geprüft. Sechs synthetische Bilder erzeugt; deutsche Desktop-/Mobilauswahl und englischen mobilen Leerzustand visuell kontrolliert. Drei neue Regressionen prüfen personenbezogene Historie über Versionen/Sprachen, anerkannte gegenüber ausstehenden/abgelehnten/gelöschten Zertifikaten, abgelaufene/widerrufene Nachweise, unveränderte Fachdatensätze bei GET, repräsentative Sprach-/Versionswahl sowie erhaltenes Pausieren/Freigeben und die getrennte Präsenznachweisauswahl. Insgesamt **79 Modulzugangs-, Einweisungs-, Zertifikats-, Aufgaben-, Hiwi-, Sprach- und Selbsttestprüfungen ohne Fehler oder ausgelassene Tests erfolgreich**. [Bedienung und Bilder](Einweisungen.md#modulzugang-nur-unbearbeitete-module-ab-0611), Ergebnisse in der [Timeline](Timeline.md). Echte Serverübernahme und Nutzerabnahme offen.

## Lokale Prüfung 0.6.10: eigene Hiwi-Zuweisung außerhalb des Klappkatalogs

Gemeldete Aufnahme zeigt eine unbegonnene Admin-Zuweisung, eine geschlossene allgemeine Einweisungsliste und Verwaltungszähler null. Mit tools/preview_own_training.py ausschließlich synthetischen Hiwi nach Teamanlage ohne E-Mail-Bestätigung und echter Admin-Zuweisung erzeugt. tools/capture-own-training.mjs bestätigt eigene sichtbare Aufgabe mit Anzahl eins bei Verwaltungszähler null, geschlossenen allgemeinen Katalog, Direktlink zu Meine Einweisungen mit öffnendem Zielbereich, echten Start und anschließendes Fortsetzen desselben Durchlaufs. Keine reale Konto-/Serveränderung.

Deutsch und Englisch bei 1440/390 px geprüft. Sechs synthetische Bilder erzeugt; Desktop-Zuweisung, deutsche Mobilansicht und Fortsetzen visuell kontrolliert. Beschriftungen, Ressourcen, Versionsanzeige und fehlender Gesamtseitenüberlauf geprüft. Drei neue Fachprüfungen decken den vollständigen Hiwi-Ablauf von unbegonnener Zuweisung bis zum gültigen Abschluss, personenbezogene Abgrenzung, Pause/Archiv/Entwurf, fünf Einträge mit Gesamtzahl und Sprach-Direktlink ab. Insgesamt 44 gezielte Portal-/Hiwi-/Aufgaben-/Sprach-/Status-/Archivprüfungen erfolgreich. [Bedienung und Bilder](Einweisungen.md#eigene-zugewiesene-einweisungen-auf-der-übersicht-korrektur-0610). Version bleibt 0.6.10, Schema 0024; reale Übernahme/Abnahme offen.

## Lokale Prüfung 0.6.10: Datensicherung und Hiwi-Ansichten

Mit tools/preview_backups.py zwei getrennte Loopback-Installationen und ausschließlich synthetische Konten/Dateien/Nachrichten verwendet. tools/capture-backups.mjs prüft bei 1440/390 px die System-Admin-Sicherungsseite, ZIP-Export ohne Browsercache, bestätigten Import in die zweite Installation, erzwungene Abmeldung und erneute Anmeldung sowie den Downloadlink zur vorherigen Zielsicherung. Hiwi-Konten, Einweisungsstand und Teamchat zeigen E-Mail statt fremden Profilfeldern; private Testnamen/-adresse dürfen auch im HTML nicht vorkommen.

Zehn synthetische Bilder erzeugt, alle Desktop-/Mobilansichten visuell kontrolliert. Auch die persönliche Aufgabenliste zeigt nur E-Mail, Modul, fachlichen Status und ein Leseziel, keine Durchführungsaktion. Beschriftete Eingaben, Bildressourcen, Versionsanzeige und fehlender Gesamtseitenüberlauf automatisiert geprüft. [Sicherungsbedienung](Datensicherung.md), [Hiwi-Konten/Einweisungen](Konten-und-Anmeldung.md#hiwi-datenschutz-ab-0610) und [Chatbilder](Chat-und-Nachrichten.md#hiwi-chat-ohne-fremde-profildaten-ab-0610). Die lokal erzeugten Quell-/Zieldaten sind kein reales Deployment. Vollständige Regression mit 482 Pythonprüfungen in vier disjunkten, isolierten Modulgruppen sowie 38 Betriebs-/Kiosk-/Readerskripttests ohne Fehler oder ausgelassene Prüfungen erfolgreich. Fach-/Fehler-/Berechtigungs- und Regressionsergebnisse stehen in der [Timeline](Timeline.md); reale Übernahme und Abnahme bleiben offen.

## Lokale Prüfung 0.6.9: kompaktere Oberfläche

Mit `tools/preview_ui_cleanup.py` und `tools/capture-ui-cleanup.mjs` ausschließlich synthetische Konten, Karten, Einweisungen und Nachrichten auf Loopback verwendet. Isolierter Chrome bei 1440 und 390 px bestätigt:

- Reihenfolge Tagesdateien → Aufbewahrung/Aktionen → Export, geschlossene Aktionsgruppen und sortierte erkennbare Einstellungsbuttons.
- Kontofilter in vier Desktopspalten, breite Suche neben Anwenden, kompakte Filterkarte und Kontoanlage mit Symbol.
- Zusammengehörige Haupt-/Statuszeilen mit korrekten Spaltenbreiten und Buttons in Konten, NFC-Karten, Modulen und persönlichen Aufgaben; synthetische Karte erfolgreich gesperrt und wieder aktiviert.
- Geschlossene verfügbare Einweisungen/Module, automatisch öffnender Direktlink und fette Nachweistitel.
- Eigene Ungelesen-Hinweise und berechtigten Teamhinweis, Ein-/Ausblenden und Zähleraktualisierung ohne Lesebestätigung; kein Teamhinweis für Teilnehmer und kein Protokollzugang für Mitarbeiter.
- Beschriftete Eingaben, geladene Bildressourcen, zentrale Versionsanzeige und keine horizontal überbreite Gesamtseite; mobile Tabellen bleiben innerhalb ihres Scrollbereichs.

Vierzehn aktuelle Laufzeitbilder erzeugt; alle sieben Desktopansichten sowie Konten, Übersicht und Protokolle mobil visuell kontrolliert. Weitere Ansichten unter [Konten](Konten-und-Anmeldung.md#kompakte-kontenverwaltung-und-einstellungen-ab-069), [Einweisungen](Einweisungen.md#kompakte-einweisungsansichten-ab-069), [NFC](NFC-und-Anwesenheit.md#kompaktes-kartenregister-ab-069), [Chat](Chat-und-Nachrichten.md#nachrichtenhinweise-auf-der-übersicht-ab-069) und [Protokolle](Protokollierung.md#kompakte-anordnung-ab-069). Vollständiger Fachregressionslauf und Dokumentationsprüfung mit Ergebnissen in der [Timeline](Timeline.md). Echte Serverübernahme und Nutzerabnahme bleiben offen.

## Lokale Prüfung 0.6.4: Erstpasswort-Hinweis im Terminal

Native Qt-App und lokaler Kiosk zeigen bei ausstehendem Erstpasswortwechsel die feste Meldung ohne Person/Einweisungen. Native Aufnahme und Desktop-/Mobilbrowser prüfen Klartext, Umbruch und Entfernen bei Abheben/Netzfehler sowie normale Anzeige nach Passwortwechsel. mTLS-API bleibt für Buchungen gesperrt. Nutzer hat die ursprüngliche Ursache bestätigt; neue Meldung auf dem echten Zielterminal nach Aktualisierung noch offen.

## Lokale Prüfung 0.6.4: Kartenlöschung und neue Registrierung

Bestätigungsseite mit Person/Kartennummer, unveränderter Abbruch, Löschung und komplette Neuregistrierung derselben synthetischen UID prüfen. Neues Matrixrecht, Kontohinweise und nicht wiederverwendete Kartennummern sind im Fachprüfplan erfasst. Keine echte Nutzerkarte geändert; unbekannte Ursache der fehlenden Anzeige nicht als behoben darstellen.

Browserablauf bei 1440/390 px erfolgreich: Löschbestätigung öffnen/abbrechen, ausdrücklich löschen, dieselbe UID in einem neuen Stationsauftrag aufnehmen und speichern; neue Kartennummer und 404 für die alte Kartenadresse geprüft. Konto mit offenem Erstpasswortwechsel zeigt den konkreten Terminalhinweis. Acht zusätzliche synthetische Aufnahmen erstellt, Desktop-Löschbestätigung und mobile neue Zuordnung visuell kontrolliert. Beschriftungen, Bildressourcen, Versionsanzeige und fehlender horizontaler Überlauf geprüft.

## Lokale Prüfung 0.6.4: Erfassungsstationen ersetzen Readerkopplung

Neue Stationsübersicht an derselben Portaladresse, Kontowahl und Stationsvorauswahl, Status verfügbar/belegt/offline und fehlende Einrichtung prüfen. Kein Kopplungscode oder alter Konto-Scanweg mehr. Browseraufnahmen ausschließlich mit synthetischen Konten/Karten erstellen; Bedienungsbilder und Abnahmegrenzen in der [NFC-Anleitung](NFC-und-Anwesenheit.md#erfassungsstationen-statt-readerkopplung-ab-064), Endergebnisse in der Timeline.

Bei 1440/390 px erfolgreich geprüft: leere Übersicht, verfügbare/offline Station, Kontowahl mit vorausgewählter Station, Wartezustand, belegte Station für die zweite Sitzung, UID-Vorschau, ausdrückliches Speichern und Readerabbruch. Alte Maschinenendpunkte antworten mit 404. Sechzehn neue synthetische Aufnahmen; Desktop- und Mobilübersicht visuell kontrolliert. Beschriftungen, Bildressourcen, Versionsanzeige und fehlender horizontaler Überlauf geprüft.

## Lokale Prüfung 0.6.3: wählbarer Betriebsmodus

F10 bietet Nur Anzeige, Nur Kartenaufnahme und Anzeige und Kartenaufnahme. Native Aufnahmen für alle drei Modi; deaktivierte Schlüsselfelder und gespeicherte Auswahl geprüft. Reine Aufnahme validiert nur den Aufnahmeschlüssel, ruft weder Display-Client noch Personenabfrage auf und bleibt auch nach Aufnahme beim Logo. Alte boolesche Einstellungen werden beim Laden übernommen. Zusätzliche Konfigurations-, GUI-, Thread- und Workerfälle sowie aktualisierte native Paketprüfungen in der Timeline dokumentiert.

## Lokale Prüfung 0.6.3: dauerhafte Erfassungsstation

Synthetische Prüfungen für Stationsauswahl, exklusive Reservierung, verschlüsselte Vorschau, ausdrückliches Speichern und Rückkehr zur Anzeige. Tests decken Rechteentzug, fremde Sitzung/Station, Kartenlimits, identische Wiederholung, konkurrierende Reservierung, Abbruch/Offline/Readerfehler sowie befüllte Migration ab. Qt-Einstellungen prüfen getrennte Schlüssel und sichere Ablage. Aktuelle Browser-/Paketnachweise und noch offene reale Abnahmen stehen in der Timeline.

Browserablauf mit `tools/preview_enrollment_stations.py` und `tools/capture-enrollment-stations.mjs` bei 1440/390 px erfolgreich: verfügbare, offline und belegte Station, Wartezustand, Vorschau, ausdrückliches Speichern sowie Readerabbruch. Zwölf neue Browseraufnahmen; Stationsauswahl und mobile Vorschau visuell geprüft. Beschriftungen, Bildressourcen, Versionsanzeige und fehlender horizontaler Überlauf automatisiert geprüft. Eine bei der ersten Aufnahme gefundene fehlerhafte Umlautkodierung korrigiert und Aufnahmen erneut erzeugt. [Bedienungsbilder](NFC-und-Anwesenheit.md#dauerhaft-registrierte-erfassungsstation-ab-063) stehen bei den zugehörigen Schritten. Native Qt-Einstellungen und Logo mit Aufnahmehinweis ebenfalls mit synthetischen Daten aufgenommen; keine echten Schlüssel, Reader oder Autostarteinträge verwendet.

## Lokale Qt-Prüfung 0.6.2: Einweisungen im Desktop-Terminal

Native Qt-Oberfläche mit synthetischer Person geprüft: links mittig Name, darunter aktuelle Ortszeit, rechts gültige Einweisungen mit grünen Haken und ausstehende mit roten Ausrufezeichen. [Aktuelle Personenansicht](screenshots/desktop-terminal-person.png) bei 1100 × 740 und längere Liste bei 900 × 600 visuell kontrolliert. Keine überlagerten Altzeilen beim Personenwechsel; Listen scrollen, Titel umbrechen. Automatisierte GUI-Fälle prüfen Minutenwechsel, Klartextdarstellung, Symbolstatus, leere Gruppen, fehlende Unterstützung im älteren Backend, Kartenwechsel und Löschen der Liste; Scrollposition bleibt bei reiner Uhraktualisierung erhalten. Kein echter Reader, keine echten Zugangsdaten und kein Anmelde-Autostart in dieser Aufnahme.

## Lokale Prüfung 0.5.19: individuelle Admin-Lesebestätigungen

Zehn neue Fälle in tests/test_admin_chat_reads.py: Admin und Super-Admin als Absender, A liest/B bleibt ungelesen inklusive Polling und Zähler; normale Teilnehmer, Hiwis und Mitarbeiter bleiben gemeinsam bestätigt. Modus bleibt nach Rollenwechsel bestehen. Fokus-/Kontoticket-Isolation, Rechteentzug und atomarer Audit-Rollback; konkurrierende Bestätigungen zweier Konten bzw. mehrerer Sitzungen desselben Kontos ergeben genau eine Quittung je Konto. Mailjob endet nur für den Leser, andere bleiben offen; erneuter eigener Hinweis nach späterer Nachricht. Löschung entfernt individuelle Quittungen, alte Tickets bleiben ungültig. Teamantworten gehen weiterhin an den persönlichen Empfänger. Befüllte Migration von 0016 auf 0017 erhält alle alten Spaltenwerte, übernimmt nur bekannten Leser und lässt unbekannte Leser unbestätigt; Fremdschlüssel und wiederholte Migration geprüft.

tools/preview_admin_chat_reads.py und tools/capture-admin-chat-reads.mjs mit drei Browserkontexten, zwei Teamlesern und einem Admin-Absender bei 1440/390 px: erste sichtbare Lesung, zweiter Leser ohne Bestätigung, unveränderte Zähler/Pollantwort, erste Lieferbestätigung beim Absender, danach echte fokussierte Ansicht des zweiten Lesers. Normale Teilnehmernachricht bleibt gemeinsam bestätigt. Englisch/Deutsch, Labels, Bilder und Seitenbreite geprüft. Acht Aufnahmen in [Chat und Nachrichten](Chat-und-Nachrichten.md), ungelesener zweiter Leser Desktop und erster Leser mobil visuell kontrolliert. Reales Update und Nutzerabnahme offen.

## Lokale Prüfung 0.5.18: Menügruppen und Kontexttrennung

Vollständige Pythonregression: 287 Prüfungen erfolgreich. Dokumentationsprüfung mit 98 Dokumenten und 723 lokalen Verweisen sowie git diff --check erfolgreich.

Sechs neue Fälle in tests/test_navigation_groups.py: Standardmenüs aller fünf Rollen, echte persönliche/Team-Ziele und jeweils eine aktive Markierung, delegierte und entzogene Rechte in bestehender Sitzung, eigene/Team-Zähler inklusive unveränderter Gesamtzahl und unabhängigen Leseschritten, persönlicher Chat-Rückweg, anonyme/wartende/Erstpasswort-Konten sowie deutsche/englische Beschriftung. Bestehende Modulverwaltungs- und Sprachprüfungen erfolgreich, erwartete Markierung für Module an den neuen Verwaltungseintrag angepasst.

tools/preview_navigation.py und tools/capture-navigation.mjs mit drei synthetischen Browsersitzungen bei 1440/1024/390 px: persönliche Zeile vor Verwaltung; bei 1440 px genau eine Buttonzeile je Gruppe, mobil gruppenweise Umbruch ohne horizontalen Seitenüberlauf. Admin mit sieben, Staff mit fünf Verwaltungseinträgen, Teilnehmende ohne Verwaltungsgruppe. Tastaturfolge von persönlicher zur Verwaltungszeile, Module in unterer Zeile aktiv, eigene/Teamfristen und -anwesenheit korrekt. Live-Lesen persönlicher Nachricht entfernt nur eigenen Zähler, anschließendes Team-Lesen nur Teamzähler; Wechsel- und Rückwege erhalten. Sprachen und denied Direktzugriff geprüft. Zehn Aufnahmen in [Konten und Anmeldung](Konten-und-Anmeldung.md), Admin Desktop und Mobil visuell kontrolliert. Reale Übernahme und Nutzerabnahme offen.

## Nutzerprüfung 0.5.17: Module auf- und zuklappen

Am 6. Dezember 2026 bestätigt der Nutzer, dass das Auf- und Zuklappen der Module funktioniert. Die Funktion ist damit im Nutzerbetrieb bestätigt. Standardzustände, Reihenfolge, Tastatur-/Mobilbedienung und Direktlinks bleiben durch die folgenden lokalen Prüfungen belegt; keine gesonderte Nutzerabnahme dieser Einzelpunkte oder genaue neue Betriebsrevision/Schemaausgabe übermittelt.

## Lokale Anzeigeprüfung 0.5.17: Reihenfolge und Klappbereiche

27 bestehende Prüfungen erfolgreich: vier Nachweis-, acht Archiv-, sechs Portal- und neun Sprachfälle. tools/preview_archive_notices.py mit tools/capture-training-sections.mjs bei 1440/390 px: vier Bereiche in gewünschter Reihenfolge, standardmäßig Nachweise/Module offen und Durchläufe/Archiv geschlossen. Unabhängige native Bedienung per Maus und Enter, alle manuell geschlossen, neue Seitenladung mit Standards, Direktlink auf Archivbereich, wiederholter Archivmarker nach manuellem Schließen, Link zur aktuellen Modulzeile und frischer Aufruf mit Archivfragment. Ohne JavaScript weiter per Überschrift bedienbar. Leeres Archiv mit Hinweis, keine defekten Bilder, fehlenden Formularlabels oder horizontaler Seitenüberlauf. Vier neue Aufnahmen in [Einweisungen](Einweisungen.md), Standard Desktop und geschlossene Mobilansicht visuell kontrolliert. Version/Schema unverändert; reale Übernahme und Nutzerabnahme offen.

## Nutzerbestätigung und lokale Korrektur 0.5.17: Modulgrund und kürzere Meldungen

Vollständige Pythonregression: 281 Prüfungen erfolgreich. Dokumentationsprüfung mit 98 Dokumenten und 696 lokalen Verweisen sowie git diff --check erfolgreich.

Nutzer bestätigt Modulfilter, Tabelle und Menümarkierung. Archivhinweis kürzen, fehlendes Grundfeld bei Modul archivieren ergänzen. Keine genaue Betriebsrevision oder Schemaausgabe genannt. Vier neue Fälle in tests/test_module_archive_reason.py prüfen Pflicht-/Längen-/Steuerzeichenvalidierung, offenen Fehlerabschnitt, Zuordnung der Editorfassung, CSRF, richtige Formularziele, Idempotenz, Modulgrund vor Versionsgrund, erhaltene Nachweise, Rechte und atomaren Rollback. Befülltes Upgrade von 0015 auf 0016 erhält Versionsgründe und legt leeren Modulgrund an; wiederholte Migration und Fremdschlüssel geprüft.

tools/capture-archive-notices.mjs mit tools/preview_archive_notices.py bei 1440/390 px erweitert: gekürzter Versionshinweis, weiterhin richtige Altbestands-/Ersatzfälle, sichtbares Modulpflichtfeld, gespeicherter Modulgrund schreibgeschützt und bei betroffenen Nutzern. Modulhinweise bestehen aus höchstens drei Absätzen, ohne unzulässigen Ersatzlink nach ganzer Modularchivierung. Zwölf aktuelle Bilder in [Einweisungen](Einweisungen.md); Modulgrund Desktop und kompakter Nutzerhinweis mobil visuell geprüft. Übernahme und Nutzerabnahme der Korrektur offen.

## Frühere lokale Prüfung 0.5.17: Archivierungsgrund und persönliche Hinweise

Vollständige Pythonregression: 277 Prüfungen erfolgreich. Dokumentationsprüfung mit 98 Dokumenten und 688 lokalen Verweisen sowie git diff --check erfolgreich.

Acht neue Fälle in tests/test_archive_notices.py: Pflicht-/Längen-/Steuerzeichenvalidierung, offener Fehlerabschnitt, CSRF, alte Revision, Idempotenz und Rechte. Grund nach neuer App/Sitzung erhalten und escaped, aktuelle Fassung verlinkt, alte Nachweise unverändert. Offene archivierte Teilnahme ohne Start/Fortsetzung, pausierter Zugang ohne Ersatzaktion, aktueller gültiger Nachweis ohne erneute Aufforderung. Ganze Modularchivierung, persönliche Isolation, zugewiesene frühere Veröffentlichung, Nachweis ohne Durchlauf und private nie veröffentlichte Entwürfe. Atomarer Rollback von Grund/Status/Revision bei Auditfehler; befülltes Upgrade von 0014 auf 0015 mit Erhalt aller bisherigen Tabellenwerte und leerem Altgrund, zweiter Migrationslauf und Fremdschlüsselprüfung.

tools/preview_archive_notices.py und tools/capture-archive-notices.mjs bei 1440/390 px mit drei synthetischen Konten, ohne Mailversand: Pflichtfeld und mehrzeiliger Grund, Speicherung/schreibgeschützte Anzeige, abgeschlossene/offene Historie, markierte Durchläufe/Nachweise, unverändertes gültiges OK, Übersichtshinweis, Archiv ohne Grund/Ersatz, alter Start mit 409 und neuer Ersatzdurchlauf ohne übernommenen Lesefortschritt. Deutsch/Englisch, Grund bleibt Originaltext. Acht Bilder in [Einweisungen](Einweisungen.md), persönliche Desktopansicht und Mobilansicht ohne Ersatz visuell kontrolliert. Labels/Bilder und Seitenbreite geprüft. Reales Schema-Update und Nutzerabnahme offen.

## Lokale Prüfung 0.5.16: Modulfilter und Suche

Vollständige Pythonregression: 269 Prüfungen erfolgreich. Dokumentationsprüfung mit 96 Dokumenten und 672 lokalen Verweisen sowie git diff --check erfolgreich.

Fünf neue Fälle in tests/test_module_filters.py: Sprache/Version/effektiver Status und Suchtext auf derselben Zeile, Code ODER Titel, Unicode/casefold einschließlich zerlegtem Umlaut, Prozent/Unterstrich wörtlich und HTML-Escaping. Numerische Versionssortierung 1/2/10, beide Richtungen, unbekannte Änderungsdaten zuletzt, stabile Gleichstände und alle Sortierspalten. Optionen und ausgewählte Werte bei null Treffern, Reset/Gesamtmenge sowie unbekannte gültige Sprach-/Versionswerte. Ungültige Parameter 400, GETs verändern weder Versionen noch Audits, deutsche Beschriftung und Teilnehmerzugriff 403. Bestehende Modulverwaltungs- und neun Sprachprüfungen erfolgreich.

tools/preview_module_administration.py --filters und tools/capture-module-filters.mjs: 1440/390 px mit fünf synthetischen Fassungen, ohne Mailversand. Kombination von englischer veröffentlichter Version 10 und Teiltextsuche, URL/Neuladen, Leermenge, unveränderte Optionen, Zurücksetzen, Code-/Titelteiltext, auf-/absteigende Zahlenfolge, effektiver Archivstatus und Englisch/Deutsch. Aktive Menümarkierung, Labels und Bilder korrekt, kein horizontaler Seitenüberlauf; bestehende Tabelle mobil seitlich verschiebbar. Sechs aktuelle Bilder in [Einweisungen](Einweisungen.md), Übersicht Desktop und gefilterte Mobilansicht visuell kontrolliert. Reale Übernahme und Nutzerabnahme offen.

## Lokale Prüfung 0.5.15: Modulverwaltung

Vollständige Pythonregression: 264 Prüfungen erfolgreich. Dokumentationsprüfung mit 96 Dokumenten und 658 lokalen Verweisen sowie git diff --check erfolgreich.

Vier neue Fachprüfungen in tests/test_module_administration.py: korrekte Menümarkierung bei Tabelle/Erstellung/Editor, unveränderte Markierung bei Konten/Einstellungen, leere Liste ohne Erstellformular, alle Sprach-/Versionszeilen, HTML-Escaping, richtige Editorziele und archivierter Modulstatus. Änderungsdatum berücksichtigt erfolgreiche Authoring-Audits, Veröffentlichungszeit und Modularchivierung, aber weder Teilnehmerstarts noch fehlgeschlagene Änderungen. Neues Formular ohne GET-Mutation, erfolgreicher Entwurf, erhaltene Fehlereingaben, doppelter Code auf Deutsch, Rechte/CSRF, Audit-Rollback und per Matrix berechtigter Staff geprüft.

tools/preview_module_administration.py und tools/capture-module-administration.mjs mit synthetischen Konten, ohne Mailversand, bei 1440/390 px: Zugang aus Meine Einweisungen, sieben Spalten und aktive Navigation; eigene Formularseite, neuer Entwurf/Editor, doppelter Code, Sprachfassung kopieren und englische Tabellenbeschriftung. Teilnehmer ohne Verwaltungslink und mit 403 bei direktem Zugriff. Mobile Tabelle innerhalb ihres Rahmens seitlich verschiebbar; kein Seitenüberlauf, fehlende Labels oder defekte Bilder. Acht Aufnahmen in [Einweisungen](Einweisungen.md), Tabelle Desktop und Erstellformular mobil visuell kontrolliert. Reale Übernahme und Nutzerabnahme offen.

## Lokale Prüfung 0.5.14: Footer-Linkblöcke

Nach der Nutzerkorrektur kompakte Zeilen mit 26 statt 44 px Mindesthöhe, Abstand zwischen den Blöcken unverändert. Browserprüfung bei 1440/1024/768/390/320 px erneut erfolgreich; Desktop-/Mobilbilder aktualisiert und visuell geprüft. Nutzerabnahme der engeren Zeilen offen.

Zwölf bestehende Webpage- und neun Hilfeprüfungen erfolgreich. Lokaler Chrome mit synthetischen Konten über tools/preview_webpage_content.py: öffentliche Homepage und angemeldetes Portal bei 1440/1024/768/390/320 px. Fünf eigene Links im ersten Block und Impressum/Datenschutz/Hilfe im rechten Block; mobil darunter. Kein horizontaler Überlauf, keine Unterstreichung, Öffnungsattribute erhalten. Vorhandene externe Rechtstext-URLs und leere Konfiguration geprüft; ohne eigene Links/Rechtstexte bleibt nur Hilfe. Tastaturwechsel vom letzten eigenen Link zum Impressum mit sichtbarem Fokus erfolgreich. [Desktop- und Mobilaufnahmen](Webpage-und-Rechtstexte.md#footer-in-zwei-blöcken-ab-0514) visuell kontrolliert. Reale Übernahme und Nutzerabnahme offen.

## Lokale Prüfung 0.5.13: Hilfe und erste Schritte

260 Pythonprüfungen erfolgreich, darunter neun neue Fälle in tests/test_help.py. Einstieg auf erster Übersicht bis zur ausdrücklichen Ausblendung, keine GET-Präferenz, Persistenz über neue App/Neuanmeldung und andere Sitzungen. Fremde Schreibziele wirkungslos, CSRF/Anmeldung prüfen, doppeltes Ausblenden unschädlich und Auditfehler atomar zurückrollen. Sprachwahl kontoabhängig persistent, öffentliche Hilfe englisch, unbekannte Themen 404. Normale Anmelde-Weiterleitungen und Kontozustand erhalten, wartende und Pflichtpasswort-Konten nicht an ihren Einrichtungsschritten vorbeiführen. Hilfe im Footer unabhängig von eigener Linkkonfiguration, keine Hilferouten im Terminal. Kaskadenlöschung und Upgrade 0013 → 0014 mit unveränderten bisherigen Tabelleninhalten geprüft.

tools/preview_help.py und tools/capture-help.mjs bei 1440/390 px mit synthetischen Konten und deaktiviertem Versand. Kurzer englischer Einstieg, alle drei Ablaufhilfen, Deutsch über Profil und Footer-Zugang. Karte ausblenden, ab-/anmelden und zweiter authentifizierter Browserkontext: Präferenz und Sprache erhalten, öffentliche Hilfe weiter englisch. Wartendes Konto mit Hinweis ohne private Aktionslinks; Hilfe bei Pflichtpasswortwechsel erreichbar und Einstieg nach persönlichem Passwortwechsel/Neuanmeldung sichtbar. Keine fehlenden Formularlabels, defekten Bilder oder horizontaler Überlauf. Englische Startkarte Desktop und deutsche Haupthilfe mobil visuell kontrolliert. Zwölf neue Bilder in [Hilfe und erste Schritte](Hilfe-und-Erste-Schritte.md).

Schema jetzt 0014, keine neue Abhängigkeit. Keine reale Installation oder echten Konten verändert. Reales Update und Benutzerabnahme von 0.5.13 offen.

## Nutzerprüfung 0.5.12: Galerie, Wiederaufnahme und Namensprüfung

Am 5. Dezember 2026 bestätigt der Nutzer: Galerieansicht funktioniert; Lesen unterbrechen, Galerie verlassen und erneut öffnen funktioniert ebenfalls. Nach einer Leseunterbrechung ist die Lesebestätigung mit dem Benutzernamen möglich. Ein falscher Name verhindert die Bestätigung. Diese vier Abläufe als im Nutzerbetrieb bestätigt führen; keine neue genaue Betriebsrevision oder Schemaausgabe übermittelt. Andere lokale Schutz-/Browserprüfungen dadurch nicht pauschal als Nutzerabnahme markieren. Keine Code- oder Versionsänderung aus dieser Rückmeldung erforderlich.

## Lokale Prüfung 0.5.12: Galerie-Dialog

251 Pythonprüfungen erfolgreich, darunter acht neue Fälle in tests/test_instruction_gallery.py. Private Fragmentantwort ohne Website-Kopf/Menü/Footer, Vary/no-store, GET ohne Leseänderung, geordnete und idempotente POSTs mit weiterhin ausdrücklicher Gesamtbestätigung. CSRF, eigene Teilnahme, fremde Seite/Fassung, Sitzungsablauf, Audit-Rollback, unveränderter abgeschlossener Rückblick, ältere Textseiten und lokalisierte Beschriftungen geprüft. Normale HTML-Seiten bleiben als Rückfall nutzbar. Nach ergänzter Offline-Meldung neun Sprachprüfungen erneut erfolgreich.

tools/preview_instruction_navigation.py und tools/capture-instruction-gallery.mjs mit zwei synthetischen Konten bei 1440/390 px und deaktiviertem Versand. Dialog innerhalb des Viewports, eingepasste Seite, feste Bedienelemente, Tab-/Umschalt-Tab-Fokus, Pfeiltasten, Zoom/Fit, Esc/× und Fokus-Rückgabe geprüft. Langsame Ladeanfrage schließen, verspätete Antwort darf Galerie nicht wieder öffnen. Offline-Seitenabruf und Offline-Leseschritt mit Wiederholung/Schließen, Übersicht mit Hinweis bei fehlgeschlagener Aktualisierung. Danach Fortschritt weiterführen, erste Namens-/Hakenbestätigung bleibt leer, eigene Eingaben beim erneuten Ansehen erhalten. Abgeschlossenen Versuch ohne Fortschrittsformulare ansehen, Galerie aus gespeicherter Seitenadresse öffnen und auf Kontosperre mit Anmeldung reagieren.

Keine fehlenden Formularlabels, defekten sichtbaren Bilder oder horizontaler Überlauf. Galerie liegt bei Desktop und Mobilgeräten vollständig im Viewport. Zwölf aktuelle Bilder in [Einweisungen](Einweisungen.md), offene Galerie Desktop/mobil visuell kontrolliert. Schema weiterhin 0013, keine neue Migration/Abhängigkeit oder CSP-Ausnahme. Keine echte Installation oder echten Nachweise geändert; reale Übernahme und Benutzerabnahme offen.

## Lokale Prüfung 0.5.11: Einweisungen vor- und zurückblättern

243 Pythonprüfungen erfolgreich, darunter 18 Einweisungsprüfungen mit fünf neuen Fällen in tests/test_training_pdf.py. Navigation oben/unten, Zurück-/Vorwärtslinks ohne neue Fortschritte oder zusätzliche Audits, kein Freigeben ungelesener Folgeseiten, abgeschlossene Nachweise/Zeiten unverändert, fremde Versuche abweisen und archivierte Fassungen nicht fortschreiben. Ältere Textseiten behalten ihre ausdrückliche Lesebestätigung. Deutsche Aktions-/Seitenbeschriftungen und Alternativtexte geprüft, bestehende Namens-/Haken-, Quiz-/Praxisbedingungen erhalten. Nach zusätzlicher deutscher Schutzmeldung für gesperrte Folgeseiten die 18 Einweisungsprüfungen erneut erfolgreich.

tools/preview_instruction_navigation.py und tools/capture-instruction-navigation.mjs mit zwei synthetischen Konten und deaktiviertem Versand bei 1440/390 px. Von Fortschritt zu Seite 1, per Leseschritt zu Seite 2, unterhalb der Seite zurück und per freigeschaltetem Link wieder vorwärts. Lesebestätigung weiterhin ausdrücklich; anschließender Rückblick auf abgeschlossenen Versuch ohne Fortschrittsformulare. Editor als Einweisungsunterlage und Download als Einweisung beschriftet. Keine fehlenden Formularlabels, defekten Bilder oder horizontaler Überlauf. Zwölf aktuelle Bilder in [Einweisungen](Einweisungen.md), Seite 2 mobil und zurückgeblätterte Seite Desktop visuell kontrolliert. Der Text innerhalb der synthetischen PDF bleibt unverändert.

Nutzer bestätigt Profillink und Avatar-Anzeige in Chat/Profil, ohne neue genaue Betriebsrevision oder Schemaausgabe. Diese Teilabnahme dokumentiert; die neue Navigation ist dadurch noch nicht real abgenommen. Schema bleibt 0013, keine echte Installation oder echten Nachweise geändert. Übernahme und Benutzerabnahme von 0.5.11 offen.

## Lokale Prüfung 0.5.10: Markdown, Footer und Öffnungsarten

238 Pythonprüfungen erfolgreich, darunter zwölf Webpage-Prüfungen mit acht neuen Fällen. Alte URLs ohne GET-Mutation lesen, fünf Links und Titel/Öffnungsarten persistent speichern, eigene Titel nicht übersetzen, öffentliche Markdown-Seiten sowie Zugang trotz Pflichtpasswortwechsel prüfen. Rechte-/CSRF-Grenzen, fehlende/alte Revision, Audit-Rollback, vollständige Linkpaare, ungültige Modi/URLs, Zeichen-/Transportlimits einschließlich großer Unicode-Texte und getrenntes Entfernen von Rechtstextseiten geprüft.

Markdown mit Überschriften, Betonungen, Listen, Tabellen, Code und sicheren Textlinks rendern. Script-/HTML-/Bildausführung, gefährliche Linkprotokolle, HTML-Entity-Verschleierung und eingebettete Template-Ausdrücke geprüft. Nicht gespeicherte Vorschau bleibt privat und erzeugt keine Einstellung oder Veröffentlichung. Audit enthält keine Markdown-Volltexte. Schema bleibt 0013. Nach präzisierter Größenfehlermeldung die zwölf Webpage-Prüfungen erneut erfolgreich.

tools/preview_webpage_content.py und tools/capture-webpage-content.mjs bei 1440/390 px mit synthetischen Konten, deaktiviertem Versand und lokalen Testzielen. Altwerte übernehmen, Vorschau in separater Ansicht ohne Veröffentlichung, beide Markdown-Seiten öffentlich, fünf eigene Links plus Impressum/Datenschutz, Darstellung vor/nach Anmeldung, Revisionskonflikt mit aktuellem Formular. Echte Browsernavigation für gleiches Fenster, neuen Tab und neues Fenster; getrennte Chrome-Fenster-ID, fehlender opener/Referrer und Rückfall auf geschützte _blank-Navigation bei blockiertem Popup geprüft. Keine fehlenden Formularlabels, defekten Bilder oder horizontaler Überlauf. Einstellungen Desktop und Impressum mobil visuell kontrolliert. Zwölf neue Bilder in [Webpage und Rechtstexte](Webpage-und-Rechtstexte.md).

Abhängigkeiten um Hash-gesperrtes markdown-it-py/mdurl ergänzt; keine neue Migration oder echte Installation. Reale Übernahme einschließlich Abhängigkeiten, tatsächliche Inhalte/Linkziele und Benutzerabnahme offen.

## Lokale Prüfung 0.5.9: Avatar und Anschrift

230 Pythonprüfungen erfolgreich, darunter zwölf neue Prüfungen in tests/test_profile_media.py. PNG/JPEG/WebP, Neuformatierung ohne EXIF, Initialen einschließlich Unicode, neuer MakerLab-Standard ML, persistente Bilder/Anschriften über neue Appinstanz und isolierte Konten geprüft. Ungültige Inhalte, beschädigte Bilder, Animationen, Größen-/Pixelgrenzen, CSRF, Pflichtpasswortwechsel und ausstehende Konten abweisen. Fremde Schreibziele wirkungslos, private Bildabrufe nur mit eigenem, passendem Konto- oder tatsächlichem Chatverlaufszugriff. Rechteentzug und gelöschter Verlauf nehmen den Bildzugriff zurück; Bildabruf verlängert Sitzung nicht.

Adresse optional, führende Nullen erhalten, Steuerzeichen/Überlängen abweisen, Ausgabe escapen, unabhängig von anderen Profilformularen und aus dem Chat heraushalten. Vollständiges Leeren entfernt sie. Auditfehler bei Bildaustausch, Bildentfernung und Adressänderung rollen Daten vollständig zurück. Kontolöschung entfernt beide optionalen Datensätze. Upgrade 0012 → 0013 erhält alle vorhandenen Tabelleninhalte; erneute Migration unschädlich. Große temporäre Multipart-Eingabeströme im Test ausdrücklich geschlossen; alle zwölf Profilprüfungen danach nochmals ohne Ressourcenwarnungen erfolgreich.

tools/preview_avatar.py und tools/capture-avatar.mjs mit drei isolierten synthetischen Browserkonten, deaktiviertem Versand und 1440/390 px: Initialen, lokales Blob-Vorschaubild vor dem Speichern, Speichern, unerlaubter Bildabruf durch fremden Nutzer, Postanschrift, tatsächliche Autorenbilder in beiden Chatansichten, ML-Teamkennung, Fehler-Fallback, Bild-/Adressentfernung und berechtigte schreibgeschützte Teamansicht. Keine fehlenden Formularlabels, defekten sichtbaren Bilder oder horizontaler Überlauf. Bei der Sichtprüfung mobile Überdeckung von Bild und Nachbartext korrigiert; Browser prüft deren Abstände nun zusätzlich. Profil mobil und Nutzerchat Desktop visuell kontrolliert. Zwölf neue Bilder in [Konten und Anmeldung](Konten-und-Anmeldung.md).

Schema jetzt 0013, Projektversion gemäß ausdrücklicher Nutzervorgabe 0.5.9. Keine echte Installation oder Nutzerdaten geändert. Reale Übernahme und Benutzerabnahme offen.

## Lokale Prüfung 0.5.8: Navigation und Footer

218 Pythonprüfungen erfolgreich, darunter vier neue Prüfungen in tests/test_webpage.py: persistente öffentliche Links über neue Appinstanz, deutsch/englische Beschriftungen, Entfernen leerer Links, keine Kontodaten im öffentlichen Footer, feste System-Admin-Grenzen, CSRF, ungültige Schemes/Adressen/Zugangsdaten, keine Teiländerung bei ungültigem Feld und kompletter Rollback bei Auditfehler. Eigener Profillink auch während fremder Kontoverwaltung und korrekte aktive Menübereiche geprüft. Sprachprüfung an die entfernte Beschriftung angepasst.

tools/preview_password_reset.py als vorhandene synthetische Kontovorschau und tools/capture-webpage.mjs: drei isolierte Browsersitzungen, deaktivierter Mailversand, 1440/390 px. Webpage speichern, öffentliche Links in anderem Browserkontext, eigener Name statt verwaltetem Ziel, Klick zum eigenen Profil, aktiver Menübereich und mobile Umbrüche. Neuer Nutzereingang erzeugt im Adminmenü weiterhin zusätzliches Nachrichtensymbol und Zähler. Keine fehlenden Formularlabels, defekten Bilder oder horizontaler Überlauf. Zehn aktuelle Bilder in [Konten und Anmeldung](Konten-und-Anmeldung.md); Webpage Desktop, Portal mobil und Nachrichtenhinweis visuell kontrolliert.

Schema bleibt 0012. Echte Betriebslinks und Rechtstexte sind nicht vorgegeben; Beispieladressen existieren ausschließlich in der temporären Vorschau. Keine echte Installation oder Mailkonfiguration verändert. Reale Übernahme, Linkziele und Benutzerabnahme von 0.5.8 offen.

## Lokale Prüfung 0.5.7: Admin-Passwortreset ohne Mail

214 Pythonprüfungen erfolgreich, darunter neun neue Prüfungen in `tests/test_admin_password_reset.py`. Aktives manuelles Konto ohne Mailbestätigung bei deaktiviertem Versand zurücksetzen; Portal-/Terminalsitzungen und ungenutzte Verify-/Reset-/E-Mail-Wechsellinks widerrufen. Altes Passwort ungültig, neues Startpasswort erlaubt ausschließlich den Pflichtwechsel und ist danach ebenfalls ungültig. Selbst gewähltes Passwort eröffnet das Portal wieder. Status, Rolle, Mailbestätigung, Einrichtung und Sprache bleiben erhalten; ausstehende/gesperrte Konten nicht aktiviert. CSRF, Staff-/Hiwi-/Nutzergrenzen, Selbstreset, geschützte System-Admin-Konten, fehlendes gespeichertes Recht und aktueller Rechteentzug geprüft.

Falsches Adminpasswort, Länge, Wiederholung, alte/eigene Passwörter sowie sitzungs-/ziel-/hashfremde Formularbindung abgewiesen. Keine Passwörter/Hashes in Antworten, wiederbefüllten Feldern oder Audit. Simulierter Auditfehler stellt Passwort, Wechselpflicht, Sitzungen und Tokens vollständig wieder her. HMAC-Ticket gibt den Zielhash nicht aus. Lokaler TLS-Test präzisiert: Beim erwarteten Handshake-Abbruch ohne Client-Zertifikat kann Windows ConnectionResetError statt SSLError melden; positiver Zugriff mit Zertifikat muss weiter 200 und gesperrtes Zertifikat 403 liefern.

`tools/preview_password_reset.py` und `tools/capture-password-reset.mjs` mit drei isolierten synthetischen Konten, deaktiviertem Mailversand und 1440/390 px: fehlende Staff-/Selbstresetformulare, deutscher Fehler bei falschem Adminpasswort mit geleerten Feldern, Erfolg, alte Browsersitzung beendet, altes Passwort abgewiesen, erzwungener Folgewechsel, temporäres Passwort danach abgewiesen, eigenes Passwort und direkter Chatzugang wieder nutzbar. Keine fehlenden Formularlabels, defekten Bilder oder horizontaler Überlauf. Zehn aktuelle Bilder in [Konten und Anmeldung](Konten-und-Anmeldung.md), Resetformular Desktop und Pflichtwechsel mobil visuell kontrolliert.

Schema bleibt 0012. Keine produktiven Konten/Passwörter oder Installation verändert. Reale Übernahme und Abnahme von 0.5.7 offen; kein echter Mailtest erforderlich.

## Lokale Prüfung 0.5.6: fehlende Chataktionen erklären

Elf Chatverwaltungs- und neun Sprachprüfungen erfolgreich. Neuer Fall: manuell angelegtes aktives Konto, E-Mail unbestätigt, Startpasswortwechsel offen. Grund und fehlender Chat-Button auf Englisch/Deutsch geprüft; direkter Serverzugang bereitet keinen Chat für das unbereite Konto vor. Tatsächlicher Erstpasswortwechsel entfernt die Pflicht, E-Mail bleibt unbestätigt und der Admin kann anschließend einen Chat beginnen. Bestehende Kontolesescope-, Rollen- und Löschprüfungen bleiben erfolgreich.

`tools/preview_chat_eligibility.py` und `tools/capture-chat-eligibility.mjs`: synthetische eigene, bereite manuelle, startpasswortpflichtige, ausstehende, gesperrte und nicht bestätigte Konten; Chrome bei 1440/390 px. Hinweise und Verfügbarkeit, deutscher Sprachwechsel, echter Erstpasswortwechsel und anschließender Direktchat erfolgreich. Aktionsspalte für die Aufnahme seitlich gescrollt, vier Bilder in [Chat und Nachrichten](Chat-und-Nachrichten.md). Version 0.5.6 im Seitentitel, keine defekten Bilder, fehlenden Formularlabels oder horizontaler Seitenüberlauf. Desktop-Hinweise visuell kontrolliert.

Schema bleibt 0012. Keine echten Kontoflags oder Installation verändert. Aus der Nutzeraufnahme keine bestätigte Zuordnung des verborgenen Passwortflags zu einzelnen Personen ableiten. Reale Abnahme der Hinweise offen.

## Lokale Erweiterung 0.5.5: Kontoaktion und Chatlöschung

204 Pythonprüfungen erfolgreich, darunter zehn neue Prüfungen für Kontoaktionen, Rechte und Löschabläufe. Geprüft: vorhandenen Verlauf öffnen oder neuen vorbereiten ohne GET-Schreibzugriff; Kontolesescope, bereite Konten und Initiierungsrecht; Nutzer-/Teamlöschung, fehlendes/entzogenes Teamrecht, CSRF und Bestätigung; konkurrierende Nachricht, alte Formulare/URLs/Quittungen, zusammengeführte Historien, Mailjobs/verschlüsselte Outbox, Fremdnutzerisolation und vollständiger Audit-Rollback. Historische Migrationstests auf Schema 0012 erweitert, befüllte Altdaten erhalten.

Chrome mit drei isolierten synthetischen Konten bei 1440/390 px: deutscher Chat-Button unter Kontoaktionen, richtiger ausgewählter Nutzer, Nutzerbestätigung, fehlendes Löschrecht beim Mitarbeiter, leere andere Teamansicht nach Löschung, zunächst offline gehaltene Mitarbeiteransicht nach Wiederverbindung bereinigt, neuer Verlauf mit neuer ID und Teambestätigung. Nachricht während Bestätigung führt zum Konflikthinweis; nach erneuter Prüfung lässt sich der Verlauf löschen. Kein Seitenüberlauf, fehlendes Formularlabel oder defektes Bild. Zehn Bedienungsbilder in [Chat und Nachrichten](Chat-und-Nachrichten.md); Desktop-Konten sowie Nutzerbestätigung und neuer Chat mobil visuell kontrolliert.

Nur temporäre Datenbank und synthetische Konten mit `tools/preview_chat.py` und `tools/capture-chat-management.mjs`. Keine echte Installation oder produktive Chats gelöscht. Schema 0012, reale Übernahme und Abnahme offen. Backups, bereits abgegebene Mails und Offlinekopien werden nicht aus der Ferne entfernt.

## Lokale Korrektur 0.5.5: Prüfstatus im Zertifikatsfilter

Nach gemeldeter Nutzerbestätigung des Sprachwechsels: Fehlender Übersetzungsaufruf beim Prüfstatus-Auswahlfeld unter Zertifikate prüfen ergänzt. Alle fünf Filter (`pending`, `accepted`, `rejected`, `deleted`, `all`) jeweils auf Englisch und Deutsch per gerenderter Antwort kontrolliert. Optionswerte und Auswahl bleiben technisch unverändert; die deutschen Beschriftungen lauten Ausstehend, Anerkannt, Abgelehnt, Gelöscht und Alle. Neue lokale Korrektur noch nicht im Nutzerbetrieb abgenommen.

Versionszuordnung auf ausdrückliche Nutzerangabe 0.5.5 geändert. Schema bleibt 0011. Zentrale Version wird weiterhin über die gemeinsamen Templates angezeigt; keine eigene Versionskonstante in der Oberfläche.

## Lokale Prüfung 0.5.4: Deutsch und persistente Sprachwahl

194 Pythonprüfungen erfolgreich, darunter neun neue Sprachprüfungen für Persistenz über Anmeldung/neue Appinstanz, zweite Sitzung, Kontotrennung, Standard Englisch, CSRF, ungültige Sprachen, Audit-Rollback, befüllte Migration 0010 → 0011 und Übersetzungskatalog. Ältere Migrationstests verwenden nun ihre tatsächlichen historischen Kontospalten statt des erweiterten aktuellen ORM-Modells; befüllte Referenzen und Passwort-Hashes werden weiterhin verglichen.

`tools/preview_i18n.py` und `tools/capture-i18n.mjs` verwenden zwei synthetische Konten und eine zweite Nutzersitzung bei 1440/390 px. Deutsch speichern, deutsche Profileinstellungen und Startseite, englische PDF mit deutscher Bedienung, deutscher Chat sowie Berechtigungsmatrix und Rückwechsel zu Englisch erfolgreich. Abmelden/Anmelden erhält die Auswahl; andere Konten sind unabhängig. Deutsche dynamische Lesebestätigung, ungelesener Hinweis nach Portal-Polling und Offlinefehler mit unverändertem Entwurf geprüft. In der Matrix behalten Checkbox-Texte nach Änderung die gewählte Sprache.

Zwölf aktuelle Bilder stehen in [Sprachen](Sprachen.md). Deutsche Mobilansicht von Profil und PDF sowie Desktop-Startseite visuell kontrolliert. Keine fehlenden Labels, defekten Bilder oder horizontaler Überlauf. Keine echten Konten, E-Mails oder LXC-Änderungen. Reales Update auf 0.5.4 mit Schema 0011, Persistenz über echten Dienstneustart und Bedienungsabnahme offen. Terminal, ausgehende E-Mails und technische Betriebsausgaben bleiben von dieser UI-Sprachwahl getrennt.

## Lokale Prüfung 0.5.3: Titelzeile und Nachrichtenhinweis

`tools/preview_chat.py` stellt temporäre synthetische Konten ohne SMTP bereit. `node tools/capture-header.mjs` prüft in zwei isolierten Chrome-Sitzungen: Homepage-Login rechts, Slogan unter der Wortmarke, Anmeldung über diesen Button, eigene Identität samt E-Mail/Abmelden in der Titelzeile und keine Kontodaten mehr im Hauptmenü. Aufnahmen bei 1440/390 px, zusätzlicher Überlaufcheck bei 320 px. Keine defekten Bilder, fehlenden Formularlabels oder horizontaler Überlauf. Homepage am Desktop sowie angemeldete Desktop-/Mobilansicht visuell kontrolliert.

Die Startansicht zeigt zwei ungelesene Nachrichten samt Symbol. Öffnen und sichtbare Vordergrundlektüre quittieren sie und blenden das Symbol aus. Danach neue Teamnachricht senden, während der Nutzer auf der Portalseite bleibt: Das vorhandene 15-Sekunden-Polling setzt Symbol und Zähler auf eins, ohne gelesen zu markieren. Nach Öffnen und Lesen verschwindet das Symbol erneut. Abmelden über die Titelzeile entfernt Identität und privaten Menüpunkt; Log in erscheint wieder. Alle Schritte erfolgreich.

| Zustand | Desktop | Mobil |
|---|---|---|
| Öffentliche Homepage | [Aufnahme](screenshots/header-homepage-desktop.png) | [Aufnahme](screenshots/header-homepage-mobil.png) |
| Angemeldet, neue Nachrichten | [Aufnahme](screenshots/header-account-unread-desktop.png) | [Aufnahme](screenshots/header-account-unread-mobil.png) |
| Alle Nachrichten gelesen | [Aufnahme](screenshots/header-account-read-desktop.png) | [Aufnahme](screenshots/header-account-read-mobil.png) |

Backendregression: 184 von 185 Prüfungen im vollständigen Lauf erfolgreich. Der lokale TLS-Test scheiterte zunächst an einem Verbindungsreset; isoliert außerhalb der eingeschränkten Ausführungsumgebung bestand er. JavaScript-Syntax und Dokumentations-/diff-Prüfung erfolgreich. Keine echte Installation geändert. Reale Abnahme von Titelzeile und Nachrichtenhinweis offen; Schema unverändert 0010.

## Lokale Prüfung 0.5.2: gemeinsames Team-Postfach

Chrome mit drei isolierten Sitzungen für Nutzer, Admin und Mitarbeiter bei 1440/390 px. Postfach/Nutzersuche, Nutzerauswahl, permanenter Verlauf mit zwei tatsächlichen Teamautoren und Antwortformular. Team links/blau, Nutzer rechts/grün in beiden Ansichten durch Geometrie und berechnete Textfarbe geprüft. Kopfzeile nach visueller Kontrolle mit expliziter dunkler Schrift korrigiert. Zehn synthetische Aufnahmen stehen in der [Chatanleitung](Chat-und-Nachrichten.md); Teamdesktop und Nutzermobil visuell geprüft. Keine fehlenden Labels, defekten Bilder oder horizontaler Überlauf.

Zusätzlicher leerer Tab nimmt dem Nutzerchat tatsächlich den Fokus; neue Systemnachricht bleibt trotz Polling ungelesen und wird erst bei Vordergrund/Sichtbarkeit quittiert. Die Systemseite erhält denselben Status. Offlineantwort behält Text/Client-Kennung, erneuter Versand nach Verbindung funktioniert. Sichtbarkeit ist an den scrollbaren Chatbereich gebunden. Backend prüft Teamrollen/Hiwis, Nutzerisolation, Persistenz, gemeinsam erste lesende Person, Mailunterdrückung sowie befüllte Altgesprächsmigration separat.

`tools/preview_chat.py` nutzt nur temporäre Testdaten. Kein echter Mailversand, keine produktiven Konten und keine LXC-Änderung. Bestätigter Nutzerstand 0.5.0; reale Abnahme von 0.5.2 offen. Die folgenden 0.5.1-Aufnahmen beschreiben das inzwischen ersetzte erste Chatmodell.

## Lokale Prüfung 0.5.1: Chat mit getrennten Konten

Chrome bei 1440/390 px mit temporärer SQLite-Datenbank und zwei isolierten Browserkontexten: System-Admin-Kontaktauswahl mit 60 Minuten und Mail aus, Postfach, Empfängerauswahl, Textformular, Gespräch und Antwort. Keine fehlenden Labels, defekten Bilder oder horizontaler Überlauf. Acht synthetische Bilder stehen bei der [Bedienung](Chat-und-Nachrichten.md); Gespräch mobil und Einstellungen am Desktop visuell kontrolliert.

Ein zusätzlicher leerer Tab im Teilnehmerkontext nimmt dem geöffneten Gespräch tatsächlich den Fokus. Eine in diesem Zustand eingehende Nachricht wird durch Polling angezeigt, bleibt aber ungelesen. Nach Fokus auf das Gespräch folgt die explizite Bestätigung; die separate Absendersitzung erhält Read. Offlineversand lässt Text und Wiederholungskennung erhalten; erneutes Senden nach Verbindung speichert genau die Nachricht. Die Browserprüfung ergänzt die serverseitigen CSRF-/Ticket-/Rechteprüfungen, beweist keine menschliche Wahrnehmung.

`tools/preview_chat.py` erzeugt nur temporäre Testdaten, `tools/capture-chat.mjs` steuert isolierte Chrome-Sitzungen. Keine echte SMTP-Verbindung, keine Produktivkonten und keine LXC-Änderung. Das Update auf 0.5.0 ist vom Nutzer bestätigt; 0.5.1 muss nach Veröffentlichung noch im LXC geprüft werden.

## Lokale Prüfung 0.5.0: Terminal, Karten und Besuche

Chrome bei 1440/390 px mit isolierter SQLite-Datenbank und synthetischer Gatewayidentität: Stations-/Kartenverwaltung, Anwesenheit, reine Logoanzeige, Scan, tatsächliche Kommen-/Gehen-Formularbuchung, Mitarbeiterpasswort, Suche, geschützte seitenweise PDF-Bilder, Praxis-/PDF-Anerkennung sowie separate Zertifikatspraxis. Offlinezustand entfernt sichtbare Personendaten, Wiederverbindung stellt den erlaubten Inhalt wieder her; nach echtem 30-Sekunden-Testlimit kehrt die Mitarbeitersitzung zum Logo zurück. Polling hält die Sitzung nicht aktiv.

Beim echten Browserformular fiel auf, dass `no-referrer` in Chrome Origin:null erzeugt. Die Terminalantwort verwendet daher `strict-origin`; die strenge Origin- und CSRF-Prüfung bleibt bestehen, Pfade werden nicht als Referrer übertragen. Die Portalantwort bleibt bei no-referrer. Alle 20 Bilder `nfc-…-desktop.png` / `-mobil.png` sind ohne horizontalen Seitenüberlauf, ohne fehlende Labels oder defekte Bilder geprüft; Desktop-Scan und mobile Nachweisansicht visuell kontrolliert. Bilder bei den [Bedienungsschritten](NFC-und-Anwesenheit.md), keine neuen Designvorlagen.

`tools/preview_stations.py` ist ausdrücklich nur ein synthetischer TLS-Gateway für die Browserprüfung. Der separate Test `tests/test_terminal_tls.py` prüft echte TLS-Client-Zertifikate mit Test-CA und nachfolgender Sperre. Beides ersetzt keine reale NGINX-/LXC-/Readerabnahme. Keine Produktivkonten, echten Karten oder E-Mail-Zugangsdaten verwendet.

## Lokale Prüfung 0.4.0: E-Mail und Zertifikate

Vollständiger Browserablauf mit isolierter SQLite-Datenbank, synthetischem System-Admin/Teilnehmer und simuliertem SMTP: Verbindung speichern, eigene Testmail einreihen, erfolgreiche Annahme abwarten, aktivieren, globale Regel speichern, PDF per echter Dateiauswahl hochladen, Anerkennung mit Datum, separate Praxis, externer TrainingRecord, Tätigkeitsfreigabe, Ablaufübersichten und Löschvorschau mit anschließendem Entzug. Alle zwölf aufgenommenen Zustände bei 1440 und 390 px ohne horizontalen Seitenüberlauf; Eingaben besitzen Labels, zentrale Version ist sichtbar. SMTP-Passwort bleibt nach dem Speichern leer. Desktop-SMTP und mobile Prüfseite visuell kontrolliert.

Die 24 Bilder `zertifikate-mail-…-desktop.png` / `-mobil.png` stehen bei den [zugehörigen Bedienungsschritten](E-Mail-und-Zertifikate.md). `tools/preview-evidence.py` erzeugt ausschließlich temporäre Testdaten und ersetzt SMTP; `tools/capture-runtime.mjs --evidence` prüft den Ablauf. Kein echter Mailversand und keine Verbindung zu Produktivkonten. Reale LXC-Abnahme, Mailzustellung und fachliche Regeln bleiben offen.

## Nutzeraufnahmen des PDF-Ablaufs in 0.3.4

Fünf vom Nutzer übermittelte Original-PNGs belegen die sichtbare Oberfläche in Version 0.3.4: persönliche Startseite mit Nutzeranzeige und Trainingszeilen, erste Seite der 24-seitigen Drohnen-PDF, ausgefüllte Namens-/Hakenbestätigung, gültiger Abschlussnachweis und Übersicht mit neuem OK samt Ablaufdatum. Die vollständige Bildfolge mit Bedienung steht im [Einweisungsleitfaden](Einweisungen.md).

Die Originaldaten wurden ohne Bildbearbeitung unter `docu/screenshots/nutzer-0.3.4-01-…` bis `05-…` gespeichert und bytegleich mit den übermittelten Daten abgeglichen. Abmessungen von 1316 × 1298, 1316 × 1473, zweimal 1333 × 1153 und 1316 × 1309 Pixeln bleiben erhalten. Dies sind Nutzeraufnahmen, keine synthetischen Testbilder und keine Gestaltungsvorlagen. Die exakte Serverrevision, der Updateweg und weitere Quiz-/Praxisbedingungen sind damit nicht technisch geprüft.

## Persönliche Trainingsstartseite in 0.3.4

`node tools/capture-runtime.mjs --portal-training` verwendet ausschließlich eine isolierte lokale Testinstanz und dieselben synthetischen `PREVIEW_*`-Zugangsdaten wie der Trainingsmodus; `PREVIEW_ALLOW_TRAINING_CHANGES=synthetic` ist erforderlich. Vorbereitete Daten: ein neues veröffentlichtes Modul sowie gültiger Abschluss, offener persönlicher Anteil, abgelaufener und widerrufener Nachweis.

Chrome prüft bei 1440/390 px die Nutzeranzeige, die Trainingsliste direkt nach den drei Kontokacheln, Status und Ablaufdatum, nebeneinander angeordnete Namen/Aktionen auf Desktop und fehlenden Seitenüberlauf. Ein echter Start aus der Zeile wird ausgeführt und danach die Fortsetzen-Aktion geprüft. Nach Abmeldung darf keine Nutzeranzeige bleiben. Ein Aufruf von `/` mit gültiger Sitzung muss zur Übersicht führen. Die abschließende öffentliche Homepage-Prüfung im bisherigen `--training-status`-Modus meldet sich dafür vorher ab.

[Persönliche Startseite Desktop](screenshots/startseite-trainings-uebersicht-desktop.png) · [Persönliche Startseite mobil](screenshots/startseite-trainings-uebersicht-mobil.png)

107 Pythonprüfungen einschließlich sechs neuer Startseiten-/Identitätstests erfolgreich. Die Aufnahmen zeigen synthetische Daten und ergänzen die Bedienungsbeschreibung, nicht den Design-Guide. Serverupdate und reale Nutzerabnahme offen.

## Abschlussstatus und Homepage-Footer in 0.3.3

`node tools/capture-runtime.mjs --training-status` prüft eine isolierte lokale Testinstanz mit synthetischem Teilnehmerkonto. Der Modus verwendet die gleichen lokalen `PREVIEW_*`-Zugangsdaten und die explizite Markierung `PREVIEW_ALLOW_TRAINING_CHANGES=synthetic` wie der Trainingsablauf. Die vorbereitete Testdatenbank enthält vier Fälle: gültig abgeschlossen, Online-Teil mit noch offener persönlicher Einweisung, abgelaufen und widerrufen. Kein Zugriff auf Produktionsdaten.

Bei 1440/390 px werden die vier verschiedenen Kennzeichen einschließlich grünem OK geprüft sowie die zentrale Version im Footer von `/`. Die Nachweistabelle besitzt auf Mobilgeräten lesbare Mindestspaltenbreiten und einen eigenen horizontalen Scrollbereich; die Seite selbst läuft nicht über. Die Bilder sind lokale synthetische Bedienungsbeispiele, keine Designvorlagen oder fachlichen Sicherheitsfreigaben.

[Statusliste Desktop](screenshots/einweisung-status-liste-desktop.png) · [Statusliste mobil](screenshots/einweisung-status-liste-mobil.png)

[Homepage Desktop mit Version](screenshots/einweisung-status-homepage-desktop.png) · [Homepage mobil mit Version](screenshots/einweisung-status-homepage-mobil.png)

Zusätzlich sind 101 Pythonprüfungen erfolgreich. Vier neue Tests sichern tatsächlichen Abschluss, Ablauf/Widerruf, ausstehende Praxis, weiter gültige ältere Nachweise und die Trennung zwischen Personen ab.

## Echter großer Dateiupload in 0.3.2

`node tools/capture-runtime.mjs --upload-regression` prüft gezielt die echte Datei `docu/einweisungen_bsp/Sicherheitseinweisung_Akkus_nov26.pdf` mit Browser-Multipart-Upload. Dieselben isolierten lokalen Konten/Umgebungsvariablen und die explizite Freigabe `PREVIEW_ALLOW_TRAINING_CHANGES=synthetic` wie beim Trainingstest sind erforderlich. Der Modus erzeugt nur einen lokalen Testentwurf, lädt die 1,6-MB-Datei hoch und prüft 33 gespeicherte Seiten sowie Vorschau/Labels/Layout bei 1440/390 px. Er veröffentlicht kein Modul und erzeugt keinen Teilnehmerabschluss.

Vor Korrektur war dieser Upload im Anwendungstest mit HTTP 413 reproduzierbar. Nachher bestehen vier neue Transport-/Grenztests sowie der echte Chrome-Upload. Anders als der frühere direkte Renderingtest umfasst die neue Prüfung Formulardecoder, Dateitransport, Renderer und Datenbank. Zusätzlich alle zehn Originaldateien mit insgesamt 231 Seiten durch diese volle serverseitige Strecke geprüft, ohne Quellen zu ändern.

## PDF-Leseprüfung in 0.3.1

Der aktuelle Modus `node tools/capture-runtime.mjs --training` verwendet die im Repo enthaltene synthetische Datei `tests/fixtures/training-reading-two-pages.pdf` mit einer Hoch- und einer Querformatseite. Nur mit isoliertem Server unter `127.0.0.1`, synthetischem System-Admin/Teilnehmerkonto und `PREVIEW_ALLOW_TRAINING_CHANGES=synthetic` verwenden. Weiterhin benötigt: `PREVIEW_URL`, `PREVIEW_ACCOUNT_EMAIL`, `PREVIEW_ACCOUNT_PASSWORD`, `PREVIEW_TRAINING_PARTICIPANT_EMAIL`, `PREVIEW_TRAINING_PARTICIPANT_ID`. Lokale `training-upload.*`-Dateien werden für diesen Modus nicht mehr benötigt.

Der Browser erstellt einen Entwurf, lädt die echte PDF hoch, prüft den fehlenden Textseiten-Editor, fügt eine Frage hinzu und veröffentlicht. Danach arbeitet ein Teilnehmer beide PDF-Seiten durch; Portrait-/Landscape-Darstellung, Zoom mit begrenztem Scrollbereich, Namensfeld ohne Vorbelegung, Ablehnung eines falschen Namens, bewusste Bestätigung und Quizversuche werden geprüft. Die Liste zeigt die noch offene persönliche Einweisung; das Team bestätigt sie und der Nachweis erscheint. Ein direkter Team-POST als Teilnehmer bleibt gesperrt.

20 neue Desktop-/Mobilaufnahmen bei 1440/390 px stehen mit `einweisung-pdf-…` in `screenshots/` und sind in der [Bedienungsbeschreibung](Einweisungen.md) eingebunden. Beide gerenderten Test-PDF-Seiten, mobile Leseseite und Desktop-Namensformular wurden zusätzlich visuell kontrolliert. Die folgenden Beschreibungen/Dateien ab 0.3.0 sind historische Prüfstände; deren damaliger Textseiten-/Anhangsablauf ist durch den PDF-Import ersetzt.

Zusätzlicher lokaler Renderingtest mit den neu bereitgestellten Originalunterlagen unter `docu/einweisungen_bsp`: 3DScanner 18, Airbrush/Lackieren 26, Akkus 33, Drohnen 24, FDM 19, Kleben/Schmieren 28, LaserCutter 20, Löten 21, SLA/Resin 20 und Transferpressen 22 Seiten. Alle zehn PDFs mit zusammen 231 Seiten erfolgreich verarbeitet; unveränderte Quellbytes verifiziert. Erste und letzte Akkuseite visuell kontrolliert. Renderausgaben/Prüfmetadaten ausschließlich unter ignoriertem `.local/real-pdf-review`, keine echte Veröffentlichung oder Teilnahme erzeugt.

## Einweisungsprüfung in 0.3.0

Die aktuellen [Bedienungsbilder der Einweisungen](Einweisungen.md) zeigen eine isolierte lokale Testinstanz mit synthetischen Konten und ausdrücklich nicht fachlich freigegebenen Inhalten. Vierzehn Aufnahmen decken Vorgaben, Editor, Selbststart-Katalog, Inhaltsseite mit Bild/PDF, Quiz, Team-Bestätigungen und Nachweis auf Desktop/Mobil ab; sie gehören nicht in den Design-Guide.

Der damalige Browsermodus prüfte den vollständigen Ablauf über die Browserformulare. Für die heute aktuelle Prüfung den Abschnitt 0.3.1 oberhalb verwenden. Historische Voraussetzungen: nur unter `127.0.0.1` mit synthetischem System-Admin und weiterem Teilnehmerkonto verwenden. `PREVIEW_URL`, `PREVIEW_ACCOUNT_EMAIL`, `PREVIEW_ACCOUNT_PASSWORD`, `PREVIEW_TRAINING_PARTICIPANT_EMAIL`, `PREVIEW_TRAINING_PARTICIPANT_ID` und `PREVIEW_ALLOW_TRAINING_CHANGES=synthetic` setzen. Unter `.local/training-upload.png` und `.local/training-upload.pdf` synthetische Dateien bereitstellen. Der Test legt einen Kurs, Uploads, Teilnahme und Nachweis in der Testdatenbank an; weder echte Konten noch reale Sicherheitsinhalte verwenden.

Geprüft sind Desktop-/Mobilbreite 1440/390 px, Versionsanzeige, Feldbeschriftung, Seitenüberlauf, Bilddarstellung/PDF-Typ, Veröffentlichung mit gesperrtem Editor, fehlgeschlagenes/bestandenes Quiz, getrennte Praxis-/Teamfreigabe und verweigerter direkter Bestätigungsaufruf als Teilnehmer. Inhaltsseite mobil und Abschlussansicht Desktop zusätzlich visuell kontrolliert. Historische Prüfaufnahmen ab 0.1.0 folgen unverändert.

## Erste installierbare Startseite

Die Flask-Startseite in `makerlab_pass/templates/index.html` und `makerlab_pass/static/site.css` verwendet die vorhandene Bildmarke, Farbwelt und Systemschriften. Sie zeigt die Version aus `version.py`, den Betriebsmodus und die tatsächliche Datenbank-/Release-Bereitschaft. Ab 0.2.0 führt die Statusseite zur tatsächlich implementierten Anmeldung; Einweisungen, Zertifikate, Chat und Anwesenheit bleiben als spätere Schritte gekennzeichnet. Die getrennten Gestaltungsvorlagen stehen im [Design-Guide](Design-Guide.md).

Die folgenden beiden Aufnahmen zeigen die lokal gestartete Anwendung mit Testdatenbank, keine bereits abgenommene LXC-Installation:

![Installationsseite auf dem Desktop](screenshots/installation-desktop.png)

![Installationsseite auf dem Mobilgerät](screenshots/installation-mobil.png)

Bei laufender lokaler Anwendung lassen sich diese Bilder mit `node tools/capture-runtime.mjs` erneuern. Standardadresse ist `http://127.0.0.1:8766`; abweichende Adresse über `PREVIEW_URL`, Chrome-/Chromium-Pfad über `CHROME_BIN` setzen. Der Test prüft HTTP-Erfolg, Version, Bereitschaft, Bilder und horizontale Überläufe bei 1440 und 390 Pixeln.

## Lokal geprüfte Kontooberflächen ab 0.2.0

### Settings-Rechtematrix in 0.2.4

Settings bietet **General** und für System-Admins **Permissions**. Die Matrix zeigt Rechte als Zeilen und die fünf Rollen als Spalten, mit beschrifteten Checkboxen und markierten festen Zellen. Vorbereitete Einweisungsrechte sind ausdrücklich als noch nicht verfügbare Fachfunktionen gekennzeichnet. Auf Mobilgeräten lässt sich die Tabelle seitlich scrollen; die Rechtsspalte bleibt sichtbar.

![Rechtematrix mit beispielhaft erteilten Hiwi-Rechten, lokaler Stand 0.2.4](screenshots/konten-rechtematrix-hiwi-desktop.png)

![Mobile Rechtematrix mit feststehender Rechtsspalte, lokaler Stand 0.2.4](screenshots/konten-rechtematrix-mobil.png)

Weitere Aufnahmen: [Startwerte Desktop](screenshots/konten-rechtematrix-desktop.png), [Hiwi-Auswahl mobil](screenshots/konten-rechtematrix-hiwi-mobil.png). Alle Aufnahmen zeigen synthetische Konten und lokale Testrechte.

`node tools/capture-runtime.mjs --permissions` prüft Darstellung und Speicherung sowie den vollständigen Ablauf: Hiwi erhält Kontofreischaltung, führt sie aus, der System-Admin entzieht sie wieder, danach verweigert auch ein direkter POST die Aktion. Vorbereitete Einweisungsrechte werden auf Speicherung geprüft, nicht auf eine noch fehlende Fachfunktion. Dafür ausschließlich eine isolierte lokale Testinstanz unter `127.0.0.1` mit synthetischem System-Admin, Hiwi und mindestens zwei ausstehenden Teilnehmerkonten verwenden; `PREVIEW_URL`, `PREVIEW_ACCOUNT_EMAIL`, `PREVIEW_ACCOUNT_PASSWORD` und `PREVIEW_ALLOW_PERMISSION_CHANGES=synthetic` lokal setzen. Der Test verändert Rollenrechte und schaltet ein synthetisches Konto frei. Desktop/Mobil, geschützte Systemzellen und Hiwi-Sperre der Matrix sind geprüft; reale Abnahme bleibt offen.

### Rollenfilter und Hiwi in 0.2.3

Personengruppe und Rolle haben getrennte Filter und Erläuterungen. Die Rolle zeigt lesbare Bezeichnungen einschließlich **Hiwi – Student assistant**. Der Rollen-Editor erläutert Rechte sowie die unveränderte Personengruppe/Studiengangszuordnung und übernimmt die Wahl über **Save role**. Die Ansicht eines Hiwi zeigt Teilnehmerkonten ohne Bearbeitungs-/Freischaltformulare.

![Student plus Hiwi filtern, lokaler Stand 0.2.3](screenshots/konten-rolle-hiwi-desktop.png)

![Hiwi-Leseansicht eines Teilnehmerkontos, lokale Mobilansicht 0.2.3](screenshots/konten-hiwi-leseansicht-mobil.png)

Weitere Aufnahmen: [Rollenfilter Desktop](screenshots/konten-rollenfilter-desktop.png), [Rollenfilter mobil](screenshots/konten-rollenfilter-mobil.png), [Student/Hiwi mobil](screenshots/konten-rolle-hiwi-mobil.png), [Rolle bearbeiten](screenshots/konten-rolle-bearbeiten-desktop.png) und [Hiwi-Leseansicht Desktop](screenshots/konten-hiwi-leseansicht-desktop.png). Alle Aufnahmen zeigen synthetische Konten; keine Nutzeraufnahmen mit persönlichen Kontodaten wurden übernommen.

`node tools/capture-runtime.mjs --role-access` prüft den vollständigen Ablauf Participant → Hiwi → Participant samt Rollenfilter, erhaltener Personengruppe und Leseansicht nach Anmeldung als Hiwi. Dafür eine isolierte lokale Testinstanz unter `127.0.0.1` mit synthetischem System-Admin, Hiwi/Staff/Teilnehmern und ausstehendem Teilnehmerkonto verwenden. `PREVIEW_URL`, `PREVIEW_ACCOUNT_EMAIL`, `PREVIEW_ACCOUNT_PASSWORD` und `PREVIEW_ALLOW_ROLE_CHANGES=synthetic` lokal setzen. Das Skript ändert Rollen synthetischer Testkonten. Layouts bei 1440/390 px sowie gesperrte Verwaltungs-/Einstellungsaufrufe werden geprüft; reale Abnahme bleibt offen.

### Accounts-Filter in 0.2.2

Die Accounts-Seite enthält über der Liste kombinierbare Filter für Personengruppe, Fakultät/Organisation und Kontostatus. Bei Student erscheint der optionale Studiengang; ein Fakultätswechsel setzt ihn zurück. Die Tabelle zeigt zusätzlich Personengruppe/Studiengang und Fakultät/Organisation. Auf schmalen Bildschirmen wird nur der Tabellenbereich seitlich gescrollt, während die Formularfelder vollständig in einer Spalte bleiben.

![Accounts mit Filterauswahl, lokaler Stand 0.2.2](screenshots/konten-filter-desktop.png)

![Student und gesperrtes Konto vorausgewählt, lokale Mobilansicht 0.2.2](screenshots/konten-filter-student-gesperrt-mobil.png)

Weitere Aufnahmen: [mobile Startauswahl](screenshots/konten-filter-mobil.png) und [kombinierte Desktopfilter](screenshots/konten-filter-student-gesperrt-desktop.png). Alle Aufnahmen verwenden synthetische Konten; eine Nutzerabnahme der neuen Filter liegt noch nicht vor.

Der gezielte Browsercheck heißt `node tools/capture-runtime.mjs --account-filters`. Eine isolierte Testinstanz mit synthetischem Admin, mehreren Personengruppen, unterschiedlichen Fakultäten/Studiengängen und gesperrtem Testkonto bereitstellen. `PREVIEW_URL`, `PREVIEW_ACCOUNT_EMAIL` und `PREVIEW_ACCOUNT_PASSWORD` lokal setzen. Die synthetische Fixture aus `AccountsTest.filter_fixture` deckt die erwarteten Fälle ab. Der Check prüft Bedingung/Sichtbarkeit des Studiengangs, Auswahlrücksetzung, kombinierte Suche, URL-Erhalt, Zurücksetzen und Layout bei 1440/390 px.

### Benutzeranlage ohne Mail in 0.2.1

Die neue Benutzeranlage, der verpflichtende Erstpasswortwechsel und die Übersicht eines manuell angelegten Kontos wurden mit synthetischen Konten und **deaktiviertem** Mailtransport bei 1440/390 px lokal geprüft. Das Browserformular erstellt das Konto, führt zur Passwortänderung, weist danach das Startpasswort ab und akzeptiert das neue Passwort bis zum Profilzugang. Dies ist noch keine Nutzerabnahme der installierten Anwendung. Die älteren Aufnahmen unterhalb zeigen weiterhin den Stand 0.2.0.

![Benutzer ohne Mail erstellen, lokaler Stand 0.2.1](screenshots/konten-anlage-ohne-email-desktop.png)

![Erstpasswortwechsel auf dem Mobilgerät, lokaler Stand 0.2.1](screenshots/konten-startpasswort-mobil.png)

Weitere Aufnahmen: [mobile Anlage](screenshots/konten-anlage-ohne-email-mobil.png), [Desktop-Erstwechsel](screenshots/konten-startpasswort-desktop.png), [manuelles Konto](screenshots/konten-manuelles-konto-desktop.png) und [mobile Übersicht](screenshots/konten-manuelles-konto-mobil.png).

Der gezielte Browsercheck heißt `node tools/capture-runtime.mjs --manual-accounts`. Er verlangt eine isolierte lokale Testinstanz unter `127.0.0.1` mit deaktiviertem Mailtransport, synthetischem Admin und Studiengängen sowie `PREVIEW_ALLOW_ACCOUNT_CREATION=synthetic`. `PREVIEW_URL`, `PREVIEW_ACCOUNT_EMAIL` und `PREVIEW_ACCOUNT_PASSWORD` lokal setzen. Der Test legt ein synthetisches Konto an und ändert dessen Passwort; keine echten Konten verwenden.

### Vorherige Kontooberflächen und Nutzerabnahme

Am 3. Dezember 2026 hat der Nutzer zwei Aufnahmen aus dem laufenden System übermittelt: die Anmeldeseite mit der Erfolgsmeldung zur Passwortänderung und danach die angemeldete Kontoübersicht. Beide zeigen Version 0.2.0 im Footer. Zusammen mit „jetzt gehts“ bestätigen sie die Passwortänderung mit anschließender erneuter Anmeldung. Der zuvor gemeldete Fehler ist geschlossen; eine konkrete Ursache ist nicht belegt. Die Aufnahmen wurden im Chat geprüft, ohne zusätzliche Bilddateien ins Repository zu übernehmen. Die folgenden gespeicherten Aufnahmen zeigen weiterhin die lokale Testinstanz mit synthetischen Konten.

Anmeldung, Registrierung, Kontoübersicht, Profil, Benutzerverwaltung und Einstellungen verwenden die vorhandene Farbwelt, Systemschrift, beschriftete Formularfelder und Tastaturfokus. Die tatsächlich laufende Flask-Anwendung wurde mit synthetischen Konten lokal bei 1440 und 390 Pixeln geprüft, einschließlich Anmeldung im Browser, Studiengangsfilter, Versionstitel und horizontalem Seitenüberlauf. Diese Aufnahmen sind keine LXC- oder SMTP-Abnahme. Der nachfolgende historische LXC-Teststand bleibt getrennt.

![Anmeldung am Arbeitsplatz, lokaler Stand 0.2.0](screenshots/konten-anmeldung-desktop.png)

![Registrierung auf dem Mobilgerät, synthetische Studiengangsliste](screenshots/konten-registrierung-mobil.png)

![Backend mit kommagetrennter Domainliste und Sitzungseinstellungen](screenshots/konten-einstellungen-desktop.png)

Weitere geprüfte Aufnahmen: [mobile Anmeldung](screenshots/konten-anmeldung-mobil.png), [Desktop-Registrierung](screenshots/konten-registrierung-desktop.png), [Übersicht](screenshots/konten-uebersicht-desktop.png), [mobile Übersicht](screenshots/konten-uebersicht-mobil.png), [Profil](screenshots/konten-profil-desktop.png), [mobiles Profil](screenshots/konten-profil-mobil.png), [Kontenverwaltung](screenshots/konten-verwaltung-desktop.png), [mobile Kontenverwaltung](screenshots/konten-verwaltung-mobil.png) und [mobile Einstellungen](screenshots/konten-einstellungen-mobil.png).

`node tools/capture-runtime.mjs --accounts` ergänzt den normalen Statusseitencheck um diese sechs Kontoseiten. Dafür eine isolierte lokale Testinstanz mit synthetischem System-Admin, aktivem Test-Mailtransport und synthetischen Studiengängen bereitstellen; dessen Daten über `PREVIEW_ACCOUNT_EMAIL` und `PREVIEW_ACCOUNT_PASSWORD` lokal setzen. Das Skript schreibt keine Passwörter in die Ausgabe. Niemals mit echten Konten oder Produktivdaten für veröffentlichte Screenshots ausführen.

## Nutzeraufnahme aus dem Homeoffice LXC

**Früherer Teststand vom 2. Dezember 2026, Version 0.1.0.** Der vom Nutzer bereitgestellte Screenshot zeigt die Startseite im Browser am Arbeitsplatz-PC über die lokale Container-Adresse. Die Anwendung und ihre Ressourcen sind sichtbar erreichbar. Die Statuskarte meldet **„Setup needs attention“**. Anschließend hat der Nutzer die erfolgreiche Installation bestätigt. Die Aufnahme dokumentiert den vorangegangenen Zwischenstand; neue Diagnoseausgaben oder ein aktualisierter Screenshot wurden nicht vorgelegt. Eine konkrete Fehlerursache oder Behebung ist damit nicht belegt.

![Nutzeraufnahme der erreichbaren LXC-Startseite in Version 0.1.0 mit offener Bereitschaftsprüfung](screenshots/lxc-homeoffice-0.1.0-bereitschaft-offen.png)

Die Originalaufnahme wurde unverändert übernommen. Die darin sichtbare Netzwerkadresse gehört ausschließlich zur Homeoffice-Testumgebung. Diese Aufnahme dokumentiert den beobachteten Fehlerzustand und wird getrennt von den lokal erzeugten Aufnahmen mit „Application ready“ geführt. Diagnosebefehle stehen in der [Einsteigeranleitung](Installation-und-Updates.md#dienst-und-letzte-meldungen-anzeigen).

Die anschließende Nutzeraufnahme der RDP-Sitzung zu `192.168.1.199` bestätigt die sichtbare Kiosk-Webanzeige ohne Browserleisten. Die Seite meldet weiterhin Serverversion 0.1.0 und „Setup needs attention“. Diese Beobachtung aktualisiert den Teststand nach der zuvor bestätigten Installation: Fernanzeige funktioniert, Serverbereitschaft ist offen. Die Aufnahme wurde im Chat geprüft; hier wurde keine zusätzliche Bilddatei angelegt. Kiosk-Setupversion 0.1.1 und angezeigte Serverversion 0.1.0 sind getrennte Stände. Das äußere RDP-Fenster und Scrollbalken sind sichtbar; eine optimale Auflösungsanpassung ist noch zu prüfen.

Nach der gezielten Rechtekorrektur an `REVISION` zeigt eine weitere Nutzeraufnahme aus dem Arbeitsplatzbrowser unter `http://192.168.1.167:8080` „Application ready“ in Serverversion 0.1.0. Zusätzlich liegt der erfolgreiche Statuslauf mit Exit-Code 0 vor. Damit ist die Serverbereitschaft nach der Reparatur bestätigt. Auch diese Aufnahme wurde im Chat geprüft, ohne eine neue Bilddatei anzulegen; sie ist kein neuer RDP- oder Kiosk-Neustartnachweis.
