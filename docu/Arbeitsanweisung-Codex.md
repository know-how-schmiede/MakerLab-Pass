# Arbeitsanweisung für Codex zur Umsetzung von MakerLab Pass

[README](../README.md) · [Projektdokumentation](MakerLab-Pass_Projektdokumentation.md) · [Roadmap](Roadmap.md) · [Timeline](Timeline.md) · [Datenbank](Datenbank.md) · [Betrieb](Betrieb.md) · [Design-Guide](Design-Guide.md)

**Projektversion:** 0.5.20 · **Stand:** 8. Dezember 2026 · **Status:** Arbeitsgrundlage für die folgenden Entwicklungsschritte

Diese Anweisung beschreibt die Umsetzung des frühen LXC-Testbetriebs, der Anwesenheitserfassung und des darauf aufbauenden Studierenden-Dashboards mit Challenge und Anwesenheitslevel. Der erste Serverstand 0.1.0 und das separate Kiosk-Erstsetup 0.1.1 sind installiert. Nach der gezielten Revisionsrechte-Reparatur hat der Nutzer den echten Serverupdateweg auf 0.1.2 mit Exit-Code 0, aktivem Dienst, Schema 0001 und passender Antwortrevision nachgewiesen. Kiosk-Anzeige, Dienste, Loopback-Bindung und Browser-Wiederanlauf mit erneuter RDP-Anzeige sind bestätigt. Datenerhalt anhand befüllter Testdatensätze, Wiederherstellung und einzelne Kiosk-/Sicherheitsnachweise bleiben offen. Registrierung und Kontoverwaltung sind in 0.2.0 lokal umgesetzt und geprüft. Adminanlage, Adminanmeldung, Abweisung eines unbekannten Benutzers und Backendzugang sind inzwischen im Nutzerbetrieb bestätigt; die übrige Abnahme und weitere Fachmodule bleiben offen.

## Aktueller Auftrag 0.5.20: reale NFC-Reader anbinden

Nutzer meldet am 8. Dezember 2026 CR393 und CR392AC als vorhanden und priorisiert deren Betrieb als MakerPass-Kernfunktion. CR393 am Windows-11-PC; zwei Tag-IDs mit NFC Tools ohne manuell installierten Spezialtreiber gelesen, URL-Schreiben fehlgeschlagen. Tagtyp und genaue Fehlermeldung bleiben unbekannt; keine Treiberursache behaupten und kein Tag-Schreiben für den UID-basierten Anwesenheitsablauf voraussetzen.

Windows als erster Entwicklungsanschluss empfohlen, endgültige Terminalhardware noch offen. Nutzer hat NFC Tools geschlossen und einen Tag für den Test aufgelegt. `tools/nfc_reader.py` mit optionalem pyscard 2.3.2 erkennt die PC/SC-Schnittstellen. Echter Test an `Generic Contactless Card Reader 0`: Tag mit 7 Byte UID erfolgreich gelesen; über drei Sekunden genau ein Scan des liegenden Tags. Keine UID ausgegeben, keine Serververbindung oder Buchung ausgelöst. CR392AC nicht daraus als geprüft ableiten.

Exakten Schnittstellennamen verlangen; nie erste Schnittstelle automatisch wählen. Diagnose ohne Server; UID nur mit ausdrücklichem `--show-uid` zur lokalen Zuordnung. PC/SC nur GET DATA UID, Status und Länge prüfen, Verbindung freigeben. Dauerauflage deduplizieren, direkt erkannten Tagwechsel zulassen, nur bestätigte Abwesenheit entsperrt denselben Tag; Reader-/Lese-/Netzfehler dürfen keinen automatischen Replay erzeugen. Bestehende mTLS-Schnittstelle verwenden, keine Richtung automatisch senden, keine Offline-Warteschlange. Lokale Readerkonfiguration/Zertifikate aus Git heraushalten. 16 synthetische Readerprüfungen erfolgreich; Details und offener Hardware-/Buchungsprüfplan in [NFC und Anwesenheit](NFC-und-Anwesenheit.md).

Nutzer bestätigt anschließend ausdrücklich: bisher nur HTTP-Testinstallation, noch keine Terminal-HTTPS-/Stationszertifikatsverbindung. Nächste Schritte: zweiter Tag, Kartenzuordnung, getrennte HTTPS-Terminalverbindung und Stationszertifikat vorbereiten/einrichten, danach Windows-Scan bis zur bewussten Kommen-/Gehen-Buchung prüfen. Anschließend CR392AC mit neu aufgelisteten Schnittstellen prüfen; Neustart/Abziehen/Wiederanschließen und späteres Linux-/LXC-Terminal separat abnehmen. Bestehende mTLS-/Netztrennung erhalten; keine echten Installationspfade, Hostnamen oder CA-Werte raten. Insgesamt 39 Pythonprüfungen (16 Reader, 22 Stationen, ein echter lokaler mTLS-Test) sowie 27 Betriebs-/Kioskprüfungen erfolgreich.

## Nutzerbestätigung zu 0.5.12

Nutzer bestätigt am 5. Dezember 2026 die Galerieansicht, das Unterbrechen/Verlassen/Wiederöffnen und die Lesebestätigung mit Benutzernamen nach einer Unterbrechung. Falscher Name verhindert die Bestätigung. Diese Abläufe als bestätigt dokumentieren; keine pauschale Abnahme aller Browser-/Offline-/Sitzungsszenarien daraus ableiten. Genaue neue Betriebsrevision und Schemaausgabe nicht genannt. Version bleibt 0.5.12, keine Codeänderung erforderlich.

## Frueherer Auftrag 0.5.19: Lesestatus nur bei Admin-Absendern individuell

Nutzer beauftragt individuelle Lesebestätigungen, ausdrücklich nur wenn der Absender Admin oder Super-Admin ist und an MakerLab schreibt. Andere Absender behalten den gemeinsamen Team-Lesestatus. Regel serverseitig beim Senden als Nachrichteneigenschaft festhalten, nicht anhand einer später geänderten Rolle neu auswerten. Jeder berechtigte Teamleser erhält seine eigene Bestätigung; Lesen durch A darf weder Zähler, Seitenleiste noch Polling-Anzeige von B pauschal bestätigen. Sender sieht lediglich die erste Team-Lieferbestätigung. Teamantworten an einen persönlichen Empfänger behalten dessen bestehende Bestätigung.

Migration 0017 ergänzt Modusfeld und persönliche Lesetabelle. Altbestand nach Rollenstand bei Migration klassifizieren, nur konkret bekannte frühere Leser übernehmen; unbekannte alte Teamleser nicht allen Konten gutschreiben. Nachrichten, bisherige Quittungen, andere Daten und Berechtigungen erhalten. Konto-/Sitzungsbindung der Lesetickets einschließlich nicht wiederverwendbarer Sitzungskennung prüfen; reine Sitzungsnummern reichen wegen möglicher Wiederverwendung nicht. POST mit CSRF, gültigem Anzeige-Ticket, aktueller Berechtigung und Sicht-/Fokusmeldung; GET schreibt keinen Lesestatus. Persönliche Quittung, erste Lieferbestätigung und Audit atomar.

Optionale Mailjobs pro tatsächlich ungelesenem Empfänger fortführen und nur dessen erledigte Episode schließen. Neue Nachricht nach eigener erledigter Episode darf Hinweis erneut vorbereiten, während andere Empfänger noch warten. Bestehende gemeinsamen Regeln für normale Absender, Versandfreigabe und deduplizierte Hinweise erhalten. Beim endgültigen Löschen auch persönliche Quittungen entfernen. Neue Beschriftungen Von dir gelesen / Von einem Teammitglied gelesen auf Deutsch/Englisch; offene Seiten nach Update neu laden. Zehn neue Fachfälle und Browser mit mehreren getrennten Sitzungen; reale Übernahme und Nutzerabnahme offen.

## Früherer Auftrag 0.5.18: persönliche Funktionen und Verwaltung trennen

Nutzer beauftragt zwei Menüzeilen: persönliche Funktionen oben, Verwaltungsaufgaben darunter. Sichtbare Gruppen Persönlich und Verwaltung. Oben Übersicht, eigene Einweisungen, eigene Zertifikate, Gültigkeit, Anwesenheit und persönliche Nachrichten. Unten nach bestehenden Matrixrechten Konten, Module verwalten, Zertifikatsprüfung, Fristen-/Besuchsübersicht, Team-Postfach und Einstellungen. Leere Verwaltungszeile auslassen; keine Rollenrechte neu vergeben. Mobil innerhalb der Gruppen umbrechen, ohne die Reihenfolge zu vermischen.

Modulverwaltung erhält jetzt einen eigenen aktiven Verwaltungseintrag. Die frühere bestätigte Zuordnung zu Meine Einweisungen wird im Rahmen dieses neuen Auftrags gezielt ersetzt. Eigene/Teamansichten der Fristen, Anwesenheit und Nachrichten über vorhandene Scope-Routen trennen. Persönlicher Chat bleibt beim Zurückgehen persönlich; Team-Wechsel bleibt möglich. Ungelesen-Zähler pro persönlichem und Teamkontext anzeigen und per bestehenden Poll-/Leserückmeldungen separat aktualisieren. Bisherige Gesamtzahl unread bleibt in der API erhalten, unread_own/unread_team kommen hinzu; Berechtigungs-/Lese-/Sichtbarkeitsregeln bleiben bestehen.

287 Pythonprüfungen einschließlich sechs neuer Fälle für alle Rollen, Scope-Markierungen, delegierte/entzogene Rechte in bestehender Sitzung, getrennte Zähler und Leseschritte, anonyme/wartende/Erstpasswort-Konten sowie Englisch/Deutsch erfolgreich. Lokaler Browser bei 1440/1024/390 px mit Admin, Teilnehmenden und Staff, Tastaturfolge und Live-Zählern. Zehn synthetische Bilder in [Konten und Anmeldung](Konten-und-Anmeldung.md). Schema bleibt 0016, keine neue Abhängigkeit. Reale Übernahme und Nutzerabnahme offen.

## Früherer Auftrag 0.5.17: Archivierungsgrund und Nutzerhinweis

Nutzerbestätigung vom 6. Dezember 2026: Module auf- und zuklappen funktioniert. Genau diese Funktion als bestätigt führen; daraus keine gesonderte Abnahme aller Standardzustände, Reihenfolge, Tastatur-/Mobil- oder Direktlinkfälle ableiten. Keine neue genaue Betriebsrevision/Schemaausgabe genannt. Version bleibt 0.5.17, keine Codeänderung aus dieser Rückmeldung erforderlich.

Aktuelle Anzeigeänderung: Meine Einweisungen in der festen Reihenfolge Deine Nachweise, Verfügbare Module, Deine Durchläufe, Archivierte Einweisungen. Alle vier Bereiche unabhängig auf-/zuklappbar; standardmäßig erste zwei offen, letzte zwei geschlossen. Keine gespeicherte Klapppräferenz. Archivbereich auch ohne Einträge mit Leermeldung anzeigen. Direktlinks einschließlich wiederholtem Klick auf denselben Archivlink öffnen den passenden Bereich. Native Bedienung ohne JavaScript erhalten; JavaScript nur für das Öffnen bei Direktlinks. Version bleibt 0.5.17 und Schema 0016. 27 bestehende Fach-/Sprachprüfungen und lokale Desktop-/Mobilbrowser mit Maus, Tastatur, Direktlinks und deaktiviertem JavaScript erfolgreich. Vier neue Bilder in [Einweisungen](Einweisungen.md). Reale Übernahme und Nutzerabnahme der Anzeigeänderung offen.

Nutzer bestätigt Modulfilter, Modultabelle und richtige Menümarkierung. Keine genaue Betriebsrevision oder Schemaausgabe genannt. Archivmeldung auf Einweisung, Grund und einen kurzen nächsten Schritt kürzen. Im markierten Abschnitt Modul archivieren fehlte das nur für Version archivieren vorhandene Feld. Pflichtfeld auch für ganze Module ergänzen, Grund dauerhaft speichern und in den persönlichen Hinweisen vorrangig anzeigen. Fehlerfeld offen und Eingabe erhalten; Editorformulare auch auf einer Modul-Fehlerantwort an ihre jeweiligen richtigen Endpunkte binden. Korrektur bleibt Version 0.5.17, Migration 0016 ergänzt den Modulgrund; Abnahme dieser Korrektur offen.

