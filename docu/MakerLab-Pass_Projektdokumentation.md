# MakerLab Pass

*Safety training, certificates, and NFC check-in for makerspaces.*

**GitHub-Repository** `makerlab-pass` · **Version** 0.6.16 · **Stand** 15. Dezember 2026 · **Projektentwurf für Codex**

[README](../README.md) · [Roadmap](Roadmap.md) · [Timeline](Timeline.md) · [Datenbank](Datenbank.md) · [Betrieb](Betrieb.md) · [Design-Guide](Design-Guide.md) · [Zentrale Projektversion](../version.py)

## Teilnehmergrenze für Termine 0.6.14 und Schema 0026

Reguläres Backendupdate nach vorheriger Sicherung mit Migration **0025 → 0026**. Die neue optionale Spalte max_participants erhält alle bestehenden Termine und Buchungen zunächst ohne Teilnehmergrenze. Neue Termine und Formularbearbeitungen verlangen eine maximale Teilnehmerzahl von 1–9999; ein Absenken unter vorhandene Buchungen ist gesperrt. Freie Plätze und Ausgebucht werden angezeigt; Buchungen werden auch bei gleichzeitigem Zugriff gegen die Grenze geprüft. Eine eigene Stornierung gibt den Platz wieder frei. [Bedienung, Bilder und Prüfplan](Einweisungen.md#maximale-teilnehmerzahl-ab-0614).

Keine neue Bibliothek, Dienstkonfiguration, Matrixfreigabe oder Desktop-App erforderlich. Portable Sicherungen enthalten die Grenze und erfordern wie bisher denselben Schemastand auf Quelle und Ziel. Keine reale Installation verändert; echte Übernahme/Abnahme offen.

## Persönliche Terminübersicht 0.6.13

Reguläres Backendupdate mit neuen Templates und statischen Dateien; Schema bleibt **0025**. Keine neue Migration, Bibliothek, Matrixfreigabe oder Desktop-App erforderlich. Alle aktiven eingerichteten Konten finden **Persönlich → Termine** mit allen Einweisungsterminen als Tabelle, 30 Terminen je Seite, eigener Buchung/Anwesenheit und Detailzugang. Die Hinweiseausblendung erledigter persönlicher Einweisungen und die geschützte Mitarbeiterverwaltung bleiben erhalten. [Bedienung, Bilder und Prüfplan](Einweisungen.md#persönliches-menü-termine-ab-0613). Keine echte Installation verändert; reale Übernahme/Abnahme offen.

## Einweisungstermine 0.6.12 und Schema 0025

Reguläres Backendupdate mit vorheriger Sicherung und Migration **0024 → 0025**. Neue Tabellen instruction_appointments und instruction_bookings speichern versionierte Termine, unveränderliche Checklistenquelle, Buchungen, Anwesenheit und Verweise auf individuelle Protokolle. Bestehende Einweisungen und Nachweise bleiben erhalten. Keine neue Bibliothek, Dienstkonfiguration oder Desktop-App erforderlich. Portable Sicherungen enthalten die neuen Tabellen; für einen Import müssen Quelle und Ziel dasselbe Schema haben. Alte Sicherungen gegebenenfalls zuerst in einer passenden isolierten Version wiederherstellen und regulär migrieren.

**Verwaltung → Einweisungstermine** und der aufklappbare Übersichtsbereich bieten Planung, Buchung und gemeinsame Durchführung mit expliziter Anwesenheitsauswahl. Neue Rechte **appointments.manage** und **appointments.view** in bestehenden Matrizen ausdrücklich erteilen; Durchführung zusätzlich mit dem vorhandenen Praxisrecht und Kontoleserechten. Nicht erschienene Personen erhalten keine Bestätigungsaufgabe. [Bedienung, Bilder und Prüfplan](Einweisungen.md#persönliche-einweisungstermine-ab-0612). Keine echte Installation verändert; reale Übernahme/Abnahme offen.

## Erweiterung 0.6.11: unbearbeitete Module im Modulzugang

Normales Backendupdate, Schema bleibt **0024**; keine neue Migration, Bibliothek, Dienstkonfiguration oder Desktop-App erforderlich. Unter Modulzugang bietet der Zuweisungsselect nur noch nicht bearbeitete aktive veröffentlichte Module des betrachteten Kontos an. Historie gilt über Versionen/Sprachen, ein Eintrag je Modul, bei fehlenden Treffern ein Hinweis. Vorhandene Zugänge und Präsenznachweisauswahl behalten ihre bisherigen Regeln. [Bedienung, Bilder und Prüfstand](Einweisungen.md#modulzugang-nur-unbearbeitete-module-ab-0611). Keine echte Installation verändert; reale Übernahme/Abnahme offen.

## Erweiterung 0.6.10: portable Vollsicherung und Hiwi-Datenschutz

Reguläres Backendupdate, Schema bleibt **0024**; keine neue Migration, Bibliothek oder Desktop-App erforderlich. **Einstellungen → Datensicherung** bietet ausschließlich System-Admins vollständigen Export und bestätigten Import in eine neue Installation, ohne Logdateien. Vor dem vollständigen Ersatz wird das Ziel gesichert. Nach Import mit Zugangsdaten aus der Sicherung anmelden und SMTP prüfen; alte Sitzungen/Links und wartende Mails werden nicht wieder aktiv. [Schrittweise Umzugsanleitung, Bilder, Proxygrenzen und Rücksicherung](Datensicherung.md).

Der erzeugte Gunicorn-Webdienst erhält für die begrenzten synchronen Sicherungen ein Zeitlimit von **300 Sekunden**. Bei einem Reverse Proxy für den Importpfad die Uploadgrenze auf **513 MiB** einschließlich Formularrahmen und passende Zeitlimits setzen; vorhandene Proxy-/HTTPS-/Zugriffsvorgaben beibehalten. Die Anwendung selbst begrenzt die Sicherungsdatei auf 512 MiB. Während des Imports mit einer kurzen Unterbrechung für andere Schreibzugriffe rechnen; bevorzugt eine neue, noch nicht genutzte Zielinstallation verwenden. Kein selektiver Datenimport in diesem Schritt.

Die ausdrücklich freigegebenen Hiwi-Regeln sind ebenfalls umgesetzt: fremde E-Mail, abgeschlossene Einweisungen und noch persönliche Einweisungsschritte sehen, Chat öffnen; keine weiteren fremden Profildaten. Auch frühere großzügige Matrizen und Direktaufrufe umgehen diese Grenze nicht. [Hiwi-Bedienung und Bilder](Konten-und-Anmeldung.md#hiwi-datenschutz-ab-0610). Lokale Tests von echter Serverübernahme unterscheiden; kein reales Deployment oder Proxyupdate ausgeführt.

## Erweiterung 0.6.9: kompakte Verwaltung und persönliche Hinweise

Normales Backendupdate mit neuen Templates und statischen Dateien. Schema bleibt **0024**; keine neue Migration, Bibliothek, Dienstkonfiguration oder Desktop-App erforderlich. Protokollvorschau, Einstellungsnavigation und vier Verwaltungslisten sind kompakter. Übersicht und Meine Einweisungen starten mit geschlossenen verfügbaren Angeboten; die Übersicht zeigt ungelesene eigene und berechtigte Teamnachrichten. Der Terminhinweis bezeichnet nur eine künftige Funktion, keine bereits verfügbaren Einladungen. [Bedienung, Bilder und Prüfstand](Oberflaechenpruefung.md#lokale-prüfung-069-kompaktere-oberfläche). Nach Übernahme die neuen Ansichten mit den jeweils berechtigten Rollen prüfen. Keine echte Installation verändert; Serverübernahme und Nutzerabnahme offen.

## Erweiterung 0.6.8: persönliche Einweisungsaufgaben im Verwaltungsmenü

Berechtigte Mitarbeiter, Admins und System-Admins finden persönliche Einweisungsaufgaben über einen eigenen Verwaltungsmenüpunkt mit Anzahl, auch bei null. Die neue Liste trennt Online-Teil noch offen, Durchführung offen und Teilnehmerbestätigung ausstehend und bietet Suche, Modul-/Statusfilter und 30 Aufgaben je Seite. Die persönliche Übersicht zeigt dieselben Zahlen und einen dauerhaften Einstieg. Aktive Zuweisungen ohne Start und Kontohindernisse sind erkennbar, ohne vorzeitige Durchführung freizugeben. Kontoanlage allein erzeugt keine Modulzuweisung; Nachweise und ursprüngliche Sprach-/Versionsbindungen bleiben erhalten. Bestehende Matrix- und Kontoleserechte, Schutz von System-Admin-Konten und die begrenzte persönliche Selbsttestausnahme ausschließlich für System-Admins gelten auch für Zähler und direkte Aufrufe. Schema bleibt 0024, kein Desktopupdate allein hierfür. [Bedienung, Bilder und Prüfplan](Einweisungen.md#persönliche-einweisungen-auffinden-ab-068). Reale Serverübernahme und Nutzerabnahme offen.

## Erweiterung 0.6.7: konfigurierbare tägliche Aktivitätsprotokolle

System-Admins wählen unter Einstellungen → Protokolle einzelne Aktionen aus und stellen die automatische Dateilöschung über die Zahl der Aufbewahrungstage ein. Zum ersten realen Testbetrieb sind alle Aktionen und 30 Tage vorbelegt; später lässt sich der Umfang verringern. Tägliche UTC-JSONL-Dateien, geschützte Tagesdownloads und ein unabhängiger Minuten-Timer ergänzen die bisherige transaktionssichere Datenbank-Audithistorie. Schema 0024 ergänzt eine atomare Exportwarteschlange mit Wiederanlauf nach Schreibfehlern. Ganze Dateien enthalten Aktivitäten geschützter Konten und bleiben daher System-Admins vorbehalten; die geplante eingeschränkte Auditansicht für normale Admins bleibt getrennt.

An-/Abmeldung, Kontoanlage, Passwort-Reset, Online- und persönliche Einweisung einschließlich beider Bestätigungen sowie Zertifikats-, NFC-/Besuchs-, Mail-/Chatmetadaten und Verwaltungsereignisse sind angebunden. HTTP-Fehler erhalten sichere Anfragereferenzen und technische Metadaten ohne vertrauliche Request-/Exceptiontexte. Keine Passwörter, Tokens, UID oder freien Inhaltsdaten in Dateien. Aufbewahrung löscht die Tagesdateien und veraltete Exportaufträge, nicht die getrennte Datenbank-Audithistorie oder frühere Sicherungen. Neue Fachereignisse können zentral über audit ergänzt werden. [Bedienung, Bilder, Grenzen, Erweiterungsliste und Prüfplan](Protokollierung.md). Lokale Prüfungen und echte Serverabnahme getrennt führen; kein reales Deployment ausgeführt.

## Korrektur 0.6.6: Versions- und Modularchivierung getrennt

Versionsarchivierung betrifft ausschließlich die benannte Fassung in ihrer Sprache. Ganze Modularchivierung sperrt dagegen alle Fassungen, ohne deren einzelne Status zu überschreiben. Die bislang benachbarten Aktionen werden auf getrennten Seiten angeboten; Version/Sprachangabe beziehungsweise vollständiger Modulumfang und ausdrückliche Bestätigung sind sichtbar. Eine neue bestätigte Modulwiederaktivierung erhält individuelle Archivierungen, Entwürfe, Nachweise, Widerrufe und Pausen. Keine automatische Reaktivierung beim Update. [Bedienung, Bilder und Prüfplan](Einweisungen.md#version-oder-ganzes-modul-archivieren-ab-066). Schema bleibt 0023; reales Backendupdate und Nutzerabnahme offen.

## Erweiterung 0.6.5: persönliche Einweisung mit Checkliste und Teilnehmerbestätigung

Der Modulersteller liefert und prüft je Einweisungsversion eine Markdown-Datei mit Kategorien (`# `) und Pflichtcheckpunkten (`- `). Die Anwendung erzeugt daraus das Formular. Berechtigte Mitarbeiter sehen offene persönliche Einweisungen auf ihrer Übersicht, dokumentieren Checkpunkte und optionalen für Teilnehmer sichtbaren Freitext, speichern Zwischenstände und bestätigen die Durchführung mit Sicherheitsabfrage. Anschließend bestätigt der Teilnehmer im entsprechenden Modul neben der Online-Lesebestätigung seine Teilnahme mit vollständigem Namen und ausdrücklicher Erklärung. Erst beide Seiten erfüllen die neue persönliche Abschlussbedingung; keine zusätzliche dritte Teamfreigabe.

Quellfassung und persönliches Protokoll bleiben nachvollziehbar. Korrekturen vor Teilnehmerabschluss erzeugen begründete neue Runden; abgeschlossene Nachweise bleiben schreibgeschützt und können wie bisher begründet widerrufen werden. Schema 0023 erhält bestehende veröffentlichte Regeln und Nachweise. Mitarbeiterprofil-Auswahl betreuter Module folgt später. [Bedienung, Dateivorlage, Bilder und Prüfplan](Einweisungen.md#persönliche-einweisung-mit-markdown-checkliste-ab-065). Lokale Umsetzung ist keine reale LXC-/Nutzerabnahme.

## Erweiterung 0.6.4: Erfassungsstationen ersetzen alte Kopplung

Die Nutzerbestätigung „das funktioniert“ vom 10. Dezember 2026 nimmt die 0.6.3-Funktion allgemein ab. Auf ausdrücklichen Folgeauftrag ersetzt die neue Stationsübersicht die Reader-verbinden-Seite: Konto und verfügbare Station wählen, im Konto vorausgewählte Station prüfen und Scan bewusst starten/speichern. Alte Codekopplung, Maschinen-API und CLI-Agent sind entfernt. Schema 0021 bereinigt deren kurzlebige Daten und erhält Karten sowie Stationsaufträge/-schlüssel. Vorhandene Desktop-App 0.6.3 bleibt kompatibel. [Bedienung und Prüfplan](NFC-und-Anwesenheit.md#erfassungsstationen-statt-readerkopplung-ab-064); neue Webübersicht im echten Betrieb noch offen.

## Erweiterung 0.6.3: kombinierte Erfassungsstation

Dauerhaft registrierte Stationsaufnahme über die zentrale Webseite lokal implementiert; kombinierte Anzeige und Erfassung vom Nutzer am 9. Dezember gewählt. Eigener Aufnahmeschlüssel, exklusive sitzungsgebundene Reservierung und ausdrückliches Speichern erhalten die bestehenden Kartenregeln. [Ablauf, Grenzen und Prüfplan](NFC-und-Anwesenheit.md#dauerhaft-registrierte-erfassungsstation-ab-063). Schema 0020; kein reales Deployment oder neue Hardwareabnahme aus lokalen Tests ableiten.

## Erweiterung 0.6.0: Desktop-Terminal für Windows und Ubuntu

Der Nutzer beauftragt eine einfachere lokale Testeinrichtung mit GUI, Vollbild und Autostart und bestätigt Ubuntu 26.04 LTS als Linux-Ziel neben Windows. Native PySide6-App wiederverwendet PC/SC- und Stationsanzeigelogik. Reader am App-PC anschließen, Serveradresse und read-only Stationsschlüssel im GUI hinterlegen, Verbindung prüfen und optional bei Anmeldung im Vollbild starten. Schlüssel in Windows WinVault oder Linux Secret Service, keine Klartextablage; ohne Schlüsselbund nur Sitzungsbetrieb. Logo/Personenanzeige entspricht dem bisherigen Testterminal und bucht keine Anwesenheit. Schema 0019 bleibt bestehen. [Einrichtung, Pakete und Nachweisstand](Desktop-Terminal.md). Das frühere Audit-/Betriebsziel von 0.6.0 bleibt in der Roadmap als vorläufiges Folgevorhaben 0.7.0 erhalten.

## Erweiterung 0.5.19: individuelle Lesungen für Admin-Absender

Schreibt ein Admin oder Super-Admin an MakerLab, wird das Lesen auf der Teamseite je Konto bestätigt. Andere Absender behalten den gemeinsamen Team-Lesestatus. Absenderrolle beim Senden festhalten, persönliche Quittungen für Status, Polling, Zähler und Mailjobs verwenden. Bisherige Zugriffsrechte und aktive sichtbare Leseschritte erhalten; konten- und sitzungsgebundene Tickets verhindern fremde Bestätigungen. Migration 0017 erhält alte Inhalte und übernimmt nur konkret bekannte frühere Leser. [Bedienung und lokale Bilder](Chat-und-Nachrichten.md). Reales Update und Nutzerabnahme offen.

## Erweiterung 0.5.18: persönliche Funktionen und Verwaltung

Zwei Menügruppen mit persönlichen Funktionen oben und berechtigten Verwaltungsaufgaben darunter. Eigene Einweisungen, Fristen, Anwesenheit und Nachrichten von Modulverwaltung und Teamansichten getrennt. Richtige aktive Markierung pro Scope, keine neue Rechtevergabe, leere Verwaltungsgruppe ausblenden. Persönliche und Teamnachrichten erhalten getrennte Ungelesen-Zähler; bestehende Gesamtzahl und Leseregeln bleiben erhalten. Schema weiterhin 0016, keine neue Abhängigkeit. [Bedienung und aktuelle Bilder](Konten-und-Anmeldung.md). Reale Übernahme und Nutzerabnahme offen.

## Erweiterung 0.5.17: Archivierungsgrund und Nutzerhinweise

Meine Einweisungen zeigt jetzt vier unabhängig klappbare Bereiche: Nachweise und verfügbare Module standardmäßig offen, Durchläufe und Archiv standardmäßig geschlossen, in genau dieser Reihenfolge. Direktlinks öffnen das jeweilige Ziel. Keine neue Migration oder gespeicherte Präferenz. 27 bestehende Prüfungen und Desktop-/Mobilbrowser erfolgreich; Übernahme und Nutzerabnahme dieser Anzeigeänderung offen.

Nutzer bestätigt Filter, Modultabelle und Menümarkierung. Archivhinweise auf Titel, Grund und einen kurzen nächsten Schritt gekürzt. Pflichtfeld zusätzlich bei Modul archivieren; Migration 0016 speichert den Modulgrund getrennt von Versionsgründen und zeigt ihn bei ganzen Archivmodulen vorrangig an. Abnahme dieser Korrektur offen, Version weiterhin 0.5.17.

Versionsarchivierung verlangt einen für betroffene Teilnehmende sichtbaren Grund. Meine Einweisungen zeigt bei eigener Historie bzw. früher öffentlicher Zuweisung einen Archivhinweis mit Originalgrund und möglicher aktueller Ersatzfassung. Markierungen und Übersichtshinweis ergänzen die Meldung; offene archivierte Durchläufe bleiben gesperrt. Kein automatischer Widerruf alter Nachweise oder Übernahme von Lesefortschritt, keine unnötige Wiederholungsaufforderung bei gültiger aktueller Fassung. Migration 0015 ergänzt nur den Grund, Altwerte leer/unbekannt. [Bedienung und lokale Bilder](Einweisungen.md). Reales Update und Nutzerabnahme offen.

## Erweiterung 0.5.16: Modulfilter und Suche

Modulverwaltung mit kombinierbaren Sprach-/Versions-/Statusfiltern sowie gemeinsamer Teiltextsuche über Titel und Code. Suche ohne Beachtung der Groß-/Kleinschreibung, Unicode-normalisiert und ohne Wildcard-Auswertung. Sortierung nach allen sechs Datenspalten in beiden Richtungen, Version numerisch und unbekannte Daten zuletzt. Auswahl in der URL, Trefferzählung, Leermeldung und Reset; reines GET ohne Datenänderung oder JavaScript-Pflicht. Schema bleibt 0014, keine neue Abhängigkeit. [Bedienung und aktuelle Bilder](Einweisungen.md). Reale Übernahme und Nutzerabnahme offen.

## Erweiterung 0.5.15: tabellarische Modulverwaltung

Module verwalten bleibt im Hauptmenü bei Meine Einweisungen aktiv. Tabelle mit Modulcode als fachlichem Schlüssel, Titel, Sprachkürzel, Version, letzter Änderung, Status und Bearbeiten; jede Sprach-/Versionsfassung erhält eine Zeile. Neues Modul erstellen öffnet ein eigenes Formular. Sprach-/Versionsanlage und Modularchivierung liegen im Editor. Änderungsdatum aus vorhandenen erfolgreichen Änderungsprotokollen, ohne Teilnehmerfortschritt; Veröffentlichungsdatum als Ersatz, sonst —. Bestehende IDs und Nachweise bleiben erhalten, Schema weiterhin 0014, keine neue Abhängigkeit. [Bedienung und aktuelle Bilder](Einweisungen.md). Reale Übernahme und Nutzerabnahme offen.

## Erweiterung 0.5.14: Footer-Linkblöcke

Frei konfigurierbare Links bilden einen eigenen Block. Impressum, Datenschutz und Hilfe stehen als zweiter Block ganz rechts; mobil folgen die Blöcke untereinander. Alle Footer-Links ohne Unterstreichung, Hover-Farbe und Tastaturfokus erhalten. Konfiguration, Öffnungsarten und Sprachwahl bleiben erhalten; Schema unverändert 0014. 21 bestehende Fachprüfungen und lokale Browserprüfung bei 1440/1024/768/390/320 px erfolgreich. [Bedienung und aktuelle Bilder](Webpage-und-Rechtstexte.md). Reale Übernahme und Nutzerabnahme offen.

## Erweiterung 0.5.13: kurze Einstiegshilfe und Ablaufhilfen

Nutzer beauftragt eine kurze Hilfe auf der Startseite nach erster Anmeldung, später dauerhaft über den Footer erreichbar. Haupthilfe knapp, weitere Abläufe separat. Englische Quelltexte zuerst, deutsche Übersetzung über die vorhandene persistente Sprachwahl. Vier gemeinsame Kurzschritte auf Übersicht und Haupthilfe: Profil/Sprache, Einweisungen, weitere Abschlussbedingungen/Nachweise und Kontakt. Drei eigene Hilfeseiten für Profil/Sprache, Einweisungen und Nachrichten.

Einstiegskarte bis zum ausdrücklichen Weiter zur Übersicht anzeigen, dann dauerhaft pro Konto ausblenden; Hilfe im Footer bleibt. Bestehende Konten sehen die Karte ebenfalls beim nächsten Übersichtsaufruf nach dem Update. Vorhandene Anmelde-Weiterleitungen, Kontofreigabe und Pflichtpasswortwechsel erhalten. Öffentliche Hilfe und Einrichtungshinweise ohne Freigabe privater Funktionen; keine Hilferouten im Terminal. Migration 0014 ergänzt nur optionale Ausblendpräferenz mit CSRF, atomarem Audit und Kaskadenlöschung. Keine neue Abhängigkeit. [Bedienung und Nachweise](Hilfe-und-Erste-Schritte.md). Reale Übernahme und Benutzerabnahme offen.

## Erweiterung 0.5.12: Einweisungen als Galerie-Dialog

Nutzer wählt ausdrücklich den Galerie-Dialog innerhalb der Website und Version 0.5.12. Große eingepasste Einweisungsseiten mit dauerhaft sichtbarer Navigation, Seitenzähler, Zoom und Schließen per ×/Esc. Pfeiltasten zum Blättern; Tastaturfokus im Dialog halten und danach zurückgeben. Übersicht nach Leseschritten aktualisieren, ausdrücklich verbleibende Namens-/Hakenbestätigung fokussieren und selbst eingegebene Formulardaten beim erneuten Ansehen erhalten. Auf Mobilgeräten fast bildschirmfüllend; keine Website-Menüs oder Footer innerhalb der Galerie.

Bisherige eigene Seiten-/Asset-Routen und Fortschrittsregeln wiederverwenden. GET markiert nichts gelesen, POST bleibt CSRF-geschützt, geordnet und idempotent. Galerieende bestätigt keine Gesamtlektüre und erzeugt keinen vorzeitigen Nachweis. Sitzungs-/Rechteentzug, Audit-Rollback, Offline-Wiederholung und verspätete Antworten berücksichtigen. Ohne JavaScript native Seitenlinks als Rückfall erhalten. Schema unverändert 0013, keine neue Abhängigkeit oder Iframe-Ausnahme. [Bedienung und Bilder](Einweisungen.md). Reale Übernahme und Benutzerabnahme offen.

## Erweiterung 0.5.11: Einweisungen vor- und zurückblättern

Nutzer bestätigt Profillink und Avatar-Anzeige in Chat/Profil, ohne neue genaue Betriebsrevision, und beauftragt Version 0.5.11: Zurückblättern in Einweisungen und passendere Benennung statt PDF. Navigation im Einweisungsleser oben und unten mit Vorherige Seite, Position und zulässiger Vorwärtsaktion. Bereits freigeschaltete Seiten per GET öffnen, vorhandene Fortschritte und Zeitstempel erhalten. Neue Leseschritte weiter ausdrücklich per CSRF-geschütztem POST; Bestätigung mit Namen/Haken und weitere Abschlussbedingungen erhalten. Abgeschlossene Fassungen unverändert erneut ansehen, pausierte/archivierte Fassungen nicht fortschreiben. Ältere Textseiten behalten ihren bisherigen Leseschritt.

Oberflächentexte und zugängliche Beschriftungen als Einweisung formulieren, PDF nur als Dateiformat. Keine Änderung gespeicherter Inhalte, Originaldateien oder Schema 0013. [Bedienung und neue synthetische Bilder](Einweisungen.md). Reale Übernahme und Benutzerabnahme der neuen Navigation offen.

## Erweiterung 0.5.10: Markdown-Rechtstexte und Footer-Konfiguration

Impressum und Datenschutz über eigene Markdown-Felder pflegen, ungespeichert voransehen und als öffentliche interne Seiten anzeigen. Fünf zusätzliche Footer-Links mit frei eingegebenem Titel, URL und Öffnungswunsch gleiches Fenster/neuer Tab/neues Fenster. Tatsächliche Browserdarstellung kann abweichen; geschütztes neues Fenster anfordern und bei blockiertem Popup normalen neuen Link beibehalten. Eigene Titel/Inhalte nicht übersetzen. Bisherige URLs verlustfrei weiterverwenden, interne Markdown-Seite hat Vorrang vor altem externem Rechtstextlink.

Änderungen ausschließlich mit festem System-Admin-Recht, CSRF, Revisionsprüfung und atomarem Audit ohne Volltexte. Private Vorschau ohne Speicherung, öffentliche Seiten auch bei Pflichtpasswortwechsel zugänglich. Markdown ohne ausgeführtes HTML, problematische Linkprotokolle abweisen. Limits, UTF-8, Rendering, Altformat, gleichzeitige Bearbeitung und Browser prüfen. Schema bleibt 0013, neue Hash-gesperrte Markdown-Abhängigkeiten; keine reale Installation oder Betriebsinhalte ändern. [Bedienung und Nachweise](Webpage-und-Rechtstexte.md).

## Erweiterung 0.5.9: optionale Avatare und Postanschrift

Nutzer beauftragt nach der Planung das optionale Profilbild einschließlich Initialen-Ersatz sowie eine Postanschrift im eigenen Profil und ordnet die Erweiterung ausdrücklich Version 0.5.9 zu. Upload mit lokaler Vorschau, Austausch und Löschen; PNG/JPEG/WebP bis 4 MiB/16 Megapixel, keine Animationen. Normalisiertes 256×256-PNG ohne Quellmetadaten in privater Datenbanktabelle. Bilddarstellung in Profil, Chatliste/-kopf, Nutzerauswahl und bei tatsächlichen Nachrichtenautoren. Ohne Bild Initialen aus Vor- und Nachname; gemeinsamer MakerLab-Gesprächspartner bleibt ML. Eigene oder bestehende Konto-/Chatverlaufsrechte bei jedem Bildabruf prüfen; keine öffentlich abrufbaren Nutzerbilder.

Optionale Anschrift mit Straße/Hausnummer, Zusatz, Text-Postleitzahl, Ort und Land unabhängig speichern/entfernen. Eigener Schreibzugriff, vorhandene Team-Kontoleserechte zur schreibgeschützten Ansicht; keine Anschrift im Chat. Migration 0013 ergänzt zwei Tabellen ohne Veränderung bestehender Datensätze. Audit ohne Bilder/Adressinhalte, transaktionaler Rollback und reguläres Mitlöschen bei erlaubter Kontolöschung. Erreichbarkeitsstatus bleibt ein möglicher späterer Schritt. [Bedienung und Nachweise](Konten-und-Anmeldung.md).

## Ergänzung 0.5.8: Navigation und Website-Links

Eigener Anmeldename in der Titelzeile als Profillink, ohne „Angemeldet als“ und separaten Profil-Menüpunkt. Hauptmenü mit sichtbaren Texten, passenden SVG-Icons, aktuellem Bereich, Tastaturfokus und mobilen Umbrüchen. Zusätzlichen Chat-Ungelesenhinweis erhalten. System-Admin pflegt unter Einstellungen → Webpage drei vollständige URLs: MakerLab-Homepage, Impressum und Datenschutz. Persistente öffentliche Footer-Links, leere Werte ausblenden; vorhandene externe Rechtstexte verlinken. Servervalidierung, CSRF, feste Systemrechte und atomarer Audit. Schema bleibt 0012. [Bedienung und synthetische Bilder](Konten-und-Anmeldung.md).

## Ergänzung 0.5.7: Admin-Passwortreset

Berechtigte Admins können unter Konto öffnen ein neues Startpasswort für fremde Konten setzen, nach Bestätigung mit ihrem eigenen Adminpasswort. Eigenes Recht accounts.reset_password und bestehende Kontolesescope-/geschützte System-Admin-Grenzen; kein administrativer Selbstreset. Zwei Passworteingaben mit 12–256 Zeichen und Pflicht zum eigenen anderen Passwort beim nächsten Login. Vorhandene Portal-/Terminalsitzungen und ungenutzte Kontolinks werden atomar mit dem Audit widerrufen. Kein Mailtransport erforderlich und keine automatische Änderung von Freigabe, Rolle oder Mailbestätigung. Keine Passwortwerte/Hashes in Oberflächenausgaben, Audit oder Mail; veraltete Resetformulare abweisen. Schema bleibt 0012. [Bedienung mit synthetischen Bildern](Konten-und-Anmeldung.md).

## Ergänzung 0.5.5: Kontoaktion und Chatlöschung

Kontoaktionen bieten Chat öffnen mit vorhandenen Team-/Initiierungsrechten und Kontolesescope; ohne bisherigen Verlauf nur Formular vorbereiten. Nutzer bestätigt ausdrücklich die Löschung des gesamten Chatverlaufs für beide Seiten nach Bestätigung. Eigene zugängliche Chats durch Nutzer löschbar, fremde Teamverläufe mit zusätzlichem Matrixrecht chat.delete_team. Nachrichten, Quittungen, frühere Gesprächsbetreffe/-kontexte und zugehörige Chat-Mailaufträge/Outbox tatsächlich entfernen; Metadaten-Audit ohne Texte erhalten. Bei neuem Nachrichteneingang nach Vorschau erneut entscheiden. Schema 0012 schützt über Kontorevision, neue Gesprächs-ID-Vergabe und gebundene Lesetickets vor Wiederherstellung durch alte Formulare/Links. Geöffnete Ansichten beim nächsten erfolgreichen Abgleich leeren, neue Chats erlauben. Vorhandene Backups/Offlinekopien und bereits abgegebene Mailhinweise bleiben eine gesonderte betriebliche Aufgabe; keine allgemeine Datenschutzfreigabe daraus ableiten. [Bedienung und Nachweise](Chat-und-Nachrichten.md).

## Ergänzung 0.5.4: Oberflächensprache

Englisch als Standard und Deutsch als zusätzliche Oberflächensprache. Ein aktives Konto kann seine Auswahl in den eigenen Profileinstellungen dauerhaft speichern; sie gilt über Abmeldung, Appneustart und weitere Sitzungen hinweg. Keine serverweite Sprachänderung oder automatische Browserauswahl. Konto-, Einweisungs-, Zertifikats-, Anwesenheits-, Chat- und Verwaltungsoberflächen einschließlich dynamischer Meldungen werden explizit übersetzt. Namen, Nutzereingaben, PDFs und die getrennte Inhaltssprachwahl der Einweisungen bleiben unverändert. Terminal, E-Mails und Betriebs-/Konsolenausgaben folgen getrennt. Schema 0011, atomare Änderung mit CSRF und Audit; siehe [Sprachen und Prüfplan](Sprachen.md).

## Ergänzung 0.5.3: Titelzeile und Nachrichtenhinweis

Rechts in der gemeinsamen Titelzeile von öffentlicher Homepage und Kontoseiten steht Log in; nach Anmeldung stehen dort eigener Name, E-Mail und Sign out. Die Kontodaten entfallen im Hauptmenü. Der Slogan „Safety. Skills. Making.“ steht als Text unter MakerLab Pass, auch mobil. Ungelesene Chatnachrichten erhalten beim Menüpunkt Messages zusätzlich zum Zähler ein kleines Sprechblasensymbol mit zugänglicher Textbeschreibung; Polling und Lesebestätigung führen es nach. Bestehende Konto-, Sitzungs- und Chatrechte bleiben maßgeblich. Kein neues Bildasset und keine Migration; Schema 0010. Lokale Prüfungen dokumentiert, reale Abnahme offen.

## Korrektur 0.5.2: gemeinsamer System-Chat

Die jüngere Nutzerentscheidung ersetzt persönliche Kontaktgespräche durch einen persistenten Nutzer/System-Chat. Nutzer schreiben an MakerLab; berechtigte Admins/Mitarbeitende und optional Hiwis können den gemeinsamen Verlauf bearbeiten oder zuerst schreiben. Team links/blau, Nutzer rechts/grün, tatsächlicher Absender sichtbar. Kein Betreff und keine Kontextauswahl für neue Nachrichten. Alte Gespräche werden mit Schema 0010 je Nutzer zusammengeführt und samt Texten, Autoren, Lesestand und Links erhalten. Die Teamseite teilt ihren Lesestatus. [Chat und Nachrichten](Chat-und-Nachrichten.md) erläutert Bedienung, neue Bilder und Prüfstand. 60 Minuten Startwert bleiben, Infomails aus und echter Mailtest später.

## Frühere Chatumsetzung 0.5.1, ersetzt durch 0.5.2

Das erfolgreiche Update auf **0.5.0** wurde vom Nutzer bestätigt; 0.5.1 ist lokal umgesetzt. Chat mit ausgewählten Kontakten, Betreff und optionalem berechtigtem Einweisungs-/Zertifikatskontext, genau zwei Mitgliedern, eigenem Postfach und Textnachrichten in beiden Richtungen. Lesestatus wird explizit nur für sichtbare eingehende Nachrichten in fokussierter Ansicht bestätigt. Hintergrundabrufe markieren nichts gelesen und verlängern keine Sitzung. Keine allgemeine Einsicht fremder Chats durch Adminrollen, keine Chat-Routen am Terminal.

Die Auswahl der Ansprechpersonen und 60 Minuten als änderbarer Startwert sind bestätigt; Infomails zunächst aus. Optionale Hinweise verwenden bestehenden verschlüsselten Outbox-/SMTP-Versand, bündeln je ungelesener Phase und prüfen Lesestatus sowie aktuelle Rechte vor jedem Versuch neu. Keine Gesprächstexte/-betreffe in Audit oder Mails. Migration 0009 und Datenhaltung stehen in [Datenbank](Datenbank.md); [Chat und Nachrichten](Chat-und-Nachrichten.md) dokumentiert Bedienung, synthetische Bilder und lokale Prüfungen. Reales Update auf 0.5.1, SMTP-Zustellung und Aufbewahrungs-/Löschkonzept bleiben offen. Nächster Meilenstein 0.6.0.

## Umgesetzter Meilenstein 0.5.0

Nutzer bestätigt den Ablauf: Nach Scan ausdrücklich Kommen oder Gehen wählen, zunächst Web-Schaltflächen und vorbereitete Tasteranbindung. Mitarbeiterkarte plus vorhandenes Passwort; erlaubte Praxis- und PDF-Zertifikatsbestätigungen am beschränkten Terminal. Karte allein öffnet keine Verwaltung. Logo im Ruhezustand, keine öffentliche Personenliste, keine Tür-/Maschinensteuerung.

Lokal umgesetzt sind Kartenverwaltung, Stations-/Client-Zertifikatsregistry, separate Terminalanwendung mit mTLS-Vertrauensgrenze und eigener Sitzung, Schutz des Arbeitsplatzbereichs auch bei fehlendem Terminalzertifikat, eindeutige Anwesenheitsbuchungen, private Besuchs-/Auslastungsansicht und begründete Korrekturen. Schema 0008 erhält vorherige Daten. [NFC und Anwesenheit](NFC-und-Anwesenheit.md) dokumentiert Bedienung, synthetische Bilder, echte lokale TLS-Tests und die noch offene LXC-/NGINX-/Readerabnahme. Konkrete Hardware, tatsächliche HTTPS-/Netzparameter und organisatorische Regeln bleiben vor echtem Pilotbetrieb festzulegen. E-Mail-Abnahme weiterhin auf später verschoben.

## Umgesetzter Meilenstein 0.4.0

SMTP-Backend mit Testmail/Aktivierung, verschlüsselte Secrets und Outbox, globale und modulbezogene Ablaufmails, externe PDF-Zertifikate mit Prüfung und separater Praxis, Löschung/Widerruf, Tätigkeitsregeln und Ablaufübersichten sind lokal implementiert. Die [Bedienung mit Prüfplan](E-Mail-und-Zertifikate.md) trennt lokale Tests von noch offener LXC-/SMTP-Abnahme. Neue Rechte verwenden die zentrale Matrix; Schema 0007 erhält bestehende Trainingsdaten. NFC-/Stationszugang, Chat und Anwesenheit folgen weiterhin der Roadmap. Es werden keine fachlichen Inhalte oder Sicherheitsregeln ohne Entscheidung der Hochschule angelegt.

Der Nutzer bestätigt am 4. Dezember eine erfolgreiche Neuinstallation von **0.3.4** auf einem neuen LXC. Genaue Revision und Adresse wurden nicht neu übermittelt. Die Adminanleitung wurde unmittelbar in den Bereich nach der Installation aufgenommen. Diese Rückmeldung ist kein Nachweis für das erst danach entwickelte 0.4.0.

## Ziel und Pilotumfang

MakerLab Pass verbindet ein Teilnehmerportal, die Verwaltung von Sicherheitseinweisungen und eine NFC-Station. Teilnehmende bearbeiten Einweisungen selbstständig, reichen PDF-Zertifikate ein und sehen ihre Freigaben. Die Station zeigt beim Scan den aktuellen Einweisungs- und Nutzungsstatus. Die Türöffnung und die Entscheidung über den Gebäude- und Raumzutritt bleiben ausschließlich in der Hoheit der Hochschule. Eine elektrische Türöffnung oder Anbindung an die Türsteuerung ist kein Bestandteil des Projekts, auch nicht als spätere Erweiterung. Als mögliche spätere Erweiterung kommt die technische Freischaltung der Maschinennutzung infrage.

Für den Pilot sind eine Station, eine kleine Testgruppe sowie Grundunterweisung, FDM-3D-Druck und CO₂-Laser vorgesehen. Die bestehende FDM-Sicherheitseinweisung dient als mögliches Ausgangsmaterial. Die Hochschule legt je Einweisung Abschlussbedingungen, praktische Anteile und Wiederholungsfristen fest.

## Registrierung, Profil und Sitzung

- Teilnehmende registrieren sich selbst. Nach Nutzerentscheidung vom 3. Dezember 2026 pflegen Admins und System-Admins im Backend eine kommagetrennte Liste erlaubter Anmelde-E-Mail-Domains; initial ist `hs-pforzheim.de` bestätigt. Ein führendes `@` ist zulässig; Subdomains müssen separat eingetragen werden. Die leere Liste sperrt Selbstregistrierung. Der Server prüft die Domain bei Registrierung und E-Mail-Änderung. Die neue Adresse wird per Link bestätigt. Version 0.2.0 implementiert diese Abläufe lokal; Mailkonfiguration und LXC-Abnahme stehen noch aus, siehe [Konten und Anmeldung](Konten-und-Anmeldung.md).
- Selbst registrierte Konten erhalten die Rolle **Student / Participant**. Nach der E-Mail-Bestätigung kann ein Mitarbeiter, Admin oder System-Admin das Konto freischalten. Das Portal zeigt ausstehende Schritte an. Für das Portal ist kein NFC-Tag erforderlich.
- Nach Nutzeranforderung vom 3. Dezember 2026 können Admins und System-Admins Benutzer ab 0.2.1 auch ohne Mailfunktion anlegen: Anmeldeadresse, zweimaliges Startpasswort und wahlweise ausdrückliche sofortige Freischaltung. Ohne Sofortfreischaltung bleibt die Teamfreigabe erforderlich. Beim ersten Anmelden muss das Startpasswort geändert werden. Administrative Anlage und tatsächliche E-Mail-Bestätigung werden getrennt gespeichert; bei manueller Anlage entstehen keine Mailaufträge. Selbstregistrierung und Rollenvergabe behalten ihre bisherigen Regeln. Der neue Stand ist lokal geprüft; seine reale Abnahme ist noch offen.
- Das Profil umfasst Vorname, Nachname, E-Mail, Geburtsdatum, Telefonnummer für Rückrufe, Personengruppe, Fakultät / Organisation und gegebenenfalls Studiengang. Geburtsdatum als Datum und Telefonnummer als Text speichern. Personengruppen sind Studierende, Mitarbeitende und Externe. Die Systemrolle wird separat verwaltet.
- **Fakultät / Organisation** ist ein Pflichtfeld aus einer gepflegten Liste. Bei Neuanlage gilt **Fakultät für Technik** als konfigurierbare Vorauswahl. Beim Bearbeiten erscheint die gespeicherte Zuordnung.
- Bei Auswahl einer Fakultät zeigt die Studiengangsliste deren aktive Studiengänge. Die Auswahl ist für Studierende verpflichtend. Bei Organisationen entfällt das Feld. Ein Wechsel setzt einen unpassenden Studiengang zurück. Der Server validiert die Kombination. Deaktivierte Einträge bleiben bei bestehenden Zuordnungen lesbar.
- Der System-Admin kann die automatische Abmeldung und das Inaktivitätslimit einstellen, beispielsweise 30 Minuten. Der Server beendet abgelaufene Sitzungen. Gespeicherter Einweisungsfortschritt bleibt verfügbar.

## Rollen und Rechte

Ab 0.2.4 definiert eine ausschließlich vom System-Admin bearbeitbare Matrix unter Settings → Permissions die konfigurierbaren Rechte je Rolle. Die folgende Tabelle beschreibt die Startwerte. Unter anderem lassen sich Kontofreischaltung und andere Kontoaktionen rollenweise ein-/ausschalten; Datensatzgrenzen werden getrennt von Aktionsrechten geprüft. Geschützte Systemrechte bleiben beim System-Admin. Einweisungszuweisung, Praxisbestätigung und Modulverwaltung werden als getrennte vorbereitete Rechte angeboten, bis die Fachfunktionen implementiert sind. Alle tatsächlichen Endpunkte müssen die zentrale Matrix serverseitig berücksichtigen; jede Änderung wird atomar protokolliert und wirkt ab der nächsten Anfrage.

| Rolle | Rechte |
|---|---|
| System Admin | Vollzugriff einschließlich Systemeinstellungen, Rollen und geschützter Konten; Chat-Inhalte gemäß Gesprächsberechtigung |
| Admin | Rechte von Staff sowie Benutzer und Einweisungen anlegen, bearbeiten und löschen beziehungsweise archivieren; eigene Gespräche mit Teilnehmenden führen |
| Staff | Benutzer suchen, benötigte Daten einsehen, Teilnehmerkonten freischalten, digitale Module zuweisen, praktische Einweisungen bestätigen, Zertifikate prüfen, auslaufende Nachweise einsehen und eigene Gespräche mit Teilnehmenden führen |
| Hiwi / Studentische Hilfskraft | Nach Nutzerentscheidung nur Teilnehmerkonten suchen und ansehen; keine Freischaltung oder sonstige Verwaltung fremder Konten. Eigenes Profil und Passwort bleiben nutzbar. Weitere Fachmodulrechte sind damit nicht erteilt |
| Participant / Teilnehmerkonto | Registrieren, anmelden, eigenes Profil pflegen, freigeschaltete Module bearbeiten, eigene Nachweise einsehen, eigene Zertifikate hochladen oder löschen sowie Mitarbeitende/Admins anschreiben und in eigenen Gesprächen antworten |

Der Server prüft Rolle und Datensatzberechtigung bei jeder geschützten Aktion. Rollenvergabe und Änderungen an System-Admin-Konten sind System-Admins vorbehalten. Kontostatus, NFC-Zuordnungen und Nachweise sind Verwaltungsdaten. Freischaltungen, Praxisbestätigungen, Zertifikatsprüfung und Widerruf werden mit Zeitpunkt und ausführender Person dokumentiert. Einweisungen mit Nachweisen werden archiviert. Die Behandlung weiterhin benötigter Nachweise beim Löschen eines Benutzerkontos ist vor dem Produktivbetrieb festzulegen.

Am Türterminal gelten zusätzlich die weiter unten beschriebenen Terminalrechte. Auch Admins und System-Admins erhalten dort ausschließlich Benutzersuche, Zertifikatsansicht und Zertifikatsbestätigung. Weitergehende Rollenrechte sind nur über den gesonderten Verwaltungszugang am Arbeitsplatz-PC verfügbar.

Die Accounts-Liste erhält in Version 0.2.2 eine kombinierte Vorauswahl für Personengruppe, bei Studierenden zusätzlich Studiengang, Fakultät/Organisation sowie Kontostatus und ab 0.2.3 zusätzlich die davon unabhängige Rolle einschließlich gesperrter und nicht gesperrter Konten. Diese Filter gelten gemeinsam mit der Textsuche vor der Ausgabe der maximal 100 Treffer. Die Auswahl wird in der URL erhalten; Rücksetzen zeigt wieder alle für die Rolle zulässigen Konten. Inaktive Stammdaten bleiben für bestehende Zuordnungen filterbar. Staff-/Admin-Schutzregeln gelten auch bei direkten Filteraufrufen. Lokale Implementierung und Prüfung sind erfolgt; Nutzerabnahme der neuen Filter bleibt offen.

## Logging von Systemaktionen

Das System führt ein serverseitiges Audit-Log für fachliche Änderungen und sicherheitsrelevante Kontoaktionen. Pro Ereignis werden Zeitpunkt in UTC, ausführendes Konto beziehungsweise Systemprozess, Aktion, betroffener Datensatz, Ergebnis und eine Vorgangskennung gespeichert. Bei Änderungen werden gezielt freigegebene alte und neue Werte erfasst, etwa beim Rollenwechsel. Fehler und verweigerte Aktionen erhalten einen bereinigten Fehlercode. Personenbezogene Angaben werden auf das für die Nachvollziehbarkeit nötige Maß begrenzt.

Mindestens folgende Vorgänge sind zu protokollieren:

- Benutzer registrieren, administrativ anlegen, bearbeiten, freischalten, sperren und löschen; E-Mail bestätigen oder ändern.
- Passwort-Reset anfordern und abschließen sowie Passwort ändern; erfolgreiche und fehlgeschlagene Anmeldungen und sicherheitsrelevante Sitzungsbeendigungen.
- Rollen zuweisen oder wechseln, einschließlich alter und neuer Rolle.
- Einweisungen und Inhaltsversionen anlegen, bearbeiten, veröffentlichen und archivieren beziehungsweise löschen, soweit zulässig; Module zuweisen, Abschlüsse und Praxis bestätigen sowie Nachweise widerrufen.
- Zertifikate hochladen, anerkennen, ablehnen und löschen, einschließlich damit verbundener Nachweiswiderrufe.
- NFC-Tags zuordnen oder sperren sowie Freigaberegeln, Stammdaten und Systemeinstellungen ändern.
- Gespräche anlegen, Nachrichten senden und aktiv als gelesen bestätigen sowie Chat-Infomails planen, verwerfen und versenden; dabei ausschließlich Metadaten protokollieren.

Erfolgreiche Datenänderung und zugehöriger Audit-Eintrag werden in derselben Datenbanktransaktion gespeichert. Kann der Eintrag nicht gespeichert werden, darf die Änderung nicht als erfolgreich abgeschlossen werden. Fehlgeschlagene oder verweigerte Aktionen werden nach einem Rollback separat protokolliert. Externe Schritte wie E-Mail-Versand und Dateilöschung erhalten bei Bedarf eigene Ergebnisereignisse und werden über die Vorgangskennung zugeordnet.

Passwörter, Passwort-Hashes, Reset- und Bestätigungs-Tokens, Sitzungsgeheimnisse und PDF-Inhalte dürfen nicht im Audit-Log stehen. Gelöschte Konten oder Zertifikate dürfen keine kaskadierende Löschung des Protokolls auslösen. Aufbewahrung, Anonymisierung und Bereinigung werden vor dem Produktivbetrieb festgelegt.

Eine geschützte Verwaltungsansicht bietet Filter für Zeitraum, Aktion, ausführendes Konto, betroffenen Datensatz und Ergebnis. System-Admins dürfen das gesamte Protokoll lesen. Admins dürfen es innerhalb ihrer Verwaltungsrechte einsehen; geschützte System-Admin-Konten bleiben ausgenommen. Staff und Teilnehmende erhalten keinen allgemeinen Protokollzugriff. Über die Anwendung können Protokolleinträge weder bearbeitet noch gelöscht werden. Eine Historie sämtlicher NFC-Scans ist davon unabhängig und bleibt eine offene Entscheidung.

## Digitale und praktische Einweisungen

Stand 0.3.1: Der digitale Ablauf verwendet vorhandene PDF-Einweisungen mit seitenweiser Onlineanzeige und ausdrücklicher Namens-/Hakenbestätigung am Schluss. Der Textseiten-Editor ist durch einen PDF-Upload mit Vorschau ersetzt; Single-Choice-Fragen bleiben optional. Gültigkeitsdauer, Bestehensgrenze, persönliche Einweisung und zusätzliche Team-Bestätigung sind je unveränderlicher veröffentlichter Version konfigurierbar. **Settings → Training defaults** belegt neue Entwürfe vor. Bedienung und Grenzen stehen unter [Einweisungen](Einweisungen.md); fachliche Pilotinhalte und Nutzerabnahme sind offen. Persönliche PDF-Zertifikate und Gerätefreigaberegeln folgen später.

1. Teilnehmende wählen unter **My Training** ein veröffentlichtes Modul und starten es selbst. Eine Teamzuweisung ist optional; eine ausdrückliche Zugriffspause verhindert Bearbeitung und erneuten Selbststart.
2. Das Portal zeigt die PDF-Seiten direkt auf der Webseite mit Vor-/Zurück und Zoom. Der Server speichert den Bearbeitungsfortschritt je Teilnahme; bereits veröffentlichte Text-/Bildversionen bleiben lesbar.
3. Nach allen PDF-Seiten gibt die Person ihren vollständigen Profilnamen in ein leeres Formularfeld ein, setzt den Bestätigungshaken und bestätigt die Lektüre. Name, Zeitpunkt und konkrete Version werden gespeichert.
4. Je nach Modul folgen Verständnisfragen, eine persönliche Einweisung oder eine weitere Bestätigung durch das Team. Eine noch erforderliche persönliche Einweisung steht ausdrücklich im Katalog und Bearbeitungsstatus. Eine Ansprechperson und ein Weg für Rückfragen stehen beim Modul.
5. Sind alle Voraussetzungen erfüllt, entsteht ein anerkannter Nachweis mit Abschlussdatum und Ablaufdatum. Die Frist beginnt mit dem anerkannten Abschluss. Das Team kann auch bereits absolvierte Präsenzeinweisungen erfassen.
6. Jede Wiederholung erzeugt einen eigenen Nachweis. Frühere Abschlüsse bleiben nachvollziehbar. Bei sicherheitsrelevanten Änderungen kann das Team eine frühere Wiederholung verlangen.

## PDF-Zertifikate, etwa aus SAM

Ein Admin legt je Einweisung fest, ob externe Zertifikate zulässig sind und welche weiteren Schritte erforderlich bleiben. Teilnehmende laden das PDF bei der betreffenden Einweisung hoch. Das Portal zeigt **Pending review**. Berechtigte Mitarbeitende können das PDF geschützt einsehen, anerkennen oder begründet ablehnen. Bei Anerkennung erfassen sie Abschlussdatum und Ablaufdatum. Zusätzliche Praxis wird separat bestätigt.

Vor dem Löschen zeigt das Portal, welche Freigaben dadurch entfallen. Beim Löschen endet der Dateizugriff und der verknüpfte Nachweis wird im selben fachlichen Vorgang widerrufen. Beim nächsten Scan wird die Freigabe neu berechnet. Ein anderer gültiger Nachweis für dieselbe Einweisung kann die Freigabe weiterhin tragen. Der Prüfverlauf dokumentiert den Widerruf.

## Tätigkeiten, Freigaben und Ablaufanzeige

| Tätigkeit | Beispiel für nötige Nachweise | Anzeige |
|---|---|---|
| Grundunterweisung für das MakerLab nachweisen | Grundunterweisung | Grundunterweisung gültig |
| FDM-Drucker bedienen | Grundunterweisung und FDM-Einweisung | Selbstständig freigegeben |
| CO₂-Laser bedienen | Grundunterweisung und Laser-Einweisung | Nur unter Aufsicht |

Geräte oder Gerätegruppen können mehrere Tätigkeiten haben, etwa Bedienen und Einrichten. Alle je Tätigkeit erforderlichen Einweisungen müssen gültig sein. Der Server berücksichtigt den Personenstatus bei der Berechnung. Die Anzeige eines gültigen Nachweises oder einer Nutzungsfreigabe erteilt keine Zutrittsberechtigung und löst keine Türöffnung aus.

- **Teilnehmerportal:** Eigene bald auslaufende Einweisungen mit Datum, verbleibenden Tagen und direktem Einstieg zur Wiederholung beziehungsweise Hinweis auf erforderliche Praxis.
- **Verwaltung:** Betroffene Personen und Einweisungen nach Ablaufdatum sortiert. Filter für Einweisung, Fakultät / Organisation und Studiengang. Abgelaufene Nachweise sind separat abrufbar.
- **NFC-Station:** Knapp vor Ablauf kann das Display bei noch gültiger Freigabe auf die Frist hinweisen. Nach Ablauf zeigt es die erforderliche Wiederholung an.
- **Frist:** Standardmäßig 30 Kalendertage, konfigurierbar. Der Server berechnet den Status aus dem Ablaufdatum. Ein bereits anerkannter gültiger Ersatznachweis bestimmt die weitere Gültigkeit.

## Automatische Ablaufbenachrichtigungen und E-Mail-Versand

Teilnehmende erhalten automatisch eine E-Mail, wenn ein anerkannter Nachweis beziehungsweise ein anerkanntes Zertifikat innerhalb einer einstellbaren Dauer abläuft und erneuert werden muss. Standard sind 30 Kalendertage Vorwarnzeit; der System-Admin kann global 1–365 Tage und optional weitere Stufen festlegen, beispielsweise 7 und 1 Tag vor Ablauf. Admins können im Rahmen ihrer Einweisungsrechte abweichende Fristen je Einweisung pflegen. Die Vorwarnung ändert nicht die Gültigkeitsdauer. Eine Verlängerung erfordert einen neuen anerkannten Nachweis beziehungsweise die vorgesehene Wiederholung oder Praxis.

Die Erinnerung berücksichtigt die tatsächlich verbleibende Freigabe je Person und Einweisungstyp. Ein anderer gültiger, länger laufender Nachweis verhindert eine verfrühte Verlängerungsaufforderung. Ungeprüfte oder abgelehnte PDFs lösen keine Ablaufmail aus. Ein gesonderter Hintergrundprozess prüft stündlich, legt fällige Nachrichten einmalig in einer dauerhaften Warteschlange ab und holt nach Ausfällen versäumte Prüfungen nach. Standardmäßig wird ab 08:00 Uhr in `Europe/Berlin` versendet; Uhrzeit und Zeitzone sind im Backend einstellbar. Nach längerer Unterbrechung wird nur die dringendste noch relevante Stufe nachgeholt. Bereits abgelaufene Nachweise erzeugen keine rückdatierte Vorwarnung.

Vor dem Versand wird erneut geprüft, ob der Nachweis inzwischen verlängert, widerrufen oder gelöscht wurde, die Person gesperrt ist oder sich die bestätigte E-Mail-Adresse geändert hat. Überholte Nachrichten werden verworfen. Je Person, Einweisung, maßgeblichem Ablaufdatum und Erinnerungsstufe erfolgt nur eine fachliche Einplanung; ein weiterer gültiger Abschluss mit neuem Ablaufdatum beginnt einen neuen Erinnerungszyklus. SMTP-Versand kann bei einem Verbindungsabbruch nach Annahme durch den Mailserver technisch zu einer erneuten Zustellung führen; eine feste Message-ID unterstützt die Zuordnung.

Die E-Mail enthält Einweisung, Ablaufdatum, verbleibende Tage, notwendige Schritte und einen Link zum Portal unter der konfigurierten HTTPS-Adresse. Für eigene Daten ist anschließend eine Anmeldung erforderlich. Keine PDF-Zertifikate oder weiteren Profildaten anhängen. Standardtexte sind englisch und später übersetzbar. Ein fehlgeschlagener Versand wird mit bereinigtem Grund angezeigt und begrenzt wiederholt; SMTP-Annahme bedeutet nicht bestätigte Zustellung beim Empfänger.

Der System-Admin konfiguriert im Backend SMTP-Host, Port, Transport (`STARTTLS` oder direktes TLS), Benutzername, Passwort beziehungsweise Zugangstoken, Absendername, Absenderadresse und optional Reply-To. TLS-Zertifikate werden geprüft. Zugangsdaten werden verschlüsselt gespeichert, nie wieder vollständig angezeigt und bleiben bei leerem Passwortfeld unverändert. Eine ausdrückliche Aktion kann sie ersetzen oder entfernen. Nach Prüfung der Eingaben ist eine Testmail an eine angegebene Adresse möglich. Versand ist standardmäßig deaktiviert und wird nach erfolgreicher Testmail bewusst aktiviert. Warteschlangenstatus, letzter Versuch und bereinigte Fehler bleiben für berechtigte Verwaltung sichtbar.

Änderungen an SMTP und Erinnerungsregeln, Testversand, Einplanung, Versand, Fehler und Verwerfen einer Erinnerung werden protokolliert. Geheimnisse, Mailinhalte und Reset-Links gehören nicht ins Audit-Log. Der Scheduler läuft unabhängig von den Web-Workern, damit mehrere Serverprozesse keine doppelten Erinnerungen erzeugen. Das konkrete Datenmodell steht in der [Datenbankdokumentation](Datenbank.md), Vorschlagswerte und Prozesse im [Betriebsleitfaden](Betrieb.md).

## Interner Chat und E-Mail-Hinweise auf ungelesene Nachrichten

Jedes eingeloggte, aktive und vollständig eingerichtete Nutzerkonto kann direkt an MakerLab schreiben. Ein persistenter Verlauf je Nutzer bleibt nach Abmeldung/Appneustart verfügbar. Die Systemseite ist ein gemeinsames Team-Postfach: berechtigte Admins, Mitarbeitende und optional über Matrix freigeschaltete Hiwis können dieselben Nutzerchats lesen, übernehmen, beantworten oder einen neuen Nutzer anschreiben. Vorhandene Konto-Leserechte begrenzen die jeweiligen Zielkonten. Normale Nutzer sehen ausschließlich ihren eigenen Verlauf; das Terminal enthält keine Chat-Routen.

Desktop mit Nutzerliste links und geöffnetem Chat rechts; mobil zwischen Liste und Chat wechseln. Teamnachrichten immer links mit blauer Schrift, Nutzernachrichten rechts mit grüner Schrift, unabhängig vom Betrachter. Tatsächliche Teamautoren, Datum/Uhrzeit und Status sind sichtbar. Kein Betreff, keine persönliche Ansprechpartnerwahl und keine Vorgangszuordnung für neue Nachrichten. Text bis 4000 Zeichen, keine Chat-Anhänge; externe PDFs bleiben im Zertifikatsbereich.

Sent bedeutet gespeichert. Read bestätigt die sichtbare Anzeige beim Nutzer; Read by team bestätigt die Anzeige durch mindestens eine berechtigte Teamperson. Die Teamseite verwendet eine gemeinsame Quittung, deren erste lesende Person gespeichert wird. Expliziter Request mit sitzungsgebundenem Ticket, aktuellem Zugriff und CSRF ist nötig; Vordergrund/Fokus und Sichtbarkeit innerhalb des scrollbaren Verlaufs werden im Browser geprüft. Liste, Hintergrund und Mail-Link allein markieren nichts gelesen. Eine Anzeigequittung belegt kein Verständnis oder eine fachliche Freigabe.

Optionale Mailhinweise starten mit 60 Minuten, änderbar 1–10080; zunächst aus. Die Auswahl der Team-Mailempfänger unter Settings → Chat begrenzt keinen Chat-Zugriff. Ohne Auswahl alle berechtigten Teammitglieder; Nutzer erhalten eigene Hinweise an bestätigte Adressen. Ein Hinweis je Empfänger und ungelesener Phase, Frist ab ältester noch ungelesener Nachricht; weitere Nachrichten verschieben sie nicht. Teamlektüre beendet gegebenenfalls alle ausstehenden Teamhinweise. Gemeinsame SMTP-/Outbox-Grundlage mit erneuter Rechte-/Adress-/Lesestatusprüfung vor jedem Versuch; generischer Hinweis und interner Login-Rücksprung, keine Gesprächsinhalte in Mail oder Audit.

Migration 0010 führt frühere persönliche Kontaktgespräche je Nutzer chronologisch zusammen, erhält IDs/Autoren/Lesezeiten und alte Links sowie Herkunftsdaten. Alte ausstehende Chatmails werden beendet und Infomails beim Modellwechsel ausgeschaltet. Tatsächliche Zustellung weiterhin später prüfen. Aufbewahrung/Archivierung/Löschung vor Pilot festlegen; keine automatische Löschung, einfache Kontolöschung bei Chat-/Autoren-/Leserhistorie blockiert.

## NFC-Check-in

Der Server läuft zentral unter Proxmox; an der Tür steht ein Kiosk beziehungsweise Terminal mit Bildschirm und NFC-Reader. Als bisheriger Hardwarevorschlag bleibt ein Raspberry Pi mit USB-NFC-Reader bestehen; das konkrete Terminalmodell ist noch offen. Ein lokaler Lesedienst übermittelt die UID an die Check-in-/Check-out-API, ein Browser zeigt die Terminaloberfläche im Kioskmodus. Die Station erhält eigene, auf Statusabfragen, die vorgesehenen Anwesenheitsbuchungen und das Anstoßen des Mitarbeiter-Anmeldeablaufs beschränkte Zugangsdaten. Stationszugangsdaten allein berechtigen zu keiner Benutzersuche oder Zertifikatsverwaltung.

### Anwesenheit mit Kommen- und Gehen-Zeit

Studierende melden sich beim Eintreten an und nach Beendigung ihrer Arbeiten beziehungsweise beim Verlassen ab. Je Besuch werden Person, Station, Ankunftszeit und Gehen-Zeit gespeichert; mehrere Besuche am selben Tag sind möglich. Die Anwesenheitsabmeldung ist eine eigene Aktion und wird nicht durch das Ende einer Browser- oder Mitarbeitersitzung ausgelöst. Die genaue Bedienung am NFC-Terminal wird vor der Umsetzung festgelegt; wiederholte Scans dürfen keine versehentlichen Statuswechsel oder doppelten Besuche erzeugen. Der Stationszugang wird um die dafür erforderlichen, begrenzten Anwesenheitsbuchungen erweitert.

Die Besuchsintervalle dienen zur Dokumentation der MakerLab-Auslastung: aktuelle Anwesenheit, Besuchszahlen, Aufenthaltsdauer und zeitlicher Verlauf. Berechtigte Mitarbeitende sollen personenbezogene Anwesenheitsnachweise für die Klärung eines möglichen Versicherungsfalls abrufen können. Eine Anerkennung durch einen Versicherer wird damit nicht zugesagt. Personenbezogene Listen und Auswertungen sind am öffentlichen Terminal nicht zugänglich.

Vergessene Abmeldungen bleiben als unvollständig markiert und werden in Auswertungen gesondert behandelt. Korrekturen und Nachträge durch berechtigte Mitarbeitende benötigen Begründung und Änderungsverlauf; eine tatsächliche Gehen-Zeit darf nicht aus einem Sitzungsablauf abgeleitet werden. Zweck, Zugriffsrechte, Aufbewahrung, Löschung sowie benötigte Auswertungen und Exporte werden vor dem Pilot mit echten Anwesenheitsdaten mit der Hochschule abgestimmt. Die Besuchsdokumentation ist ein eigener fachlicher Datenbestand neben dem Audit-Log; eine vollständige Historie sämtlicher NFC-Scans bleibt eine separate offene Entscheidung. Die Umsetzung ist in 0.5.0 vorgesehen.

### Optionaler Ausbau: Dashboard und Anwesenheitslevel für Studierende

Als noch nicht zur Umsetzung freigegebener Ausbau ist eine eigene Dashboard-Seite mit freiwilliger Anwesenheitsanzeige, Monats-Challenge und spielerischen Erfahrungsrängen vorgesehen. Ausschließlich Studierende werden angezeigt und gewertet; Mitarbeiterstunden bleiben ausgeschlossen. Die Behandlung von Doppelstatus und Statuswechseln ist noch festzulegen. Die reine Logoanzeige des NFC-Terminals im Ruhezustand bleibt bestehen.

Für aktuelle Anwesenheit, Monats-Challenge und öffentliche Ranganzeige sind getrennte, standardmäßig ausgeschaltete Freigaben im Profil vorgesehen; wahlweise mit Vorname oder Alias. Ohne Freigabe erfolgt keine individuelle Anzeige. Ein Alias wird nicht als vollständige Anonymisierung behandelt. Publikum, Datenschutzkonzept und Freigabetexte sind vor Einführung mit der Hochschule abzustimmen. Die geschützte Besuchsdokumentation bleibt davon getrennt.

Die Challenge wertet anrechenbare Stunden je Kalendermonat aus, während das Anwesenheitslevel aus der insgesamt anrechenbaren Zeit seit einem noch festzulegenden Startpunkt entsteht. Offene Besuche zählen nicht unbegrenzt weiter; Korrekturen wirken auf Monatswertung und Rang. Der Rang begründet weder Fachkompetenz noch Einweisungen, Maschinenfreigaben oder weitere Rechte. Vorschläge von Rookie bis Senior Maker, mögliche Stundenschwellen und offene Prüfungen stehen in der [Roadmap](Roadmap.md#entwurf-studierenden-dashboard-challenge-und-erfahrungsränge). Namen, Schwellen und Zielversion sind noch nicht beschlossen.

Die [Arbeitsanweisung für Codex](Arbeitsanweisung-Codex.md) konkretisiert diesen Ausbau einschließlich serverseitiger Freigabeprüfung, Datenbedarf, Berechnung und Abnahmekriterien. Sie enthält außerdem die Schritte für den frühen LXC-Betrieb und die optionale Anbindung eines echten USB-NFC-Readers an den Kiosk-Testcontainer. Bestätigte Anforderungen und noch offene Entscheidungen werden dort getrennt geführt.

### Anzeige und eingeschränkter Mitarbeiterzugang

| Zustand | Anzeige und erlaubte Funktionen |
|---|---|
| Ruhezustand | Ausschließlich das MakerLab-Pass-Logo; kein öffentliches Dashboard und keine allgemeine Navigation |
| Teilnehmer-NFC erkannt | Übersicht, welche Zertifikate beziehungsweise Einweisungen gültig sind; abgelaufene oder fehlende erforderliche Nachweise sind erkennbar |
| Mitarbeiter-NFC erkannt | Optionaler Einstieg zur Anmeldung am eingeschränkten Mitarbeiter-Dashboard; der Scan öffnet keine Verwaltung automatisch |
| Mitarbeitende angemeldet | Benutzer suchen, Zertifikate anzeigen und Zertifikate im Rahmen der eigenen fachlichen Berechtigung bestätigen |
| Abmeldung oder Inaktivität | Sitzung serverseitig beenden, angezeigte Personendaten entfernen und zur reinen Logoanzeige zurückkehren |

Alle übrigen Funktionen bleiben am Terminal gesperrt, insbesondere Benutzeranlage und Profilbearbeitung, Kontofreischaltung, Rollenverwaltung, NFC-Zuordnung, Modulverwaltung, Chat, Audit-Ansicht und Systemeinstellungen. Ob eine Zertifikatsbestätigung eine PDF-Anerkennung oder auch einen anderen Nachweistyp umfasst, wird vor der Umsetzung fachlich konkretisiert; daraus entstehen keine zusätzlichen Terminalfunktionen.

Die vollständige rollenabhängige Verwaltung wird über einen zweiten, gesonderten Admin-Link am normalen Arbeitsplatz-PC angeboten. Vorgesehene Routen sind beispielsweise `/terminal` und `/admin`; die endgültigen URLs sind noch offen. Ein anderer Link oder ausgeblendete Schaltflächen bilden keine Berechtigungsgrenze. Der Server prüft bei jedem Terminalaufruf Rolle, Datensatzrecht, Stationsbindung und den eingeschränkten Sitzungskontext. Auch ein direkter Aufruf einer anderen Verwaltungsroute oder API darf diese Beschränkung nicht umgehen. Der Terminalbetrieb erhält keinen allgemeinen Admin-Login und übernimmt keine vollständige Arbeitsplatz-Sitzung. Die technische Durchsetzung dieser Zugangstrennung ist vor der Implementierung festzulegen.

Für die Erkennung des Terminalgeräts ist ein eigenes Client-Zertifikat je Station mit mTLS verbindlich festgelegt. Eine feste IP bleibt optional für ergänzende Netzregeln; sie ersetzt das Zertifikat nicht. Das Zertifikat wird beim TLS-Verbindungsaufbau geprüft. Jede Anwendungssitzung und jeder geschützte Aufruf müssen zusätzlich zur aktiven Station und deren aktuellem Freigabestatus passen. Die Geräteerkennung ersetzt die Mitarbeiteranmeldung nicht. Ein fehlendes Zertifikat darf weder einen Wechsel zum Arbeitsplatz-Kontext noch den Zugriff auf dessen vollständige Verwaltung ermöglichen. Festlegung, Proxy-Vertrauensgrenze und Nachtests stehen unter [Installation und Betrieb](Betrieb.md).

Die konkrete Anmeldemethode nach einem Mitarbeiter-Scan ist offen. Als Vorschlag dient eine zusätzliche persönliche Anmeldung nach dem Scan; die NFC-Erkennung allein ist noch nicht als ausreichende Authentifizierung festgelegt. Anzeigedauer nach einem Teilnehmer-Scan, Inaktivitätslimit für Mitarbeitende und das Verhalten bei weiteren Scans während einer Mitarbeitersitzung sind ebenfalls noch festzulegen. Ein weiterer Scan darf weder die angemeldete Person wechseln noch eine Bestätigung ohne ausdrückliche Aktion auslösen. Zertifikatsbestätigungen werden mit dem angemeldeten Mitarbeiterkonto, Stationsbezug und Zeitpunkt im Audit-Log erfasst.

Das Team liest die werkseitige UID bei der Ausgabe aus und ordnet sie der Person zu. Der Sticker muss für den Check-in nicht beschrieben werden. Die Datenbank speichert die UID einheitlich in Großbuchstaben ohne Trennzeichen, etwa `04A37B2C916E80`. Kompatible Tags können unterschiedliche UID-Längen haben. Eine Person darf mehrere Tags besitzen. Jede UID ist eindeutig zugeordnet und einzeln sperrbar. Eine allgemeine Portal-URL auf dem Sticker ist optional.

Geplant ist ein 3D-gedruckter Schlüsselanhänger mit eingelegtem NFC-Tag. Für den Prototyp eignet sich eine Tasche mit separatem Deckel. Als Reader-Option bleibt der ACS ACR1252U (USB-NFC, 13,56 MHz, PC/SC/CCID) dokumentiert. Der Nutzer hat NTAG215-Tags unter der Amazon-ASIN `B0CSW9R7P7` verlinkt; beide nachgereichten langen Links bezeichnen dasselbe Produkt. NTAG215 bietet 504 Byte Nutzspeicher und eine werkseitige 7-Byte-UID. Die konkrete Bauform und Abmessungen des angebotenen Tags sind noch nicht verifiziert. Reader-/Tag-Beschreibungen, Herstellerquellen, sämtliche ursprünglichen Produktlinks und die offenen Zuordnungen stehen in der [Hardwareliste mit Prüfplan](Betrieb.md#hardware-nfc-reader-und-tags). Die Kombination aus geliefertem Reader, Tags, Terminal, Deckel und Schlüsselring ist praktisch zu testen.

Zusätzlich sind die vom Nutzer verlinkten Aluminiumkarten zur Laserbeschriftung unter Amazon-ASIN `B0HGPYQF99` als möglicher Träger aufgenommen. Diese Beschreibung stammt aus der übermittelten URL; eine integrierte NFC-Funktion sowie die konkreten Material- und Maßangaben sind noch nicht belegt. Ein Aufbau mit separatem Tag auf Metall benötigt eine eigene Kompatibilitätsprüfung einschließlich geeigneter Metallentkopplung. Der 3D-gedruckte Schlüsselanhänger bleibt weiterhin eine geplante Bauform; die Aluminiumkarte ist noch keine freigegebene Ersatzlösung.

Für die Montage auf der Aluminiumkarte ist der zusätzlich verlinkte Eltichorix-Artikel `B0HKVJ41SZ` als Anti-Metall-Tag-Kandidat aufgenommen. Die URL-Bezeichnung nennt Wiederbeschreibbarkeit und eine Anti-Metall-Schicht. Chiptyp, Funkstandard, UID-Eigenschaften, Schichtmaterial und Abmessungen sind noch nicht verifiziert; die Daten des separaten NTAG215-Artikels werden nicht übernommen. Die Reader-Kompatibilität und der fertige Aufbau auf der Aluminiumkarte sind vor einer Freigabe zu prüfen.

Als weiterer Reader-Kandidat ist der verlinkte Chipkartenleser für Personalausweis und Bankkarten unter ASIN `B0H8CRTRMV` aufgenommen. Die Produktseite ist nicht auslesbar; aus der URL-Bezeichnung lassen sich weder Hersteller und Modell noch kontaktloses NFC, Tag-UID-Auslesung oder Terminal-Kompatibilität belegen. Diese Merkmale sind vor der Auswahl zu prüfen. Der Artikel ersetzt den bisher besprochenen ACR1252U nicht automatisch.

Der Kiosk zeigt Einweisungs- und Tätigkeitsstatus, verständliche Hinweise bei unbekannten oder gesperrten Tags und bei Verbindungsfehlern **Unable to verify training status**. Namen bleiben bei öffentlichen Scan-Ergebnissen standardmäßig ausgeblendet. Nach kurzer Zeit erscheint wieder ausschließlich das Logo. Bei einem Verbindungsfehler werden keine alten Ergebnisse als aktuell gültig dargestellt und keine Zertifikatsbestätigungen angenommen. Die Pilotversion umfasst Statusanzeige und eingeschränkten Mitarbeiterzugang und steuert weder Türen noch Maschinen.

## Mögliche Erweiterung: Maschinennutzung

In einer späteren Ausbaustufe könnte MakerLab Pass die Benutzung einzelner Maschinen anhand gültiger Einweisungen und der vorgesehenen Nutzungsfreigaben technisch ermöglichen. Ob und für welche Maschinen dies umgesetzt wird, ist mit der Hochschule gesondert festzulegen. Vor einer Umsetzung sind die maschinenspezifische Anbindung, eine geeignete Authentifizierung und das Verhalten bei fehlender Freigabe, Ablauf, Sperre oder Verbindungsfehlern zu klären. Erforderliche Aufsicht sowie bestehende Sicherheitsfunktionen der Maschinen bleiben verbindlich. Diese Erweiterung umfasst keine Türöffnung oder Steuerung des Gebäude- und Raumzutritts.

## Sprache und Inhaltsversionen

Englisch (`en`) ist Standard für Oberfläche, Kiosk, Meldungen und Standard-E-Mails. Übersetzungsschlüssel sind von Anfang an englisch, etwa `training.expiring_soon`. Deutsch (`de`) folgt als erste zusätzliche Oberflächensprache.

Einweisungsinhalte sind unabhängig davon sprachfähig. Jede Version hat `language_code`, Versionsnummer, Titel, Beschreibung, Seiten und Fragen. Sprachfassungen können parallel veröffentlicht werden. Das Portal bevorzugt die Sprache der Oberfläche und bietet Englisch als Rückfall an, sofern veröffentlicht. Die Person kann vor Beginn eine verfügbare Fassung wählen. Eine begonnene Teilnahme und ihr Nachweis bleiben an die konkrete Version gebunden. Freigaberegeln beziehen sich auf den gemeinsamen Einweisungstyp.

## Logisches Datenmodell

Der eigenständige [Datenbankentwurf](Datenbank.md) beschreibt Felder, Beziehungen, Konsistenzregeln, Kontosicherheit und Audit-Ereignisse. Die folgende Tabelle dient als Übersicht; es gibt noch keine implementierten Modelle oder Migrationen.

| Tabelle | Wesentliche Felder und Beziehungen |
|---|---|
| `people` | Namen, `date_of_birth`, `phone`, `person_group`, Status, `organization_unit_id`, optional `study_program_id`; Anmelde-E-Mail über das Konto |
| `user_accounts` | `person_id`, Anmelde-E-Mail, Rolle, Kontostatus, Verifizierungszeitpunkt |
| `account_tokens`, `sessions` | Zweckgebundene Token-Digests und Sitzungen mit Ablauf und Widerruf |
| `organization_units`, `study_programs` | Name, Aktivstatus, Sortierung. Einheiten mit Typ `faculty` oder `organization`. Studiengänge mit `faculty_id` und Abschluss |
| `nfc_tags` | Eindeutige UID, `person_id`, Status, Zuordnungs- und Sperrzeitpunkt |
| `trainings`, `training_versions` | Einweisungstyp, Status und Zertifikatsregel. Je Version Sprache, Versionsnummer, Texte, Veröffentlichungsstatus, Gültigkeitsdauer und Abschlussbedingungen |
| `training_pages`, `quiz_questions`, `quiz_options` | Geordnete Seiten mit Pflichtkennzeichen, Fragen je Version und Antwortoptionen mit Korrektheitskennzeichen |
| `training_assignments` | Person, Einweisungstyp, zugewiesen durch, Zeitpunkt |
| `training_attempts`, `page_progress` | Person, Version, Beginn, Lesebestätigung, bestandener Test, Praxisbestätigung und bestätigende Person. Fortschritt je Teilnahme und Seite |
| `certificates` | Person, Einweisungstyp, private Dateireferenz, Uploadzeitpunkt, Prüfstatus, Prüfer, Prüfzeitpunkt, Ablehnungsgrund, Löschzeitpunkt |
| `training_records` | Person, Einweisungstyp, konkrete Version soweit zutreffend, optional Teilnahme oder Zertifikat, Abschlussart, Abschlussdatum, Ablaufdatum, Bestätigung und Widerruf |
| `equipment`, `activities`, `activity_requirements` | Gerät oder Gerätegruppe, Tätigkeit mit optionalem Gerät und Nutzungsmodus, benötigte Einweisungstypen |
| `stations`, `station_certificates` | Stationsidentität und registrierte Client-Zertifikate mit Fingerabdruck, Gültigkeitszeitraum und Sperrstatus für mTLS; keine Verwaltungsrechte allein durch Gerätenachweis |
| `system_settings`, `allowed_email_domains` | Einstellungen und erlaubte Domains |
| `audit_events` | UTC-Zeitpunkt, Akteur, Aktion, Ziel, Ergebnis, Vorgangskennung und bereinigte Änderungsdetails |
| `mail_settings`, `notification_rules`, `notification_jobs`, `mail_outbox` | Verschlüsselte SMTP-Konfiguration, Vorwarnfristen, eindeutige Erinnerungsplanung und dauerhafte Versandwarteschlange |
| `conversations`, `conversation_members`, `chat_messages`, `chat_message_receipts` | Vorgänge, berechtigte Gesprächsteilnehmer, Nachrichten und aktive Lesebestätigungen je Empfänger |
| `system_settings.chat_settings`, `chat_notification_jobs` | Einstellbare Ungelesen-Frist und gebündelte, gegen Doppelplanung gesicherte Chat-Infomails |

Eindeutige Schlüssel für UID, Einweisung plus Sprache plus Versionsnummer und Teilnahme plus Seite. Fortschrittsseiten müssen zur bearbeiteten Version gehören. Abschlüsse und Widerrufe konsistent speichern, damit wiederholte oder gleichzeitige Aktionen keine doppelten Nachweise erzeugen.

## Technischer Vorschlag und Umsetzung mit Codex

Flask und SQLAlchemy in einem Debian-13-LXC unter Proxmox, SQLite im Pilotbetrieb mit Datenbankmigrationen, responsive Weboberfläche und Raspberry Pi mit USB-Reader als Kiosk. Als Startkonfiguration sind 2 vCPU, 4 GB RAM, 32 GB SSD, zwei Gunicorn-Web-Worker und ein separater Versandprozess vorgeschlagen. HTTPS, E-Mail-Versand, Dateispeicher und Sicherung für den vorgesehenen Betrieb konfigurieren. Einzelheiten und vorbereitete Installations-/Updateskripte stehen unter [Installation und Betrieb](Betrieb.md). Die Skripte orientieren sich am Aufbau von NeoFab/NeoFab2, zeigen nach Ende die wichtigsten Informationen in der Konsole und unterstützen ein nichtinteraktives GitHub-Update.

Die Oberfläche orientiert sich an der vorhandenen Technik-MakerLab-Homepage: gelber Akzent, dunkle Kopfzeile, großzügige Typografie und helle Karten. Der [Design-Guide](Design-Guide.md) enthält Regeln und gerenderte Beispielansichten für Startseite, Teilnehmerportal und Mail-Konfiguration. Diese Ansichten sind lokale Designentwürfe mit Beispieldaten.

Version 0.1.0 enthält die erste installierbare Flask-Startseite mit tatsächlicher Datenbank-/Release-Bereitschaft, SQLAlchemy-Konto-/Audit-Grundlage, Alembic-Migration und Runtime-CLI. Das Setup kann nach Bestätigung die Anwendung einschließlich Dienststart installieren; ein eigener Homeoffice-Modus erlaubt den ersten Test über eine private HTTP-Adresse. Der Nutzer hat die erfolgreiche Installation im Debian-13-LXC am 2. Dezember 2026 bestätigt; ein echter Update-Test darin bleibt offen. Version 0.1.1 ergänzt das separate [Kiosk-Erstsetup](Kiosk-Testterminal.md) mit der bestätigten Auswahl Chromium, Openbox und Windows-Remotedesktop (xrdp). Lokale Simulation geprüft; der Nutzer hat den erfolgreichen Kiosk-Setupabschluss mit Exit-Code 0 übermittelt. Die Nutzeraufnahme bestätigt die sichtbare RDP-Anzeige; Serverbereitschaft und Wiederanlauf bleiben offen. Web-Anmeldung und Fachmodule folgen den vorläufigen Meilensteinen der [Roadmap](Roadmap.md).

1. Server-LXC früh einrichten und Betriebssystem aktualisieren; Projektgerüst, englische Übersetzungsschlüssel, Datenmodell, transaktionales Audit-Logging und Runtime-Vertrag umsetzen. Bereits in 0.1.0 Erstinstallation und Update auf einen neuen Teststand mit Datenerhalt und Neustart prüfen. In 0.1.1 einen separaten Kiosk-LXC mit minimaler grafischer Sitzung, Fernanzeige und automatisch gestartetem Browser als Raspberry-Pi-/Bildschirmsimulation ergänzen; zunächst Testseite, später Terminaloberfläche. Danach Registrierung, Passwort-Reset, Rollen und Stammdaten ergänzen.
2. Ein vollständiges Pilotmodul mit Fortschritt, Lesebestätigung, Test, Praxis und Abschluss umsetzen.
3. Zertifikatsprüfung, Widerruf, Ablaufansichten, Freigaberegeln und automatische Erinnerungsmails mit Backend-Konfiguration ergänzen. Internen Chat mit Lesestatus und zeitgesteuerten Info-Mails auf derselben Versandwarteschlange aufbauen.
4. Check-in-/Check-out-API, Anwesenheit und Auslastungsauswertung im Kiosk-LXC mit simulierten UIDs prüfen. Danach den Reader und den gedruckten Anhänger am realen Terminal erproben.
5. Geschützte Audit-Ansicht, Betrieb und Sicherung ergänzen; Dokumentation und README mit dem tatsächlichen Implementierungsstand fortschreiben.

### Abnahme für den Pilot

- Server-LXC ist früh installiert und auf einen neuen Teststand aktualisiert worden; vorhandene Testdaten bleiben erhalten. Der separate Kiosk-LXC startet den Browser automatisch, zeigt die Test-/Terminalseite über die festgelegte Fernanzeige und verbindet sich mit dem Server. Neustart und Verbindungsfehler werden geprüft; reale Terminalhardware und NFC-Reader werden zusätzlich abgenommen.
- Anwesenheitsbuchungen speichern Kommen-/Gehen-Zeiten je Besuch korrekt. Mehrfachscans erzeugen keine doppelten Besuche oder unbeabsichtigten Statuswechsel. Vergessene Abmeldungen sind erkennbar; berechtigte Korrekturen mit Begründung bleiben nachvollziehbar. Auslastungsauswertungen kennzeichnen unvollständige Besuche; personenbezogene Nachweise sind geschützt und erscheinen nicht auf dem öffentlichen Terminal.
- Registrierung und Freischaltung funktionieren mit erlaubter Domain. Eine nicht erlaubte Domain wird abgelehnt. Nach Ablauf der Sitzung sind geschützte Aktionen gesperrt.
- Der Studiengang wird nach Fakultät gefiltert und serverseitig geprüft. Teilnehmer können nur auf eigene Daten zugreifen. Staff kann prüfen und freischalten.
- Ein begonnenes Modul lässt sich fortsetzen. Lesebestätigung, Test und Praxis greifen wie konfiguriert. Eine Wiederholung erzeugt einen neuen Nachweis.
- Ein PDF kann eingereicht, geprüft, anerkannt und gelöscht werden. Die davon abhängige Freigabe entfällt, wenn kein anderer gültiger Nachweis vorliegt.
- Ablaufanzeige und Sprachfassungen funktionieren durchgängig. Gültige, unbekannte und gesperrte Tags sowie ein Serverausfall führen zu den vorgesehenen Kiosk-Anzeigen.
- Das Terminal zeigt im Ruhezustand ausschließlich das Logo und nach einem Teilnehmer-Scan die vorgesehenen Zertifikatszustände. Mitarbeiter-Scans bieten eine optionale Anmeldung; ohne Anmeldung ist keine Verwaltung möglich.
- Angemeldete Mitarbeitende können am Terminal ausschließlich Benutzer suchen, Zertifikate ansehen und berechtigte Zertifikatsbestätigungen ausführen. Direkte URL-/API-Aufrufe, Admin-/System-Admin-Konten, übernommene Arbeitsplatz-Sitzungen und manipulierte Kontextangaben erweitern diese Rechte nicht. Der gesonderte Arbeitsplatz-Zugang bietet die jeweils rollenabhängige vollständige Verwaltung.
- Die festgelegte mTLS-Geräteerkennung weist fremde, fehlende, abgelaufene und gesperrte Zertifikate ab; eine Sperre greift auch während einer laufenden Sitzung. Manipulierte Proxyheader und Cookies anderer Stationen erlauben keinen Zugriff. Ohne Zertifikat bleibt der vollständige Admin-Zugang aus der Terminalumgebung ebenfalls gesperrt; eine IP-Freigabe ersetzt den Gerätenachweis nicht. Ergänzende Netzregeln sind einschließlich Quelladressenermittlung, IPv4/IPv6 und NAT-/Proxyverhalten zu prüfen.
- Abmeldung und Inaktivitätsablauf beenden die Mitarbeitersitzung serverseitig und entfernen Personendaten vom Display. Weitere Scans wechseln den Akteur nicht und lösen keine unbeabsichtigte Bestätigung aus. Bestätigungen sind im Audit-Log mit Mitarbeiterkonto und Station nachvollziehbar. Bei Serverausfall werden keine alten Ergebnisse als gültig angezeigt und keine Bestätigungen angenommen.
- Die Pilotstation öffnet keine Türen und schaltet keine Maschinen frei. Der Gebäude- und Raumzutritt bleibt in der Hoheit der Hochschule.
- Benutzeranlage und -löschung, Passwort-Reset, Rollenwechsel, Einweisungsanlage sowie Zertifikatsupload und -löschung erzeugen Audit-Einträge mit Akteur, Zeitpunkt, Aktion, Ziel und Ergebnis. Beim Rollenwechsel sind alte und neue Rolle nachvollziehbar. Fehler und verweigerte Aktionen sind erkennbar.
- Datenänderung und Audit-Eintrag sind gemeinsam erfolgreich oder werden gemeinsam zurückgerollt. Konten- und Zertifikatslöschung entfernen keine Audit-Einträge. Das Protokoll enthält keine Geheimnisse oder PDF-Inhalte; Zugriff und Filter entsprechen den vorgesehenen Rechten.
- Einstellbare Ablaufvorwarnungen werden automatisch geplant und versendet. Wiederholte Prüfläufe oder mehrere Web-Worker planen keine Duplikate. Ein gültiger Ersatznachweis, eine Verlängerung oder Löschung verhindert eine überholte Erinnerung; fällige Stufen werden nach einem Ausfall kontrolliert nachgeholt.
- SMTP-Konfiguration, Testmail, Aktivierung und Fehleranzeige funktionieren im geschützten Backend. Secrets sind maskiert und fehlen in Logs. Versandfehler führen zu begrenzten Wiederholungen und einem nachvollziehbaren Status.
- Teilnehmende können Mitarbeitende/Admins anschreiben und Antworten erhalten; Mitarbeitende/Admins können Gespräche mit Teilnehmenden beginnen. Fremde Gespräche und unberechtigte Vorgangsreferenzen sind serverseitig geschützt.
- Nur im aktiven Chat sichtbar angezeigte Nachrichten erhalten eine Lesebestätigung. Gesprächsübersicht, Hintergrundabruf und Mail-Link allein markieren nichts als gelesen; mehrere Geräte zeigen denselben Lesestatus.
- Nach Ablauf der konfigurierten Ungelesen-Frist erhalten auch angeschriebene Mitarbeitende/Admins eine Info-Mail mit direktem Vorgangslink. Nachrichtentexte fehlen in E-Mails und Logs. Vorzeitiges Lesen unterdrückt die Mail; Bündelung, Friständerungen, parallele Worker und SMTP-Wiederholungen erzeugen keine mehrfach geplanten Hinweise derselben ungelesenen Phase.
- Installation, Servicebetrieb und Update funktionieren im Debian-13-LXC über die dokumentierten Skripte. Ein GitHub-Update benötigt keine Eingabe, sichert Daten und Konfiguration und prüft das neue Release. Konsolenübersichten enthalten Version, URL, Dienste, Timer, Pfade und nächste Schritte.
- Responsive Oberflächen folgen dem Design-Guide; die Kernaufgaben sind mit Tastatur und auf Mobilgeräten bedienbar.

### Offene Entscheidungen

- Konkrete Abschlussbedingungen und Fristen je Einweisung, Freigaben je Gerätegruppe oder Modell und Zuständigkeit für Tag-Ausgabe und Sperre.
- Pflichtstatus von Geburtsdatum und Telefonnummer sowie Aufbewahrung von Profilen, Nachweisen und PDFs.
- Aufbewahrung, Anonymisierung und Bereinigung von Audit-Ereignissen einschließlich verbleibender Referenzen auf gelöschte Konten und Datensätze.
- SMTP-Server und freigegebener Absender der Hochschule, öffentliche HTTPS-Adresse, Erinnerungsfristen und Betriebs-/Backuproutinen; Aufbewahrung der Versandmetadaten.
- Aufbewahrung, Archivierung und Löschung von Chat-Inhalten und Lesemetadaten vor Pilot festlegen. Auswählbare Ansprechpersonen und 60 Minuten als änderbarer Startwert sind bestätigt; Chat-Infomails zunächst aus.
- Bedienung der geplanten Anwesenheitsbuchungen, Zugriffsrechte, Aufbewahrung, Löschung und benötigte Auswertungen/Exporte; Umgang mit vergessenen Abmeldungen und Korrekturen. Der Bedarf an individuellen Tätigkeitssperren und einer vollständigen Historie sämtlicher NFC-Scans bleibt gesondert offen.
- Endgültige Reader-/Tag-Kombination: ACS ACR1252U oder weiterer Reader-Kandidat `B0H8CRTRMV`; Modell, Anschlussvariante, NFC-/UID-Auslesung und Terminal-Kompatibilität vor der Auswahl prüfen. Produktzuordnung der in der Hardwareliste gesammelten Amazon-Kurzlinks sowie Bauform/Abmessungen des verlinkten NTAG215-Artikels `B0CSW9R7P7` klären. Aluminiumkarten `B0HGPYQF99`: konkrete Material-/Maßangaben, Laserbeschriftung und NFC-Aufbau auf Metall klären und praktisch prüfen. Spätere deutsche Übersetzungen bleiben offen.
- Konkretes Terminalgerät und Bildschirmbedienung, Mitarbeiter-Anmeldemethode nach NFC-Erkennung, Dauer der Ergebnisanzeige, Terminal-Inaktivitätslimit und Scan-Verhalten während einer Mitarbeitersitzung; genaue Bedeutung der Zertifikatsbestätigung und technische Durchsetzung der Trennung vom Arbeitsplatz-Zugang.
- Umsetzung der festgelegten mTLS-Geräteerkennung: Zertifikatsverwaltung, Browser-/Lesedienst-Anbindung, Proxy-Vertrauen und Sperre des Arbeitsplatz-Zugangs aus der Terminalumgebung konkretisieren; ergänzende Netzregeln und gegebenenfalls feste IP festlegen.
- Ob und für welche Maschinen eine spätere technische Freischaltung der Benutzung sinnvoll ist; Anforderungen und Zustimmung der Hochschule für diese Erweiterung.