Nutzer beauftragt sichtbare Archivkennzeichnung unter Meine Einweisungen mit Hinweis auf eine möglicherweise notwendige neue Fassung. Ergänzend Pflicht-Textfeld direkt bei Diese Version archivieren, Grund speichern und den betroffenen Nutzern anzeigen. Bestehendes Matrixrecht training.manage, CSRF, Versionsrevision und atomaren Audit erhalten. 1–1000 Zeichen, Leer-/Steuerzeichenfehler abweisen, Fehlerfeld offen und Eingaben erhalten. Gespeicherten Grund schreibgeschützt anzeigen, beim Kopieren einer neuen Version nicht übernehmen. Wiederholte Archivierung ändert den Grund nicht.

Eigene archivierte Durchläufe/Nachweise und zugewiesene zuvor öffentliche Fassungen berücksichtigen, keine fremden Verläufe oder unveröffentlichten Entwürfe offenlegen. Titel, Sprache, Version und Originalgrund als Klartext anzeigen, HTML escapen und Zeilenumbrüche erhalten. Hinweise in Meine Einweisungen, bei der archivierten Teilnahme und auf der persönlichen Übersicht; Markierung bei Durchläufen/Nachweisen. Offene archivierte Durchläufe mit Archiviert statt laufendem Fortschrittsstatus. Aktuelle Fassungen desselben aktiven Moduls verlinken; pausierten Zugang und fehlende Ersatzfassung berücksichtigen. Neue Teilnahme nur ausdrücklich starten, keinen alten Fortschritt übernehmen. Bei gültigem Nachweis einer aktuellen Fassung keine unnötige erneute Aufforderung. Archivierung widerruft keine Nachweise automatisch.

Migration 0015 ergänzt training_versions.archive_reason, die Korrektur mit Migration 0016 ergänzt trainings.archive_reason. Leerer Altwert bedeutet unbekannter Grund. Beide Archivierungsarten verlangen einen Grund; ganze Module erhalten einen eigenen, vorrangigen Grund, ohne Versionsgründe zu überschreiben. Keine neue Bibliothek, Mailzustellung oder automatische Wiederholungsverpflichtung. 281 Pythonprüfungen erfolgreich; vier zusätzliche Modulprüfungen einschließlich befülltem Upgrade 0015 → 0016 ergänzen die acht bisherigen Archivfälle. Zwölf aktuelle lokale Browserbilder in [Einweisungen](Einweisungen.md). Filter, Tabelle und Menü vom Nutzer bestätigt; Übernahme und Abnahme der Archivkorrektur offen.

## Früherer Auftrag 0.5.16: Modulfilter, Suche und Sortierung

Nutzer beauftragt Filter nach Sprache, Version und Status sowie Teiltextsuche in Modultitel und Modulcode. Gemeinsames GET-Formular über der Modultabelle, Filter kombinieren, Titel/Code als ODER-Suche mit Unicode-Normalisierung und casefold behandeln. Prozent/Unterstrich wörtlich suchen. Genaue Sprach-/Versionsauswahl aus dem gesamten Bestand; Filteroptionen bei leeren Treffern erhalten. Effektiven Tabellenstatus verwenden: Fassungsstatus eines aktiven Moduls oder Modul archiviert.

Sortierauswahl für alle sechs Datenspalten, auf-/absteigend; Version numerisch, Status nach übersetzter Beschriftung. Unbekannte Änderungsdaten immer zuletzt. Gleichstände behalten die bestehende Code-/Sprach-/Versionsreihenfolge. Standard Code aufsteigend. Treffer/Gesamtzahl, passende Leermeldung und Filter zurücksetzen anbieten. Werte in URL und Formular erhalten; keine zusätzliche Speicherpräferenz, GET-Mutation, Migration, Abhängigkeit oder JavaScript-Pflicht. Rechte und Hauptmenüzuordnung erhalten. Ungültige technische Parameter mit 400 abweisen, Suchtext maximal 160 Zeichen.

269 Pythonprüfungen einschließlich fünf neuer Fälle für Kombination, Unicode-/Literaltextsuche, numerische/stabile Sortierung, Leermenge/Auswahl/Reset sowie Parametergrenzen, Rechte und unveränderte Daten erfolgreich. Browser bei 1440/390 px: Kombination und Neuladen, Teiltext in Titel/Code, Zahlenfolge 1/2/10 in beiden Richtungen, Archivstatus, Rücksetzen, Deutsch/Englisch und Teilnehmerabweisung. Sechs synthetische Bilder in [Einweisungen](Einweisungen.md). Schema bleibt 0014; reale Übernahme und Nutzerabnahme offen.

## Früherer Auftrag 0.5.15: tabellarische Modulverwaltung

Nutzer meldet falsche Konten-Markierung bei Module verwalten. Modulverwaltung, Erstellformular und Editor dem Hauptmenüpunkt Meine Einweisungen zuordnen. Tabelle mit Modulcode als erstem fachlichen Schlüssel, Titel, Sprachkürzel, Version, letzter Änderung, Status und Bearbeiten. Pro Sprach-/Versionsfassung eine Zeile, Code/Sprachkürzel/Version sortiert. Eindeutigen Modulcode und bestehende interne IDs/Nachweise erhalten; keine Änderung des Datenbankschlüssels erforderlich.

Neues Modul erstellen öffnet ein eigenes Formular. GET schreibt nichts, POST mit training.manage und CSRF; vorhandene POST-Route kompatibel erhalten. Validierungsfehler und doppelter Code führen zum Formular mit erhaltenen Eingaben zurück. Neuer Entwurf nutzt vorhandene Standardbedingungen und öffnet den Editor. Sprach-/Versionsanlage und Modularchivierung aus der bisherigen Liste in den Editor verschieben. Veröffentlichte/archivierte Fassungen bleiben schreibgeschützt.

Änderungsdatum aus erfolgreichen Authoring-Audits einschließlich PDF/Anlagen sowie Modularchivierung; Teilnehmeraktionen zählen nicht. Veröffentlichungszeit als belegter Ersatz, sonst —. Anzeige in Europe/Berlin. Keine Migration oder neue Abhängigkeit; Schema 0014. 264 Pythonprüfungen einschließlich vier neuer Fälle erfolgreich; Desktop-/Mobilbrowser und acht synthetische Browserbilder in [Einweisungen](Einweisungen.md). Reale Übernahme und Nutzerabnahme offen.

## Früherer Auftrag 0.5.14: zwei Footer-Linkblöcke

Nachtrag: Nutzer akzeptiert die Aufteilung und den Abstand zwischen den Blöcken, wünscht jedoch deutlich engere Zeilen. Mindesthöhe der Linkzeilen von 44 auf 26 px reduzieren, Zeilenhöhe 1,5. Abstand zwischen den Blöcken unverändert lassen. Version bleibt 0.5.14; keine neue Installationsbestätigung aus der Gestaltungsrückmeldung ableiten.

Frei konfigurierbare Links als eigenen Block anzeigen. Impressum, Datenschutz und Hilfe stehen in dieser Reihenfolge als zweiter Block ganz rechts. Links ohne Unterstreichung; Hover-Farbe und sichtbaren Tastaturfokus erhalten. Mobil beide Blöcke untereinander. Leere eigene Linkblöcke ausblenden; Hilfe auch ohne Rechtstexte weiterhin anbieten. Vorhandene Linkziele, Öffnungsarten und Sprachwahl erhalten. Schema bleibt 0014, keine neue Abhängigkeit.

Zwölf Webpage- und neun Hilfeprüfungen erfolgreich. Öffentliche und angemeldete Ansicht bei 1440/1024/768/390/320 px im lokalen Browser geprüft: Gruppenposition, Reihenfolge, fehlender horizontaler Überlauf, Öffnungsattribute und keine Unterstreichung. Alt-URLs, leere Konfiguration und Tastaturwechsel zwischen den Blöcken mit sichtbarem Fokus geprüft. Zwei aktuelle Footer-Aufnahmen in [Webpage und Rechtstexte](Webpage-und-Rechtstexte.md). Reale Übernahme und Nutzerabnahme offen.

## Früherer Auftrag 0.5.13: kurze Einstiegshilfe und Ablaufhilfen

Nutzer beauftragt eine kurze Hilfe auf der Startseite nach erster Anmeldung, später dauerhaft über den Footer erreichbar. Haupthilfe auf das Wichtigste begrenzen und weitere Abläufe auf eigenen Seiten erklären. Englische Quelltexte zuerst; deutsche Übersetzung über die vorhandene persistente Profil-Sprachwahl, ohne diese beim Update zurückzusetzen.

Vier gemeinsame Kurzschritte auf persönlicher Übersicht und Haupthilfe: Profil/Sprache, Einweisung lesen/bestätigen, weitere Abschlussbedingungen/Nachweise und Kontakt. Drei eigene Ablaufhilfen zu Profil/Sprache, Einweisungen und Nachrichten. Einstiegskarte bis zur ausdrücklichen Aktion Weiter zur Übersicht zeigen und danach pro Konto dauerhaft ausblenden; vorhandene Konten sehen die neue Karte ebenfalls beim nächsten Übersichtsaufruf. Direkte Anmelde-Weiterleitungen erhalten. Hilfe im Footer immer zusätzlich zu frei konfigurierbaren und Rechtstextlinks anbieten.

Hilfe öffentlich und während Pflichtpasswortwechsel lesbar, private Aktionslinks nur bei passender Kontobereitschaft. Erstpasswortwechsel vor der Übersicht erhalten; für wartende Konten verständlichen Einrichtungs-/Freigabehinweis zeigen. Migration 0014 ergänzt ausschließlich optionale AccountHelpState-Präferenz. Eigener POST mit CSRF, idempotenter Anlage und atomarem Audit; GET schreibt keine Präferenz. Keine Trainings-/Kontofreigabe durch Ausblenden, keine neue Abhängigkeit oder Hilferouten im Terminal.

260 Pythonprüfungen einschließlich neun neuer Hilfe-Fälle erfolgreich. Sprachkatalog, Footerzählung, neues Appobjekt/zweite Sitzung, Isolation, Pflichtpasswortwechsel, Audit-Rollback, Kaskadenlöschung und datenerhaltendes Upgrade geprüft. Browser bei 1440/390 px mit synthetischen Konten: Englisch, alle drei Anleitungen, Deutsch über Profil, Ausblenden/Neuanmeldung, öffentlicher und zweiter Browserkontext, wartendes Konto und kompletter Pflichtpasswortwechsel. Zwölf neue Bilder in [Hilfe und erste Schritte](Hilfe-und-Erste-Schritte.md). Keine reale Installation oder echten Konten verändert; Schema-Update und Benutzerabnahme von 0.5.13 offen.

## Früherer Auftrag 0.5.12: Galerie-Dialog für Einweisungen

Nutzer wählt nach der Planung ausdrücklich den Galerie-Dialog innerhalb der Website und Version 0.5.12. Große eingepasste Seite, dauerhaft sichtbare Navigation/Seitenzähler und Zoom, ×/Esc zum Schließen, Pfeiltasten zum Blättern. Mobil fast bildschirmfüllend. Keine Website-Menüs oder Footer innerhalb der Galerie. Native Dialog-Semantik mit zusätzlicher Tab-/Umschalt-Tab-Fokusführung und Fokus-Rückgabe. Normale Seitenlinks ohne JavaScript/Dialog-Unterstützung weiter nutzbar lassen.

Eigene bestehende Seiten-/Asset-Routen wiederverwenden. GET darf nichts gelesen markieren, neue Leseschritte weiterhin nur per CSRF-geschütztem POST mit eigener Teilnahme, Reihenfolge, Freigaben, Idempotenz und atomarem Audit. Übersichtsinhalt nach Leseschritten aktualisieren; Galerieende führt zur ausdrücklich verbleibenden Namens-/Hakenbestätigung, ohne sie auszufüllen oder abzuschicken. Bereits selbst eingegebene Formulardaten beim erneuten Ansehen erhalten. Textfassung und ältere Textseiten mit eigenem Leseschritt berücksichtigen.

Ladefehler, Offline-Wiederholung, Schließen während einer Ladeanfrage und verspätete Antworten behandeln. Nach fehlgeschlagener Fortschrittsaktualisierung Schließen ermöglichen und Übersicht mit Hinweis erhalten. Bei abgelaufener/gesperrter Sitzung Galerieinhalt entfernen und Anmeldung anzeigen. Kein Iframe und keine neue CSP-Ausnahme, Migration oder Abhängigkeit; Schema 0013.

251 Pythonprüfungen einschließlich acht neuer Galerie-Fälle erfolgreich, danach neun Sprachprüfungen erneut erfolgreich. Browser mit zwei synthetischen Konten bei 1440/390 px: Fenstergröße, Fokus vorwärts/rückwärts, Pfeiltasten, Zoom/Fit, Esc/×, abgebrochene Ladeanfrage, Offline-Abruf und Offline-POST mit Schließen/Wiederholung, aktualisierter Fortschritt, leere erste Bestätigung, Erhalt eigener Eingaben, abgeschlossener Rückblick, gespeicherter Seitenlink und Kontosperre. Zwölf neue Bilder in [Einweisungen](Einweisungen.md). Keine echte Installation oder echten Nachweise durch Codex geändert. Die anschließende Nutzerbestätigung für Galerie, Wiederaufnahme und Namensprüfung ist oben dokumentiert; weitere Abnahmen offen.

## Früherer Auftrag 0.5.11: Einweisungen zurückblättern und benennen

Nutzer bestätigt ausdrücklich den Profillink sowie das Avatar-Bild im Chat und auf der Profilseite. Keine genaue neue Betriebsrevision oder Schemaausgabe genannt; nur diese Funktionen als bestätigt führen. Nutzer beauftragt Version 0.5.11: in Einweisungen zurückblättern und die Oberfläche eher Einweisung statt PDF benennen.

Bisheriger Zurück-Link nur oberhalb der gerenderten Seite; gut sichtbare Navigation oberhalb und unterhalb einbauen. Vorherige Seite, Position und zulässige nächste Aktion; mobil gut bedienbar, erste vorherige Seite deaktiviert. Bereits freigeschaltete Seiten per GET öffnen, ohne Fortschritt/Audit erneut anzulegen. Neue PDF-basierte Leseschritte weiterhin nur mit CSRF-geschütztem POST, zukünftige Seiten nicht freigeben. Abschlussbestätigung mit Namen/Haken und weitere Fachbedingungen erhalten. Abgeschlossene Einweisungen erneut ansehen, pausierte/archivierte Versuche nicht fortschreiben. Ältere Textseiten mit eigenem Leseschritt erhalten.

Aktivitäts-/Aktionsbeschriftungen, Editor und zugängliche Texte als Einweisung formulieren. PDF bleibt als Dateiformathinweis; keine Originaldateien oder gespeicherten Inhalte/Metadaten umschreiben. Schema bleibt 0013, keine neue Migration oder Abhängigkeit.

243 Pythonprüfungen einschließlich 18 Einweisungsprüfungen mit fünf neuen Fällen erfolgreich. Nach zusätzlicher deutscher Schutzmeldung für gesperrte Folgeseiten die 18 Einweisungsprüfungen erneut erfolgreich. Browser mit zwei synthetischen Konten bei 1440/390 px: Fortschritt, beide Seiten, Zurück-/Vorwärtsblättern, Lesebestätigung und abgeschlossener Rückblick. Zwölf neue Bilder in [Einweisungen](Einweisungen.md). Keine echte Installation oder echten Nachweise geändert; reale Übernahme/Abnahme von 0.5.11 offen.

## Früherer Auftrag 0.5.10: Markdown-Rechtstexte und mindestens fünf Footer-Links

Nutzer beauftragt Version 0.5.10: je ein Markdown-Textfeld für Impressum und Datenschutz, anschließend öffentliche Anzeige; MakerLab-/Footer-Links mit eigenem Titel, URL und Öffnungsart. Mindestens fünf frei konfigurierbare Links ermöglichen, die beiden Rechtstextlinks zusätzlich. Gleiches Fenster, neuer Tab und angefordertes neues Fenster anbieten; Browserentscheidungen transparent erläutern. Keine ungefragten echten Texte oder Linkziele erzeugen.

Fünf nummerierte Linkzeilen, getrennte große Markdown-Felder und private Vorschau ohne Speicherung. Erst ausdrücklich speichern veröffentlicht. Alte URLs ohne GET-Mutation erhalten; internes Markdown hat Vorrang vor altem externem Rechtstextlink. Leeres Markdown entfernt die interne Seite, bei bestehendem Ersatzlink diesen weiterverwenden. Eigene Linktitel und Inhalte nicht übersetzen. Öffentliche Seiten auch vor Anmeldung und bei Pflichtpasswortwechsel zugänglich halten, im Terminal nicht freigeben.

System-Admin-Grenze, CSRF, Revision gegen veraltete Formulare und atomarer Audit ohne Volltexte. HTTP-/HTTPS-Footer-URLs, vollständige Titel-/URL-Paare und Öffnungsarten validieren. Markdown bis 50.000 Zeichen je Seite, explizit ohne ausgeführtes HTML; problematische Protokolle abweisen, Bildsyntax als Alternativtext. markdown-it-py/mdurl mit gesperrten Versionen und Hashes ergänzen. Schema bleibt 0013; vorhandene SystemSetting-Zeile verwenden. Normale Aktualisierung einschließlich Abhängigkeiten dokumentieren.

Zwölf Webpage-Prüfungen mit acht neuen Fällen und insgesamt 238 Pythonprüfungen erfolgreich. Desktop-/Mobilbrowser bei 1440/390 px: Altwerte, ungespeicherte Vorschau, beide öffentlichen Seiten, fünf eigene plus zwei Rechtstextlinks, tatsächlicher Tab-/Fensterwechsel, fehlender opener/Referrer, Popup-Rückfall und Revisionskonflikt. Zwölf neue Bilder in [Webpage und Rechtstexte](Webpage-und-Rechtstexte.md). Keine echte Installation, echten Texte oder Linkziele verändert; reale Übernahme/Abnahme offen.

## Frühere Erweiterung 0.5.9: Avatar und Postanschrift

Nach der Planung beauftragt der Nutzer ein optionales Avatar-Bild einschließlich Ersatz bei fehlendem Bild und zusätzlich eine Postanschrift im eigenen Profil. Der Nutzer ordnet diese Erweiterung ausdrücklich Version 0.5.9 zu. Status-/Onlinefunktionen nicht Teil dieses Auftrags. Bild im eigenen Profil auswählen, lokal voransehen, speichern, ersetzen und entfernen. Initialen aus Vor- und Nachname als einheitlichen Ersatz in Chatliste, Gesprächskopf und Nutzerauswahl verwenden; einzelne Autoren im Verlauf erkennbar. Gemeinsamen MakerLab-Gesprächspartner mit ML erhalten. Nur eigene Bilder/Anschrift ändern, bestehende Konto-/Chatrechte beim Bildabruf prüfen; keine öffentlichen Nutzerbilder.

PNG/JPEG/WebP bis 4 MiB und 16 Megapixel, keine Animationen. Quellbild tatsächlich dekodieren, EXIF-Orientierung berücksichtigen, mittig quadratisch auf 256×256 reduzieren und ohne Metadaten neu als PNG speichern. Originaldatei/-name nicht aufbewahren. CSRF, enges Uploadlimit und atomarer Audit ohne Bild-/Adressinhalte. Lokale Vorschau über Blob-URL nur als Bildquelle erlauben. Fehlerhafte Bildabrufe auf Initialen zurückfallen lassen; Bildabrufe verlängern die Sitzung nicht.

Optionale Anschrift als eigenes Formular mit Straße/Hausnummer, Zusatz, Text-Postleitzahl, Ort und Land. Leere Felder speichern entfernt die Anschrift. Keine Änderung durch andere Profilformulare, keine Anzeige im Chat. Vorhandene Kontoleserechte erlauben schreibgeschützte Teamansicht. Migration 0013 legt nur zwei optionale Tabellen mit Kaskadenlöschung an; bestehende Daten erhalten. Zwölf neue Fachprüfungen, insgesamt 230 Pythonprüfungen und Desktop-/Mobilbrowser mit synthetischen Konten erfolgreich. Zwölf neue Bilder in [Konten und Anmeldung](Konten-und-Anmeldung.md). Keine echte Installation verändert; reale Übernahme/Abnahme offen.

## Früherer Auftrag 0.5.8: Profillink, Footer und Hauptmenü

Nutzer beauftragt Version 0.5.8: Beschriftung „Angemeldet als“ entfernen und „Mein Profil“ auf den eigenen Anmeldenamen in der Titelzeile legen. Sitzungsperson auch bei fremder Kontoverwaltung verwenden; E-Mail und Abmelden erhalten. Hauptmenü mit passenden Icons, sichtbaren Beschriftungen, aktuellem Bereich und mobilen Umbrüchen. Zusätzlichen Chat-Ungelesenhinweis erhalten. SVG/HTML/CSS verwenden, keine neuen Rasterbilder nötig.

Unter Einstellungen → Webpage die MakerLab-Homepage konfigurieren und im Footer anzeigen; zusätzlich Impressum und Datenschutz. Da keine konkreten Rechtstextadressen vorliegen, hierfür ebenfalls URL-Felder anbieten. Leere Felder ausblenden, keine fiktiven Betriebspfade oder Rechtstexte anlegen. Persistenz in bestehenden SystemSetting-Zeilen, feste System-Admin-Grenze, HTTP-/HTTPS-Validierung ohne Zugangsdaten, CSRF und atomarer Audit. Öffentliche Startseite und Kontoseiten verwenden denselben Footer. Schema bleibt 0012. Keine echte Installation ändern; lokale Prüfungen und offene reale Übernahme dokumentieren.

218 Pythonprüfungen einschließlich vier neuer Webpage-Prüfungen erfolgreich. Desktop-/Mobilbrowser mit drei synthetischen Sitzungen bei 1440/390 px: Einstellungen, öffentliche Footer-Links, eigener Profillink während Fremdverwaltung und zusätzlicher Nachrichtenhinweis. Zehn aktuelle Bilder in Konten und Anmeldung. Dokumentationsprüfung mit 80 Dokumenten und 518 lokalen Verweisen erfolgreich. Reale Übernahme und Betriebslinks offen.

## Früherer Auftrag 0.5.7: Admin-Passwortreset ohne Mail

Nutzer beauftragt ausdrücklich die zuvor beschriebene fehlende Funktion mit Version 0.5.7: Admin setzt ein neues Startpasswort für einen bestehenden Nutzer; beim nächsten Login muss dieser ein eigenes Passwort wählen. Auch ohne Mailtransport und bei unbestätigter Mail eines manuell angelegten Kontos nutzbar.

Eigenes Matrixrecht accounts.reset_password, Standard Admins/System-Admins, fehlende Rechte in gespeicherten Matrizen geschlossen. Bestehende Konto-Lesescope-/System-Admin-Grenzen wiederverwenden. Eigenes Konto nicht administrativ zurücksetzen; auf Mein Profil verweisen. Reauthentifizierung mit eigenem Adminpasswort, CSRF, Rate-Limit, Startpasswort zweimal und bestehende 12–256-Zeichen-Grenze. Bisheriges Benutzerpasswort und eigenes Adminpasswort nicht als neues Startpasswort zulassen. Keine Passwortwerte/Hashes in HTML, Flash, Audit oder Mail. Formular an aktuelle Akteursitzung, Zielkonto und aktuellen Zielhash per HMAC binden, ohne Hash offenzulegen; alte/überkreuzte Formulare ablehnen.

Nur password_hash und must_change_password ändern. Alle Portal-/Terminalsitzungen und ungenutzten Kontolinks des Zielkontos widerrufen, atomar mit password.reset_by_admin. Status, Rollen, Mailbestätigung, manuelle Einrichtung, Sprache und Fachdaten erhalten. Keine automatische Kontofreigabe oder Mailverifikation. Erfolgreicher eigener Passwortwechsel widerruft erneut die Sitzungen und beendet die Wechselpflicht. Schema bleibt 0012, keine Migration.

Neun neue Resetprüfungen einschließlich Schutzgrenzen, ausstehender/gesperrter Konten, Ticketbindung, Geheimnisfreiheit, kompletter Rücknahme bei Auditfehler und erfolgreichem eigenen Folgewechsel. Browser mit drei synthetischen Konten, deaktiviertem Mailversand und 1440/390 px: fehlendes Staff-/Selbstresetformular, Fehler, Erfolg, alte Sitzung/altes Passwort abgewiesen, erzwungener Wechsel, neues eigenes Passwort und Chat wieder nutzbar. Zehn aktuelle Bilder in [Konten und Anmeldung](Konten-und-Anmeldung.md). Keine echte Installation oder echten Passwörter ändern; reale Abnahme offen.

## Früherer Auftrag 0.5.6: Chatbereitschaft erklären

Nutzer nennt Version 0.5.6 und fragt anhand einer Kontenaufnahme nach teilweise fehlendem Chat-Button trotz Status aktiv. Zusatzprüfung im Code: must_change_password darf nicht gesetzt sein. Ein vom Team angelegtes Konto gilt über admin_provisioned_at als eingerichtet; fehlende E-Mail-Bestätigung allein blockiert es nicht. Eigenes Konto nicht als fremden Teamchat anbieten, für den persönlichen Chat Nachrichten verwenden.

Ausschlussgrund in der Aktionsspalte auf Deutsch/Englisch anzeigen. Dieselbe zentrale Prüfung für Anzeige und Server verwenden, bisherige Rechte-/Einrichtungs-/Passwortregeln erhalten. Keine unbestätigte Änderung echter Konten und keine Freigabe von Chats vor dem erforderlichen Erstpasswortwechsel. Die konkreten Flags einzelner abgebildeter Personen sind durch die Aufnahme nicht sicher nachgewiesen; keine falsche Diagnose als Datenbanknachweis dokumentieren.

Elf Chatverwaltungs- und neun Sprachprüfungen einschließlich tatsächlichem Erstpasswortwechsel erfolgreich; Browser bei 1440/390 px mit gemischten synthetischen Kontoarten und Wechsel von gesperrter zu verfügbarer Chataktion. Vier Bilder in [Chat und Nachrichten](Chat-und-Nachrichten.md). Schema bleibt 0012; reale Übernahme/Abnahme der Hinweise offen.

## Früherer Auftrag 0.5.5: Kontoaktion und bewusste Chatlöschung

Nutzer beauftragt Chat-Button in der Kontenliste und Löschmöglichkeit für Nutzer/Admin-Team. Auf ausdrückliche Rückfrage ausgewählt: dauerhaft für Nutzer und gesamtes Team löschen, nach Bestätigung. Bestehende Versionsvorgabe 0.5.5 weitergeführt; keine neue Version genannt.

Chat öffnen neben Konto öffnen: vorhandenen Verlauf direkt öffnen, sonst leeres Nachrichtenformular für das gewählte Konto; keine Datenerstellung durch GET. Vorhandene Team-/Initiierungsrechte, Kontolesescope und Kontobereitschaft auf Server und Button identisch prüfen.

Eigenen zugänglichen Verlauf darf der Nutzer löschen. Fremde Teamverläufe zusätzlich mit neuem Matrixrecht chat.delete_team; Standard Admins/System-Admins, in gespeicherten Matrizen fehlendes Recht geschlossen, für Mitarbeitende/Hiwis nur ausdrückliche Freigabe. Bestätigungsseite mit Anzahl, Wirkung für beide Seiten und erforderlichem Haken. Neue Nachrichten nach Vorschau erzwingen erneute Entscheidung. Nachrichten, Quittungen, historische Aliasse/Betreffe/Kontexte und zugehörige Mailjobs/Outbox tatsächlich entfernen; kein bloßes Ausblenden. Audit nur Metadaten ohne Chatinhalt, atomarer Rollback.

Migration 0012: chat_revision am Konto gegen veraltete Erstnachrichtenformulare und monotoner Gesprächs-ID-Zähler ohne personenbezogenes Löscharchiv. Keine Wiederverwendung gelöschter URLs; Lesetickets zusätzlich an Gesprächs-ID binden. Alte Tabs beim nächsten erfolgreichen Poll leeren, neues Gespräch danach möglich. Bestehende Chats beim Update erhalten. Backups, bereits übergebene Mails, Offlinekopien und Auditfristen getrennt behandeln und vor Pilot festlegen.

Zehn neue Backendprüfungen und vollständige Regression mit 204 erfolgreichen Pythonprüfungen. Drei synthetische Browsersitzungen bei 1440/390 px mit Kontoaktion, Nutzer-/Teamlöschung, Rechteprüfung, neuer Historie, Offline-Wiederverbindung und Konflikt nach neuer Nachricht. Bedienungsbilder und Grenzen in [Chat und Nachrichten](Chat-und-Nachrichten.md). Keine echte Installation, Chatdaten oder Mailkonfiguration verändert; reale Übernahme/Abnahme offen.

## Frühere Korrektur 0.5.5: Prüfstatus im Zertifikatsfilter

Nutzer bestätigt „Sprachumstellung funktioniert“ und legt für die folgende Korrektur ausdrücklich Version 0.5.5 fest. Fehlenden deutschen Prüfstatus im Zertifikatsfilter lokal korrigiert: Auch die Optionsbeschriftungen übersetzen, technische Codes und Filterwerte unverändert lassen. Alle fünf Filter in beiden Sprachen geprüft; reale Übernahme dieser Korrektur offen. Keine neue Migration, Schema 0011; Bestätigung des Sprachwechsels nicht als Nachweis aller Persistenz-/Geräteprüfungen auslegen.

## Früherer Auftrag 0.5.4: deutsche Oberfläche und persistente Sprachwahl

Nutzer akzeptiert am 5. Dezember die bisherige Gestaltung von 0.5.3 („passt soweit“) und beauftragt Version 0.5.4: Deutsch als weitere Oberflächensprache, dauerhaft auswählbar in den eigenen Profileinstellungen. Dies ist keine gesonderte Bestätigung einer realen Installation von 0.5.3.

Englisch als Standard erhalten, Deutsch über separates Profilformular speichern. Auswahl ausschließlich am angemeldeten Konto; andere Sitzungen und Geräte übernehmen sie bei der nächsten Anfrage nach Anmeldung. Fremde Kontoverwaltung verwendet die eigene Sprache. Sprachwahl unabhängig von Profildaten und Einweisungs-/PDF-Sprache; Inhalte, Namen und Chattexte unverändert lassen. Öffentliche Anmeldung bleibt Englisch. Keine ungefragte automatische Browser-Sprachauswahl.

Migration 0011 mit geprüftem Standard `en` und erlaubten Werten `en`/`de`; bestehende Konten und Referenzen erhalten. Änderung mit CSRF, aktiver Sitzung und atomarem Audit; ungültige Werte ablehnen. Portal-/Verwaltungstemplates, Status-/Formularmeldungen und dynamische JavaScript-Meldungen über expliziten Katalog übersetzen. Fehlende Schlüssel auf Englisch zurückfallen lassen. Terminal, ausgehende E-Mails und Betriebsausgaben bleiben ein eigenes Arbeitspaket.

Neun neue Persistenz-, Isolations-, Migrations-, Audit- und Katalogprüfungen sowie Desktop-/Mobilbrowser. Ablauf, synthetische Bilder, Grenzen und offene reale Nachtests in [Sprachen](Sprachen.md), [Oberflächenprüfung](Oberflaechenpruefung.md) und Timeline dokumentieren. Keine echte Installation oder Mailkonfiguration ändern.

## Früherer Auftrag 0.5.3: Titelzeile und Nachrichtenhinweis

Nutzer beauftragt Version 0.5.3: Login rechts in der Homepage-Titelzeile; angemeldet an derselben Stelle eigener Name, E-Mail und Abmelden statt der bisherigen Anzeige im Hauptmenü. Gemeinsame Titelzeile für öffentliche Homepage und Kontoseiten; Identität weiterhin ausschließlich aus der angemeldeten Sitzung, auch bei Verwaltung fremder Konten. Bestehende englische Oberflächensprache erhalten.

„Safety. Skills. Making.“ als Text direkt unter „MakerLab Pass“ integriert, auch mobil sichtbar. Kein neues oder geändertes Bildmotiv; ein transparenter Bildentwurf ist deshalb nicht erforderlich. Bei ungelesenen Nachrichten kleines Sprechblasensymbol zusätzlich zu Messages/Zähler, mit zugänglicher Textbeschreibung; beim Lesen ausblenden und bei Nachrichteneingang über vorhandenes Polling nachführen. Rechte, Sitzungsablauf und explizite Lesebestätigung erhalten; kein Schemawechsel (0010).

Desktop-/Mobilprüfung einschließlich An-/Abmeldung, Nachrichteneingang auf der Portalseite und Ausblenden nach Lesebestätigung erfolgreich. Ergebnisse in [Oberflächenprüfung](Oberflaechenpruefung.md) und Timeline dokumentiert. Neue Version lokal; keine reale Installation oder E-Mail-Konfiguration geändert. Reale Abnahme der Titelzeile und des Nachrichtenhinweises bleibt offen. Die Formulierung „Version ist 0.5.3“ legt die gewünschte Projektversion fest und gilt nicht als gesonderter Deploymentnachweis.

## Früherer Auftrag 0.5.2: gemeinsamer System-Chat

Nutzer lehnt das persönliche Kontakt-/Betreffmodell aus 0.5.1 ab und beschreibt einen WhatsApp-ähnlichen Chat: eingeloggter Nutzer schreibt an das System; Admins, Mitarbeitende und gegebenenfalls Hiwis bearbeiten diesen gemeinsam oder beginnen selbst einen Chat mit einem Nutzer. Verlauf persistent speichern. Teamnachrichten links, Nutzer rechts und zwei unterscheidbare Textfarben. Diese jüngere Anweisung ersetzt die frühere Einzelkontakt-/Mitgliedschaftsentscheidung, auch bezüglich berechtigtem Teamzugriff auf bisherige Chats.

Umgesetzt als Korrekturversion 0.5.2, Schema 0010: ein aktiver Verlauf je Nutzerkonto, gemeinsame logische Systemseite ohne persönliches Kontaktkonto, tatsächlicher `sender_account_id` je Nachricht und `read_by_account_id` je Quittung. Teamzugriff und Initiierung über vorhandene zentrale Matrixrechte, Hiwis optional freischalten; gespeicherte Rollenwerte erhalten und fehlende Rechte geschlossen lassen. Kontoleserechte einschließlich geschützter Konten zusätzlich prüfen. Teilnehmer sehen nur ihren Verlauf; Terminal enthält keine Chat-Routen.

Desktop mit Nutzerliste links und Verlauf rechts, mobil Listen-/Gesprächswechsel. System links/blau, Nutzer rechts/grün in beiden Ansichten, tatsächlicher Teamautor sichtbar. Kein Betreff oder Kontextformular für neue Nachrichten. Gemeinsames Team-Ungelesen: Sobald eine berechtigte Person eine sichtbare eingehende Nachricht im Vordergrund bestätigt, ist diese auf der Teamseite gelesen. Erste lesende Person speichern; Hintergrund/verdeckt im scrollbaren Bereich nicht quittieren. Persistenz nach Abmeldung/Appneustart und unschädliche Wiederholungen erhalten.

Migration führt alte Einzelgespräche je Nutzer chronologisch zusammen, behält Texte, IDs, Autoren, Lesezeiten und alte Links; alte Betreffe/Kontexte als Herkunft erhalten. Alte Chatjobs beenden und Mailhinweise beim Modellwechsel ausschalten. Vorhandene Kontaktauswahl dient nur noch Team-Mailempfängern, nicht Zugriff. Keine Auswahl bedeutet alle berechtigten Teamempfänger. 60 Minuten Startwert erhalten; echte Mailtests weiterhin verschoben. Keine echten LXC-/Mailänderungen; bestätigter Nutzerstand bleibt 0.5.0.

24 Chatprüfungen und vollständige Regression; drei isolierte Browsersitzungen bei 1440/390 px mit Team-/Nutzeransicht, zwei tatsächlichen Teamautoren, Farbrichtung, Hintergrundlesestatus und Offline-Wiederholung. Zehn aktuelle synthetische Bilder in der [Chatanleitung](Chat-und-Nachrichten.md). Roadmapübersicht mit vier Spalten erhalten; 0.6.0 bleibt nächster Funktionsmeilenstein. Aufbewahrung/Archivierung/Löschung weiter vor Pilot festlegen; einfache Kontolöschung bei Chat-, Autoren- oder Leserhistorie sperren.

## Frühere Umsetzung 0.5.1: durch die Teamentscheidung ersetzt

Nutzer bestätigt am 4. Dezember 2026 das erfolgreiche Update auf **0.5.0** und beauftragt 0.5.1. Genaue Revision und Schemaausgabe sind nicht neu übermittelt; diese Bestätigung ersetzt keine Hardware-/Proxyabnahme. Kontakte im Backend auswählbar und **60 Minuten** als änderbarer Startwert sind ausdrücklich bestätigt. Chat-Infomails bleiben zunächst aus, echte E-Mail-Tests weiterhin auf später verschoben.

Umgesetzt: genau zwei Mitglieder je Gespräch, Teilnehmende und freigegebene Ansprechperson, Betreff und optional erlaubter Einweisungs-/eigener Zertifikatskontext, Textnachrichten, Zähler und Lesestatus. Keine allgemeine Einsicht fremder Chats durch Admin-/System-Admin-Rolle. Zentraler Rechtekatalog, konfigurierbare Erweiterungen in gespeicherten Matrizen zunächst aus. Kontaktliste steuert neue Gespräche; Sperren, Rollen-, Rechte- und Kontextänderungen greifen auch bei vorhandenen Gesprächen. Keine Chat-Routen im Terminal.

Lesebestätigungen nur durch expliziten Request aus fokussierter sichtbarer Ansicht für tatsächlich sichtbare eingehende Blasen; signierte sitzungsgebundene Tickets, CSRF und vollständige Batchvalidierung vor Änderung. GET, Listen, Mail-Link und Polling markieren nichts gelesen; Hintergrundabrufe verlängern keine Sitzung. Die Browsermeldung belegt keine menschliche Wahrnehmung oder fachliche Anerkennung. Doppelte Formular-/Sendewiederholungen bleiben unschädlich, Audit speichert nur IDs/Metadaten.

Migration 0009 ergänzt fünf Tabellen; Settings liegen revisioniert in `system_settings.chat_settings`, Outbox-Constraint erlaubt `chat`. Mailplanung im vorhandenen kurzen Versandlauf; ein Hinweis pro Mitglied/ungelesener Phase, älteste noch ungelesene Nachricht bestimmt die Frist. Vor jedem Versuch Konto, Adresse, Rechte, Kontext und Lesestand prüfen. Inhalt und Betreff bleiben aus Mails und Audit heraus. Aufbewahrung/Archivierung/Löschung vor Pilot klären; keine automatische Löschung. Einfache Kontolöschung bei Chat-Historie blockieren.

22 neue Chatprüfungen sowie vollständige Regression und Betriebsprüfungen; Chrome mit zwei isolierten Konten bei 1440/390 px einschließlich echtem Hintergrund-Tab und Offline-Wiederholung. Acht synthetische Bedienungsbilder stehen in [Chat und Nachrichten](Chat-und-Nachrichten.md). Roadmap-Versionsübersicht mit ihren vier Spalten erhalten. Nächster Meilenstein 0.6.0. In diesem Auftrag keine echte Installation oder Mailkonfiguration geändert.

## Aktueller Auftrag 0.5.0: NFC, Stationen und Anwesenheit

Nutzer beauftragt Version 0.5.0. Ausdrücklich bestätigt: Kommen/Gehen nach Kartenscan bewusst wählen, zunächst große Web-Schaltflächen und vorbereitete Schnittstelle für physische Taster; kein Flipflop. Mitarbeitende verwenden nach eigener Karte ihr vorhandenes Kontopasswort. Terminalbestätigungen umfassen persönliche Einweisung/Praxis und externe PDF-Zertifikate, jeweils nur mit Matrixrecht und ohne Selbstbestätigung. Keine Tastatur für Teilnehmerbuchungen erforderlich; konkrete Eingabe-/Readerhardware bleibt auszuwählen.

Lokal umgesetzt: Kartenzuordnung/Sperre/Transfer mit HMAC statt Klartext-UID, Stations-/Client-Zertifikatsregistry mit SHA-256 und Sperre, separate Terminalanwendung und eigene serverseitige Sitzungen/Cookie, mTLS-Vertrauensgrenze zu lokalem Proxy, Arbeitsplatzsperre für konfigurierte Terminalnetze auch ohne Client-Zertifikat. Sämtliche Terminalrouten bleiben auf Scan, ausdrückliche Buchung, Mitarbeiteranmeldung, Suche, Nachweisansicht und erlaubte Bestätigungen begrenzt, auch für System-Admin. PDF-Vorschau als inerte Bilder mit erneutem Rechte-/Sitzungscheck nach Rendering außerhalb der Schreibsperre.

Besuche sind eigener Datenbestand mit höchstens einem offenen Intervall je Person, mehreren Besuchen pro Tag, UTC-Zeiten und Stationen. Eine frische Scanbindung erlaubt eine ausdrückliche Richtung; wiederholte Requests sind unschädlich. Fehlende Ankunft erzeugt keine erfundene Buchung. Browser-/Sitzungsablauf und Tageswechsel erfinden keine Gehen-Zeit. Korrekturen/Nachträge benötigen Matrixrecht, Begründung und Revision, verhindern Überschneidungen und speichern alte/neue Werte mit Audit atomar. Tagesauswertung teilt geschlossene Intervalle an Berliner Tagesgrenzen einschließlich Sommerzeit; offene Besuche separat kennzeichnen. Keine öffentliche Personenliste, Challenge oder Ränge ergänzen.

Schema 0008 ergänzt sieben Tabellen und Stationsbezug im Audit, erhält alte Daten. Neue konfigurierbare Rechte bleiben in gespeicherten Matrizen aus; Stations-/Zertifikatsverwaltung bleibt System-Admin vorbehalten. Standardwerte je Station: Scan 15 s, Mitarbeiter-Inaktivität 120 s, Maximum 900 s, bearbeitbar. Neue Karten beenden eine Mitarbeiterinteraktion. Polling verlängert keine Sitzung; Offlinezustand löscht sichtbare Personendaten. Der Readeradapter akzeptiert lokale UID-/in-/out-JSON-Ereignisse und verwendet geprüftes HTTPS plus Client-Zertifikat; keine Offline-Warteschlange oder automatische Richtungsinferenz.

Tests: 161 Pythonprüfungen einschließlich echter lokaler TLS-Handshakes, Sitzungs-/Netz-/Matrixgrenzen, fachlicher Buchungen, Konkurrenz und Migration; 27 Betriebs-/Kiosktests; Browser bei 1440/390 px mit Scan, Buchung, Passwort, Suche, PDF-Prüfung, Praxis, Anerkennung, Offlinebereinigung und echtem Inaktivitätsablauf. 20 synthetische Bedienungsbilder stehen in [NFC und Anwesenheit](NFC-und-Anwesenheit.md); Desktop-Scan und mobile Nachweisprüfung visuell kontrolliert. NGINX-Vorlage und echte Hardware sind dadurch nicht produktiv abgenommen.

Vor realem Terminalbetrieb tatsächliche HTTPS-Hostnamen, CA-/Zertifikatsdateien, getrennte Backendports und alle Terminal-IPv4-/IPv6-Netze festlegen. Produktivkonfiguration niemals aus synthetischen Testadressen übernehmen. Bei Terminalaktivierung nur Loopback-Backends und Proxy-/Netztrennung verwenden; ein eigener Terminal-Hostname allein genügt nicht. Das neue Service-Skript stoppt die alten Listener vor der Umstellung. Damals bekannter Neuinstallationsstand war 0.3.4; inzwischen hat der Nutzer das erfolgreiche Update auf 0.5.0 bestätigt. Codex hat keine LXC-Installation geändert. Echte Mailtests bleiben ausdrücklich auf später verschoben. Die Roadmap-Versionsübersicht mit ihren vier Spalten erhalten.

## Aktueller Auftrag 0.4.0: Neuinstallation, SMTP und vollständiger Meilenstein

Ergänzende Nutzerentscheidung vom 4. Dezember: Echte E-Mail-Funktionen erst später prüfen; keine sofortige SMTP-Abnahme verlangen. Bis dahin Versand und Erinnerungsregeln aus lassen. Keine zusätzlichen LXC-Sonderrechte nötig. Beim ersten Wechsel aus älteren Ständen das neue Service-Skript nach dem Update einmal ausführen, weil der alte Updater seine Servicefunktionen vorher lädt. Diesen Übergang in der Installationsanleitung ausdrücklich erklären; bei frischer 0.4.0-Installation kein zusätzlicher manueller Serviceschritt nötig.

Nutzer bestätigt am 4. Dezember 2026 eine erfolgreiche Neuinstallation auf einem neuen LXC und präzisiert den installierten Stand als **0.3.4**. Adresse, genaue Revision und Schema wurden nicht neu übermittelt. Diese Teilabnahme festhalten; nicht als Installation des erst danach entwickelten 0.4.0 auslegen. Beim künftigen Wechsel von 0.3.4 auf 0.4.0 den dokumentierten einmaligen Serviceschritt berücksichtigen. Adminanlage direkt nach dem Installationsabschluss mit vollständigem Konsolenbefehl und erster Backendanmeldung erklären. Auf ausdrückliche Rückfrage beauftragt der Nutzer den gesamten Meilenstein 0.4.0 einschließlich Zertifikaten und Ablaufmails.

Umgesetzt: Settings-Reiter Email, Certificates und Activities; SMTP nur durch System-Admin, verschlüsselte Secrets und Outbox-Nutzdaten, leeres Passwort behalten/ausdrücklich entfernen, TLS-Prüfung, Testmail an eigene bestätigte Adresse und Aktivierung erst nach SMTP-Annahme. Verbindungsänderung deaktiviert den Versand bis zum neuen Test. Globale Erinnerungsregel geschützt, konfigurierbare Modulabweichungen, Vorwarnstufen und Zeitzone. Kurze systemd-Versandläufe und stündliche Planung starten nach Webbereitschaft auch bei deaktiviertem Versand; jeder Lauf liest den Backendstand neu. Kein Scheduler in Web-Workern und keine systemd-Rechte für das Webkonto.

Externe Zertifikate je Modul zunächst aus, zusätzliche Praxis zunächst an. Upload hält die damalige Praxisanforderung fest; private PDFs bis 20 MiB/150 Seiten, Review mit Datum oder begründeter Ablehnung, keine Selbstanerkennung/-praxis. Anerkennung plus gegebenenfalls separate Praxis erzeugt genau einen externen TrainingRecord. Löschvorschau zeigt abhängige Tätigkeiten; BLOB-Entfernung und Nachweiswiderruf mit Audit atomar, andere gültige Nachweise erhalten Freigabe. Tätigkeiten benötigen mindestens eine Einweisung und erfüllen alle Regeln; keine fachlichen Beispielregeln automatisch anlegen. Tür-/Maschinensteuerung und NFC bleiben ausgeschlossen beziehungsweise spätere Meilensteine.

Neue Rechte stehen im zentralen Katalog. Systemeinstellungen bleiben feste System-Admin-Grenzen; neue konfigurierbare Rechte beginnen in gespeicherten Matrizen aus. Schema 0007 erweitert vorhandene Nachweise, Zertifikate, Tätigkeiten und Mailoutbox. SMTP-/Regelkonfiguration verwendet bestehende SystemSetting-Zeilen statt zusätzlicher Konfigurationstabellen. Der Verschlüsselungsschlüssel wird zweckgetrennt aus dem bereits außerhalb von Git gespeicherten Laufzeitsecret abgeleitet; Konfiguration und Datenbank gemeinsam sichern. Alte lokale account_mail-Konfiguration bleibt ohne Backendkonfiguration kompatibel.

Prüfungen: Python-Fach-/Rechte-/Migrations-/Audit-/Paralleltests, 24 Betriebs-/Kiosktests und vollständiger Desktop-/Mobilbrowserablauf mit synthetischen Konten und simuliertem SMTP. Aktuelle Bedienungsbilder stehen in [E-Mail und Zertifikate](E-Mail-und-Zertifikate.md), technische Grenzen im dortigen Prüfplan. Neue LXC-Installation/Update, echte SMTP-TLS-Verbindung und Zustellung, fachliche Regeln und Rücksicherung bleiben offen. Keine echte Mail oder Installation durch Codex verändert.

## Nutzeraufnahmen zum PDF-Abschluss in 0.3.4

Nutzer beauftragt passende Dateinamen und Einbindung von fünf Originalaufnahmen in die Dokumentation. Unter `docu/screenshots/nutzer-0.3.4-01-…` bis `05-…` unverändert gespeichert: Trainingsübersicht vor dem Start, Drohnen-PDF lesen, Namens-/Hakenbestätigung, gültiger Abschlussnachweis und Übersicht danach. Bedienungsablauf in Einweisungen erläutern; keine Originalaufnahme in den Design-Guide übernehmen. Lokale synthetische Prüfaufnahmen weiterhin klar getrennt kennzeichnen.

Die Aufnahmen zeigen Webversion 0.3.4, angemeldetes Konto, Trainingsliste unter den drei Kacheln, 24 PDF-Seiten, ausgefüllte Lesebestätigung, gültigen Nachweis und grünes OK mit Ablaufdatum. Persönliche Einweisung bei einem anderen Modul bleibt sichtbar offen. Damit sind diese sichtbaren Zustände im Nutzerbetrieb belegt; keine Prüfung der exakten Revision, des Updateverfahrens, weiterer Rollen oder fachlicher Inhalte daraus ableiten. Version bleibt 0.3.4, keine Code-/Schemaänderung.

## Aktuelle Ergänzung 0.3.4: Nutzeranzeige und Trainings auf der Startseite

Nutzer beauftragt ausdrücklich Version 0.3.4: angemeldetes Konto sichtbar machen und unter den drei Kacheln der persönlichen Homepage eine Liste verfügbarer Trainings anzeigen. Je Zeile Name links, Aktion rechts und bei gültigem Abschluss OK samt Ablaufdatum. Die bestehende englische Oberflächensprache beibehalten; Start training, Continue training und Repeat training unterscheiden den Vorgang.

Name/E-Mail im gemeinsamen Portal-Kopfbereich stammen ausschließlich vom angemeldeten Konto, nicht von einem gerade verwalteten Zielkonto. Die persönliche Übersicht verwendet denselben Katalog und dieselben personenbezogenen Statusdaten wie My Training. Laufende veröffentlichte Teilnahmen an ihrer ursprünglichen Version fortsetzen; bei mehreren Sprachen Auswahl vor neuem Start erhalten. Pausierte Zugänge nicht starten, Entwürfe/archivierte Module nicht als verfügbar anbieten. Bestehende Matrix- und Kontoprüfungen weiterverwenden; keine neuen Rechte oder Migration nötig, Schema 0006.

Lokale Prüfung: 107 Pythonprüfungen einschließlich sechs neuer Startseiten-/Identitätstests; Chrome bei 1440/390 px mit fünf synthetischen Modulen, vier Statusfällen, tatsächlichem Start/Fortsetzen und Abmeldung. Zwei Bedienungsbilder ergänzt. Serverupdate und Nutzerabnahme von 0.3.4 sind offen; keine Produktionskonten geändert.

## Aktuelle Ergänzung 0.3.3: Abschlussanzeige und Homepage-Version

Der Nutzer bestätigt den erfolgreichen Upload der Akkus-PDF und die Durchführung als Student Max Musterman. Die Angabe „Version ist 0.3.0“ ist als Nutzerangabe festgehalten; die lesende HTTP-Prüfung bestätigt tatsächlich 0.3.2 und Revision a22c530298f4b97eb81d66e6b28fdd58681a3a35. Der nächste lokale Patch bleibt deshalb fortlaufend 0.3.3. Daraus keine umfassende Quiz-/Praxis-/SMTP- oder Updateverfahrensabnahme ableiten.

Verbindlich: Bei einem vollständig abgeschlossenen, aktuell gültigen Nachweis zeigt die Einweisungsliste ein grünes ✓ OK mit Gültigkeit. Ein allein abgeschlossener Online-Teil bei noch fehlender Praxis-/Teambestätigung erhält einen eigenen Status. Ablauf und Widerruf dürfen kein grünes OK ergeben; ein anderer weiterhin gültiger Nachweis desselben Typs bleibt wirksam. Die Anzeige verwendet vorhandene personenbezogene Nachweise, keine neue Freigabelogik. Homepage und Portal zeigen die zentrale Version im Footer.

Lokal geprüft: 101 Pythonprüfungen einschließlich vier neuer Statusregressionen sowie Desktop-/Mobilbrowser mit vier synthetischen Zuständen und Homepage-Footer. Vier Bedienungsbilder außerhalb des Design-Guides ergänzt. Keine neue Migration und keine neuen Matrixrechte; Schema bleibt 0006. Serverupdate auf 0.3.3 und Abnahme der neuen Anzeige sind offen.

## Verbindliche Anforderungen und offene Entscheidungen

### Uploadkorrektur 0.3.2

Nutzer meldet Verbindungsreset beim Upload und nennt die Akkus-PDF. Lesende HTTP-Prüfung bestätigt auf dem Server Version 0.3.1 und Revision fc66f54016d6f76a7a519a041a55f14dae1ce3f4. Keine Konten oder Serverdaten geändert. Lokal reproduziert: Der Multipart-Parser lehnt die unveränderte Akkus-PDF mit 413 ab; bei sieben von zehn Beispiel-PDFs trat dies auf, bevor der Renderer gestartet wurde. Der bisherige Beispieltest prüfte nur Rendering und übersah den Transportfehler.

Ursache: 64-KiB-Parsergrenze bei 64-KiB-Leseblöcken und verbliebenen Boundary-Fragmenten. Uploadparser erhält 512 KiB Puffer; Dateigrenzen bleiben 20/8 MiB, Textfelder zusammen höchstens 64 KiB und Multipart-Anzahl höchstens 16. Kein pauschales Entfernen von Limits. Regressionstests und echter Chrome-Dateiupload mit der 1,6-MB-Akkus-PDF müssen Bestandteil der Prüfung bleiben. Schema unverändert 0006. 97 Pythonprüfungen, Upload aller zehn Original-PDFs samt 231 Seiten und Akkus-Browsertest lokal erfolgreich; Korrekturupdate im LXC noch offen.

### Aktueller PDF-Lesefluss 0.3.1

Neue Nutzerentscheidung: Bestehende PDF-Einweisungen einmal hochladen und Seite für Seite auf der Webseite anzeigen. Den umfangreichen Textseiten-Editor weglassen; Kontrollfragen bleiben optional. Am Schluss muss die Person bewusst den vollständigen Namen eingeben und einen Bestätigungshaken setzen. Eine zusätzliche persönliche Einweisung soll in der Liste kenntlich sein und separat bestätigt werden. Diese Entscheidung ersetzt den Textseiten-/Anhangsablauf aus 0.3.0 für neue Versionen.

Lokal umgesetzt: PDF-Import bis 20 MiB/150 Seiten, Hoch-/Querformat, Seitenfortschritt mit Vor-/Zurück und Zoom, abschließende profilbezogene Namensprüfung, leeres Namensfeld, Zeitpunkt/Version/Name in der Teilnahme. Online-Teil bearbeitet ist von persönlicher Einweisung offen getrennt; keine vorzeitige vollständige Freigabe. Bestehende Quiz-/Praxis-/Matrixrechte verwenden, keine neue feste Rollenprüfung einführen. Bereits veröffentlichte Inhalte und Nachweise bleiben unverändert; alte Lesebestätigungen erhalten keinen erfundenen Namen. Neue Veröffentlichungen benötigen eine PDF.

Schema 0006 ergänzt PDF-Quelle/Seitenbindung und Namensbestätigung. PDFium läuft in einem begrenzten separaten Prozess; währenddessen keine SQLite-Schreibsperre halten. Nach dem Rendern Sitzung, Matrixrecht und Entwurfsrevision erneut prüfen. Original und PNG-Seiten mit der Datenbank sichern. 93 Pythonprüfungen, 24 Betriebs-/Kiosktests und vollständiger Browserablauf mit 20 neuen Bedienungsbildern lokal geprüft. Bedienungsbilder bleiben außerhalb des Design-Guides. Update und Nutzerabnahme mit eigenen PDFs offen; keine neue Kopier-/Installationsfreigabe daraus ableiten.

### Aktueller Einweisungsstand 0.3.0

Nutzer beauftragt den nächsten Roadmap-Punkt und bestätigt: Einweisungen müssen durch Admins erweiterbar sein; eigene Inhalte erstellen und PDF-Unterlagen/Bilder hochladen, Gültigkeit und Abschlussbedingungen je Einweisung einstellen, Settings-Reiter mit Vorgabewerten für neue Entwürfe. Teilnehmende sollen veröffentlichte Module ausdrücklich selbst starten dürfen; keine vorausgesetzte Teamzuweisung. Bei fachlichen Unklarheiten nach dem tatsächlichen Ablauf fragen. Diese Entscheidungen nicht erneut als offen führen.

Lokal implementiert sind Sprach-/Inhaltsversionen, unveränderliche Veröffentlichung, Textseiten, private PDF-/Bilddateien, ausdrückliche Lesebestätigung, Single-Choice-Quiz, getrennte Praxis-/Team-Bestätigungen, Präsenznachweise, Wiederholung, Gültigkeit/Widerruf und Archivierung. Startwerte: 365 Tage, Quiz aus/100 %, Praxis an, zusätzliche Teambestätigung aus; je Version bearbeitbar. Neue konfigurierbare Matrixrechte beginnen in gespeicherten Matrizen aus; bisher vorbereitete Rechte sind jetzt angebunden. Keine Selbstbestätigung von Praxis/Team-/Präsenzabschlüssen. Schema 0005, Dateien in derselben gesicherten Datenbank. Keine echten Module oder fachlichen Sicherheitsinhalte automatisch anlegen. Bedienungsbilder stehen in [Einweisungen](Einweisungen.md), technische Prüfungen separat. Serverupdate, fachliche Inhaltsfreigabe und Nutzerabnahme bleiben offen.

### Dauerhafte Vorgabe zur Rechtematrix

Nutzerentscheidung vom 3. Dezember 2026: Die Rechtematrix ist die zentrale Grundlage für neue Berechtigungen. Sobald neue Funktionen zusätzliche Rechte benötigen, diese im zentralen Katalog `makerlab_pass/permissions.py` und damit als Zeilen in **Settings → Permissions** ergänzen. Die zugehörigen Funktionen müssen diese Rechte serverseitig prüfen; Navigation und Bedienelemente verwenden dieselben Prüfungen. Keine parallelen, ausschließlich fest auf Rollen zugeschnittenen Freigaben einführen. Abhängigkeiten, Startwerte und gegebenenfalls feste Schutzgrenzen ausdrücklich festlegen und dokumentieren; bestehende Matrixentscheidungen bei Erweiterungen erhalten. Neue konfigurierbare Rechte bleiben in bereits gespeicherten Matrizen zunächst aus, bis der System-Admin sie erteilt. Erteilen und Entziehen einschließlich direkter Aufrufe prüfen. Noch nicht verfügbare Fachfunktionen weiterhin als vorbereitet kennzeichnen. Der Nutzer bewertet die Matrix mit „das sieht soweit gut aus“ positiv; daraus keinen zusätzlichen technischen Server-/Updatenachweis ableiten.

### Nutzeraufnahmen 0.2.4

Am 3. Dezember 2026 übermittelte der Nutzer fünf Originalaufnahmen und beauftragte ausdrücklich deren Ablage im Repo. Sie liegen unverändert unter `docu/screenshots/nutzer-0.2.4-…-desktop.png` und sind in der [Bedienungsbeschreibung](Konten-und-Anmeldung.md#bedienung-mit-bildschirmaufnahmen-024) eingebunden. Footer-Version 0.2.4, Kontoübersicht, eigenes Profil, Hiwi-Filtertreffer, allgemeine Settings und Rechtematrix sind sichtbar. Die Matrix nicht mehr als ausschließlich lokal sichtbar bezeichnen. Die vorherige positive Rückmeldung berücksichtigen; tatsächliche Rechteänderungen, exakter Commit-/Schema-/Updateablauf und SMTP-Zustellung bleiben dadurch separat unbestätigt.

Dauerhafte Nutzerentscheidung zur Dokumentationsablage: Screenshots der Anwendung bei den zugehörigen Bedienungsschritten zeigen, insbesondere in **Konten und Anmeldung**. Der **Design-Guide** enthält ausschließlich Gestaltungsregeln und Bilder, die als Designvorlagen dienen. Synthetische Prüfaufnahmen und historische Betriebsbilder unter [Oberflächenprüfungen](Oberflaechenpruefung.md) dokumentieren. Neue Aufnahmen entsprechend zuordnen.

### Aktueller Kontenstand 0.2.0

Neue Nutzeranforderung für 0.2.4: Settings-Reiter mit Rollen als Spalten und Rechten als Zeilen, bearbeitbar durch System-Admin. Nutzer bestätigt die funktionierende Rollenauswahl; diese Abnahme nicht erneut als offen führen. Zentrale Matrix löst feste Rollenzuordnungen für konfigurierbare Konto-/Domain-/Mailstatusaktionen ab. Bisherige Hiwi-/Staff-/Admin-Regeln sind Startwerte. Persönliche Grundrechte, Rollenvergabe, geschützte System-Admin-Konten, Systemeinstellungen und Matrixverwaltung bleiben feste Grenzen. Rechteänderungen wirken bei der nächsten Anfrage auch in bestehenden Sitzungen; Formulare und direkte Aufrufe prüfen dieselben Rechte und Datensatzgrenzen. Matrixrevision, Voraussetzungen und atomaren Audit-Eintrag prüfen. Speicherung unter SystemSetting `role_permissions`, kein neues Schema (weiterhin 0004). Einweisungszuweisung, Praxisbestätigung und Modulverwaltung getrennt als vorbereitete Rechte kennzeichnen; die noch ausstehenden Fachfunktionen dadurch nicht als umgesetzt melden. Lokale Implementierung/Prüfung erfolgt, Update und Nutzerabnahme der Matrix bleiben offen.

Lesender Nachweis vom 3. Dezember 2026: GitHub `main` und der Server-Bereitschaftsendpunkt melden übereinstimmend `d139bfd168fbf35d82a0164d0922eebdc18bdd27`, `/login` zeigt Version 0.2.3. Den Stand nicht mehr als unveröffentlicht oder nicht installiert behandeln. Nutzer meldet fehlende Hiwi-Auswahl; Code und lokaler Browsertest bieten sie nur dem System-Admin unter Account role, unterhalb des Profilformulars. Person group bleibt Student/Employee/External. Keine Rolle im echten System geändert; konkrete Nutzerabnahme der Auswahl bleibt offen.

Neue Entscheidung vom 3. Dezember 2026 für 0.2.3: eigene Rolle `hiwi` („Hiwi – Studentische Hilfskraft“) mit **Teilnehmende nur suchen und ansehen**. Keine Freischaltung, Änderung, Anlage, Sperre, Löschung oder Einladung fremder Konten; keine Teamkonten/Systemeinstellungen. Eigenes Profil und eigenes Passwort bleiben nutzbar. Rollenvergabe bleibt ausschließlich beim System-Admin. Rolle und Personengruppe nicht automatisch koppeln; Student plus Hiwi ist möglich, vorhandener Studiengang bleibt beim Rollenwechsel erhalten. In Accounts einen separaten Rollenfilter anbieten und Speichern der Rolle ausdrücklich kenntlich machen. Lokaler Rollenwechsel/Filter-/Rechtetest ist erfolgreich; der konkrete gemeldete Anzeigeeffekt im Nutzerkonto wurde nicht unabhängig reproduziert, keine reale Abnahme ableiten. Migration 0004 erweitert die Rollenprüfung, bestehende Referenzen müssen erhalten bleiben.

Aktuelle Nutzerentscheidung vom 3. Dezember 2026: Benutzeranlage ohne E-Mail funktioniert; Nutzer nennt Version 0.2.2. Diese Teilabnahme berücksichtigen. Neue Accounts-Filter in 0.2.2 ergänzen: Personengruppe, bei Student zusätzlicher optionaler Studiengang, Fakultät/Organisation sowie gesperrte/nicht gesperrte Konten. Filter werden mit Textsuche kombiniert vor der 100-Treffer-Grenze ausgewertet. Standard bleibt „alle“; die Auswahl wird über GET/URL für die jeweilige Liste und deren Neuladen gehalten, über „Reset filters“ zurückgesetzt. Keine gespeicherte globale Filterregel ableiten. Studiengang beim Fakultätswechsel zurücksetzen und außerhalb Student auch serverseitig ignorieren. Rollen-/Datensatzgrenzen behalten. Neue Filter sind lokal geprüft, ihre Nutzerabnahme ist noch offen; Schema bleibt 0003.

Neuer lokaler Stand 0.2.1 nach Nutzeranforderung vom 3. Dezember 2026: Admins müssen Konten ohne Mailfunktion anlegen können. **Create without email** mit zweimaligem Startpasswort, optionaler ausdrücklicher Sofortfreischaltung und verpflichtendem Erstpasswortwechsel implementiert. Die Anmeldeadresse bleibt Pflicht, `email_verified_at` bleibt bei manueller Anlage leer; `admin_provisioned_at` und Audit weisen die administrative Anlage nach. Neue Konten bleiben `participant`; unbestätigte Selbstregistrierungen erhalten keine Ausnahme. SMTP und Token/Queue sind für den manuellen Weg nicht erforderlich. Migration 0003 ergänzt diese Metadaten und den Passwortwechselstatus ohne Änderung vorhandener Zugangsdaten oder Bestätigungen. Die Benutzeranlage ohne Mail ist inzwischen vom Nutzer als funktionierend bestätigt; dabei nennt er Version 0.2.2. Konkreter Commit, Schemaausgabe und Updateablauf bleiben ohne neuen Nachweis. Die neuen Filter aus 0.2.2 sind davon getrennt noch lokal zu prüfen beziehungsweise abzunehmen.

Am 3. Dezember 2026 bestätigt der Nutzer nach der Adminanleitung ausdrücklich: Admin-User erzeugen erfolgreich, Adminanmeldung erfolgreich, nicht angelegten Benutzer abgewiesen, Backend erreichbar. Diese vier Punkte als Teilabnahme im Nutzerbetrieb berücksichtigen und nicht erneut als ungeprüft behandeln. Die späteren Nutzeraufnahmen bestätigen die Webversion 0.2.0. Eine aktuelle Revisions-/Schemaausgabe und ein Updateprotokoll fehlen; der frühere vollständige technische Statusnachweis war 0.1.2 mit Schema 0001. Den aktuellen Funktionsnachweis nicht mit diesem historischen Installationsstand gleichsetzen. Kiosk-Setup bleibt 0.1.1. [Konten und Anmeldung](Konten-und-Anmeldung.md) enthält Einrichtung und den fortgeschriebenen Prüfplan.

Bestätigte Nutzerentscheidung vom 3. Dezember 2026: `@hs-pforzheim.de` als erste erlaubte Domain; die Domainliste muss im Backend **von Admins als kommagetrennte Liste** anpassbar sein. Dies erweitert die vorher nur für System-Admins vorgesehene Domainpflege. Rollenvergabe, geschützte System-Admin-Konten und Sitzungs-/Stammdateneinstellungen bleiben System-Admins vorbehalten.

Einladung neuer Benutzer im Backend hat der Nutzer am 3. Dezember 2026 als erfolgreich bestätigt, ausdrücklich ausgenommen die E-Mail-Funktion. Den Backendablauf als geprüft behandeln; Versand, Zustellung, Bestätigungslink und anschließende Freischaltung dadurch nicht als abgenommen markieren. Fehlende Mailkonfiguration oder konkrete Versandfehler sind bislang nicht voneinander abgegrenzt.

Weitere Nutzerrückmeldungen vom 3. Dezember 2026: Profilaufruf, Telefonnummer eingeben und Geburtstag ändern erfolgreich. Die zunächst gemeldete fehlende Übernahme der Adminpasswortänderung ist anschließend mit „jetzt gehts“ und zwei Aufnahmen geklärt: Erfolgsmeldung auf der Anmeldeseite und danach angemeldete Kontoübersicht, jeweils mit sichtbarer Webversion 0.2.0. Passwortänderung und erneute Anmeldung als erfolgreich abgenommen behandeln; den Fehler schließen, ohne eine unbelegte Ursache oder Codekorrektur zu behaupten. Lokal sind außerdem die Abweisung des alten Passworts und der Widerruf einer zweiten Sitzung geprüft; dafür liegt kein zusätzlicher Nutzernachweis vor. Aktueller Commit, Schemaausgabe und Update-/Sicherungsablauf bleiben offen.

Lokale Prüfungen umfassen befüllte Migration 0001 → 0002, Rollen-/Datensatzrechte, Freischaltung, Tokenverbrauch unter Konkurrenz, Sitzungssperren, Mailqueue und Audit-Rollback sowie Browserlayouts. Adminanlage/-anmeldung, Abweisung unbekannter Benutzer und Backendzugang sind vom Nutzer bestätigt. Reale SMTP-TLS-Verbindung und Zustellung, Studiengangsliste, technischer Updatenachweis und die übrigen Kontenprüfungen bleiben offen. Geburtsdatum/Rückrufnummer sind vorläufig optional; deren Pflicht und Aufbewahrung vor echten Personendaten abstimmen. SMTP-Zugangsdaten ausschließlich lokal konfigurieren. Die allgemeine SMTP-Backend-/Outboxverwaltung bleibt Teil von 0.4.0. Die Stations-/Terminalabgrenzung mit mTLS ist weiterhin umzusetzen; am Kiosk bis dahin keine Verwaltungsanmeldung einsetzen.

Vor Änderungen die Projektdokumentation, Roadmap, den betroffenen Datenbank-/Betriebsabschnitt und vorhandene Arbeitsbereichsanweisungen lesen. Bestehende Änderungen erhalten. Die Roadmap bestimmt die Reihenfolge; diese Anweisung ersetzt keine übrigen Projektfunktionen wie Einweisungen, Zertifikate, Rollen, Audit-Log und Chat.

| Bereich | Umzusetzende Anforderung |
|---|---|
| Server | Debian-13-LXC unter Proxmox früh einrichten und Betriebssystem aktualisieren; Erstinstallation und ersten Anwendungsupdate-Test bereits mit 0.1.0 durchführen |
| Testterminal | Eigener LXC mit minimaler grafischer Sitzung, Fernanzeige und automatisch gestartetem Kioskbrowser in 0.1.1; Simulation eines Raspberry Pi mit Bildschirm |
| Anwesenheit | Kommen-/Gehen-Zeiten je Studierendenbesuch, nachvollziehbare Korrekturen und Auslastungsauswertung in 0.5.0 |
| Dashboard | Eigene Übersichtsseite mit freiwilliger Anwesenheitsanzeige ausschließlich für Studierende; Mitarbeitende nicht anzeigen |
| Challenge | Ausschließlich Studierende und deren anrechenbare Stunden je Kalendermonat werten; Mitarbeiterstunden ausschließen |
| Anwesenheitslevel | Über die insgesamt anrechenbare Zeit aufbauen; getrennt von Monatswertung, Qualifikationen und Berechtigungen |
| Sichtbarkeit | Separate, standardmäßig ausgeschaltete Freigaben für Anwesenheitsanzeige, Monats-Challenge und öffentliche Ranganzeige; Vorname oder Alias |
| Terminal | Ruhezustand zeigt weiterhin ausschließlich das Logo; Mitarbeiterverwaltung am Terminal bleibt auf die vereinbarten Funktionen begrenzt |

Das Dashboard einschließlich Challenge und Rängen bleibt ein optionaler Ausbau nach der Besuchsdokumentation, ohne zugesagte Zielversion. Die Aufnahme in die Arbeitsanweisung legt keine der folgenden offenen Regeln fest:

| Entscheidung | Vor dem abhängigen Arbeitsschritt klären |
|---|---|
| Umgebung | Proxmox-Version, Host, Container-IDs, Netz, HTTPS-Adressen, Sicherungsziel und erlaubte administrative Zugänge |
| Kiosk | Chromium, Openbox und Windows-Remotedesktop (xrdp) vom Nutzer gewählt; dauerhafter virtueller Bildschirm mit TigerVNC/systemd implementiert. Ressourcen und reale LXC-Abnahme noch prüfen |
| Reader | CR393 und CR392AC vorhanden; CR393 am Windows-11-PC über PC/SC mit einem Tag geprüft. Zweiter Tag, CR392AC, endgültiger Terminalanschluss und vollständige Buchung noch offen |
| Anwesenheit | Eindeutige Bedienung für Kommen/Gehen, Korrekturrechte und Umgang mit vergessenen Abmeldungen |
| Öffentlichkeit | Publikum und Zugang zum Dashboard sowie mögliche Anzeige einer Gesamtanzahl |
| Personenzuordnung | Doppelstatus Studierende/Mitarbeitende, historische Statuswechsel und deren Auswirkung auf Wertungen |
| Wertung | Startpunkt der Zeiterfassung für Ränge, rückwirkende Anrechnung, Monatszeitzone, Rundung und Gleichstände |
| Ränge | Namen und Stundenschwellen; Vorschläge unten sind noch nicht bestätigt |
| Datenschutz | Zwecke und Rechtsgrundlagen der Erfassung und Veröffentlichung, Freigabetexte, Widerruf, Zugriffsrechte, Aufbewahrung, Löschung und Exporte mit der Hochschule abstimmen |

Offene fachliche Regeln vor ihrer Umsetzung gezielt klären. Unabhängige Arbeiten und Prüfungen mit synthetischen Testdaten fortsetzen. Bereits bestätigte Entscheidungen weiterverwenden; keine Pfade, Geräte oder Regeln aus anderen Projekten übernehmen.

## Freigabe für lokale Netzwerkadressen

Der Nutzer hat am 2. Dezember 2026 ausdrücklich freigegeben, die im aktuellen Screenshot sichtbare lokale Homeoffice-IP-Adresse unverändert in das GitHub-Repository `know-how-schmiede/MakerLab-Pass` zu übertragen. Diese Freigabe gilt in diesem Projekt auch für künftig in Dokumentation und Screenshots sichtbare lokale Netzwerkadressen; dafür ist keine erneute Rückfrage erforderlich. Konkrete Testumgebungen weiterhin als solche kennzeichnen und deren Adressen nicht als Standard für andere Rechner oder Projekte übernehmen.

## Frühen Serverbetrieb umsetzen

1. Vorhandene Installations-, Service- und Updateskripte prüfen. Den vollständigen [Runtime-Vertrag](Betrieb.md#verbindlicher-runtime-vertrag-für-die-spätere-implementierung) einschließlich Hash-Lockdatei, WSGI, Runtime-CLI und Bereitschaftsprüfung implementieren. Die Installationssperre bei fehlendem Backend beibehalten.
2. Den Server-LXC früh bereitstellen und dessen Betriebssystem aktualisieren. Betriebssystem-Updates von Anwendungsupdates unterscheiden und getrennt dokumentieren.
3. Die erste funktionsfähige Anwendung im Test-LXC installieren. Danach einen zweiten Teststand über den vorgesehenen Updateweg einspielen; Neustart, Versions-/Revisionsanzeige, Migration und Erhalt vorhandener Testdaten prüfen. Ein unveränderter Updatelauf allein genügt nicht als Update-Test.
4. Quelle und Zielstand, Umgebung, Ergebnis und offene Nachtests in der Timeline festhalten. Die vertiefte Fehler- und Wiederherstellungsabnahme aus 0.6.0 anschließend weiterverfolgen.

## Kiosk und NFC im Testcontainer vorbereiten

Bestätigte Auswahl vom 2. Dezember 2026: Chromium + Openbox + Windows-Remotedesktop (xrdp). Das Erstsetup nutzt einen dauerhaften lokalen TigerVNC-Bildschirm. Installierter Kioskstand ist 0.1.1 unter 192.168.1.199; Dienste, Loopback-Bindung, sichtbare Anzeige, Chromium-Prozesskette und automatischer Browser-Wiederanlauf sind durch Nutzerausgaben belegt. Der Server unter 192.168.1.167 wurde nach der Revisionsrechte-Reparatur erfolgreich auf 0.1.2 aktualisiert. Die Bereitschaft liefert 9d2da8f3e9dcf158e13404933a9d5cbd9073ab6b, Schema ist 0001 und der Dienst aktiv. Der erste Wechsel erfolgte mit dem neuen Skript aus dem Download-Checkout; künftige Updates können das installierte Skript verwenden. Die vom Skript vollständig gemeldete Sicherung lautet /var/backups/makerlab-pass/20261202T202717Z-tTMu0e. Die Web-Versionsanzeige 0.1.2 mit „Application ready“ hat der Nutzer nach dem Neuladen bestätigt. Datenerhalt anhand befüllter Testdatensätze, Rücksicherung und einzelne Kiosk-Nachweise sind noch offen. Der [Kiosk-Prüfplan](Kiosk-Testterminal.md#prüfplan-und-tatsächlicher-stand) enthält die Einzelstände; die lokale Konfiguration steht in `.local/test-environment.json`. mTLS und NFC sind noch nicht implementiert.

1. Einen separaten Kiosk-LXC einrichten. Als sichtbare Anwendung ausschließlich den Browser automatisch starten; notwendige grafische Sitzung und Hintergrunddienste getrennt konfigurieren. Die Fernanzeige stellt den simulierten Bildschirm bereit.
2. Zunächst eine Testseite auf dem Server-LXC öffnen. Sobald vorhanden, auf die Terminaloberfläche umstellen. Containerneustart, Browser-Wiederanlauf, Vollbildanzeige und Verbindungsfehler prüfen.
3. Die festgelegte Stationsidentität mit eigenem Client-Zertifikat und mTLS auch im Testbetrieb anwenden. Private Schlüssel lokal schützen; keine Schlüssel, Tokens oder Zugangsdaten ins Repository oder in Konsolenausgaben aufnehmen.
4. NFC zunächst mit simulierten Test-UIDs prüfen. Bei realem Reader den Anschlussort feststellen: Gerät am Proxmox-Host gezielt an den Terminal-LXC durchreichen; Gerät am entfernten PC benötigt einen gesonderten Lesedienst oder eine festzulegende Netzwerkweiterleitung. Fernanzeige allein ist keine eingerichtete USB-Verbindung.
5. Für einen passenden PC/SC-/CCID-Reader den Treiber und Lesedienst im Terminal-LXC einrichten. Der Lesedienst liest die UID und ruft die vorgesehene API auf; der Browser übernimmt die Anzeige. Gerätezugriff auf den benötigten Reader begrenzen und die Konfiguration für die konkrete Proxmox-Version prüfen.
6. Host-/Containerneustart, Abziehen und erneutes Einstecken, Tagwechsel und Fehler ohne Verbindung testen. Erst danach die Kombination aus realer Terminalhardware, Reader, Tags und Bildschirm zusätzlich abnehmen. USB-Passthrough und konkrete Reader-Kompatibilität sind noch nicht praktisch bestätigt.

## Anwesenheit als fachlichen Datenbestand implementieren

Besuche getrennt von Browser-/Mitarbeitersitzungen und Audit-Ereignissen modellieren. Person, Station, Kommen-Zeit und optional Gehen-Zeit speichern; Zeitpunkte entsprechend dem Datenbankentwurf in UTC führen. Mehrere Besuche am Tag zulassen, aber höchstens einen offenen Besuch je Person. Ende darf nicht vor Beginn liegen.

Check-in und Check-out serverseitig eindeutig verarbeiten. Wiederholte Anfragen, Mehrfachscans und parallele Worker dürfen keinen doppelten Besuch oder unbeabsichtigten Statuswechsel erzeugen. Das konkrete Bedienverfahren erst nach Festlegung umsetzen; ein beliebiger Wiederholungsscan darf nicht stillschweigend als Gehen interpretiert werden.

Vergessene Abmeldungen als unvollständig anzeigen. Ein Browser-Timeout, Verbindungsabbruch oder Tageswechsel setzt keine behauptete Gehen-Zeit. Korrekturen nur mit entsprechender Berechtigung und Begründung zulassen; ursprüngliche Werte, neue Werte, Akteur und Zeitpunkt nachvollziehbar halten. Fachliche Änderung und zugehörigen Audit-Eintrag gemeinsam speichern.

Aktuelle Anwesenheit, Besuchszahlen, Aufenthaltsdauer und zeitlichen Auslastungsverlauf aus Besuchsintervallen ableiten. Unvollständige Besuche in Auswertungen kenntlich machen. Geschützte personenbezogene Nachweise für mögliche Versicherungsfälle nur den festgelegten Berechtigten bereitstellen; keine Anerkennung durch Versicherer behaupten.

## Dashboard und Profilfreigaben implementieren

Die Personengruppe von der Kontorolle unterscheiden: `participant` allein bedeutet im vorhandenen Datenmodell nicht zwingend Studierende. Eine zentrale serverseitige Regel für zulässige Studierendenanzeige und Wertung entwerfen; die offene Doppelstatus-/Statuswechselregel dabei berücksichtigen. Keine Mitarbeitenden oder Externen allein wegen vorhandener Besuchszeiten aufnehmen.

Für die drei Zwecke Anwesenheitsanzeige, Monats-Challenge und öffentliche Ranganzeige jeweils eigene Freigabe, Zeitpunkt und verwendete Textversion speichern. Alle Freigaben beginnen ausgeschaltet. Publikum, sichtbare Angaben und Deaktivierung verständlich erläutern. Keine Freigabe als Voraussetzung für MakerLab-Nutzung, Einweisungen oder Betreuung vorsehen. Der Datenschutzabgleich ist vor dem Einsatz mit echten Personen abzuschließen.

Vorname oder Alias nur für den jeweils freigegebenen Zweck ausliefern. Ohne Freigabe die individuelle Zeile weglassen; keine wiedererkennbare Ersatzzeile mit Stundenwerten veröffentlichen. Ein Alias gilt im Projekt nicht als vollständige Anonymisierung. Interne Personen-/Konto-IDs, NFC-UIDs, genaue Besuchszeiten und private Profile gehören nicht in die Dashboard-Antwort.

Deaktivierung serverseitig wirksam machen und zwischengespeicherte Anzeigen aktualisieren. Ohne Freigabe dürfen Namen und individuelle Werte auch nicht über direkte API-Aufrufe oder alte Dashboard-Daten abrufbar bleiben. Bereits gesehene oder fotografierte Anzeigen lassen sich technisch nicht zurückholen. Die Aufbewahrung der geschützten Besuchsdaten nach den dafür festgelegten Regeln behandeln.

Das Dashboard als eigene Seite nach dem Design-Guide aufbauen. Die Kiosk-Logoanzeige und der beschränkte Mitarbeiterzugang erhalten keine zusätzliche öffentliche Personenliste. Persönliche Auswertungen zeigen ausschließlich die eigenen Daten; Verwaltungsansichten verwenden gesonderte serverseitige Rechte.

## Monatswertung und Anwesenheitslevel berechnen

Nur abgeschlossene oder nachvollziehbar korrigierte, zulässige Besuchsintervalle anrechnen. Offene Besuche nicht als endlos laufende Challenge-Zeit behandeln. Eine gemeinsame Berechnung für Profil, Dashboard und Auswertung verwenden; Korrekturen müssen alle betroffenen Ergebnisse aktualisieren.

Für die Monats-Challenge den Anteil jedes Intervalls innerhalb des jeweiligen Kalendermonats summieren. Monatsgrenzen in der noch festzulegenden Wertungszeitzone bestimmen, die Dauer aus den UTC-Zeitpunkten berechnen und erst für die Anzeige nach der vereinbarten Regel runden. Ranggrenzen nicht anhand bereits gerundeter Stunden prüfen.

Das Anwesenheitslevel aus der gesamten anrechenbaren Zeit seit dem festgelegten Startpunkt ableiten. Es wird nicht monatlich zurückgesetzt und erteilt keine fachlichen oder administrativen Rechte. Ausschließlich ein persönlicher Fortschrittsbalken oder eine zusätzlich freigegebene öffentliche Ranganzeige soll den Weg zur nächsten Stufe darstellen.

| Unbestätigter Rangvorschlag | Schwelle |
|---|---|
| Rookie | 0 Stunden |
| Explorer | 10 Stunden |
| Maker | 50 Stunden |
| Veteran | 150 Stunden |
| Senior Maker | 300 Stunden |

Diese Werte bis zur Auswahl durch den Nutzer nur als Entwurfs-/Testdaten verwenden. Die Anzeige als „Anwesenheitslevel“ beschriften; Erfahrungszeit darf nicht mit nachgewiesener Kompetenz verwechselt werden.

## Prüfkriterien und Abschluss eines Arbeitspakets

| Bereich | Erforderliche Nachweise bei der Implementierung |
|---|---|
| Installation und Update | Erstinstallation, tatsächlich neuer Teststand, Migration, Datenerhalt, richtige Revision und Dienstneustart |
| Kiosk und Reader | Browser-Autostart, sichtbare Anzeige, Serverausfall, mTLS-Sperre, UID-Auslesung, Wiederanlauf nach Neustart und erneutem Einstecken |
| Besuche | Eindeutiger Check-in/-out, Mehrfachscans, parallele Anfragen, mehrere Besuche am Tag und höchstens ein offener Besuch |
| Korrekturen | Fehlende Gehen-Zeit erkennbar, unberechtigte Änderung verweigert, begründete Änderung nachvollziehbar und Wertungen aktualisiert |
| Studierendenkreis | Mitarbeitende/Externe ausgeschlossen; freigegebene Doppelstatus-/Statuswechselregel greift |
| Freigaben | Alle aus, jede einzeln an/aus, Vorname/Alias, direkte API-Aufrufe und Aktualisierung nach Deaktivierung |
| Berechnung | Exakte Ranggrenze und knapp darunter, Monats-/Jahreswechsel, Zeitumstellung, unvollständige Intervalle und Rundung |
| Rechte | Fremde private Besuche gesperrt; Rang verändert weder Zertifikate noch Rollen oder Maschinenfreigaben |
| Oberfläche | Tastaturbedienung, mobile Darstellung, verständliche Zustände bei leerer Liste, Fehler und Fortschritt |

Bei reinen Dokumentationsänderungen `node tools/check-docs.mjs` und `git diff --check` ausführen. Bei Skriptänderungen zusätzlich die betroffenen Betriebsskripttests ausführen; bei Backend-Implementierung die oben genannten relevanten fachlichen und Berechtigungsfälle testen. Keine realen Studierendendaten in Testfixtures oder Screenshots verwenden.

Nach jedem Arbeitspaket Code, Schema, Betriebshinweise und Prüfergebnisse konsistent fortschreiben. Bei Änderungen am Installations-/Updateablauf auch die [Anleitung für Linux-Einsteiger](Installation-und-Updates.md) einschließlich Rückfragen und erwarteter Ausgaben abgleichen. Änderungen mit Datum und zentraler Version aus `version.py` oben in der Timeline ergänzen. Dort zwischen implementiert, lokal geprüft und im LXC beziehungsweise an echter Hardware abgenommen unterscheiden. Offene Entscheidungen und Nachtests konkret benennen; keine bloß geplante Funktion als fertig melden.
