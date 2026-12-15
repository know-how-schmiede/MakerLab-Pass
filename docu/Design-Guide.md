# Design-Guide

[README](../README.md) · [Projekt](MakerLab-Pass_Projektdokumentation.md) · [Betrieb](Betrieb.md) · [Roadmap](Roadmap.md) · [Timeline](Timeline.md)

**Version:** 0.6.18 · **Stand:** 15. Dezember 2026 · **Status:** Gestaltungsregeln und Designvorlagen

## Dynamische Startseitenkacheln ab 0.6.18

Die drei vorhandenen Kacheln behalten ihre Anordnung und Hierarchie. Erste Kachel: nächste drei öffentliche Termine mit Titel, Sprachkürzel, lokalem Datum/Uhrzeit, Dauer und Ort. Zweite Kachel: drei aktuelle veröffentlichte Einweisungen mit Titel, Sprachkürzel und vorhandenem Veröffentlichungsdatum. Listen ohne zusätzliche Unterkacheln, mit dezenten Trennlinien und umbrechenden langen Titeln/Orten. Leere Listen ausdrücklich in der jeweiligen Kachel erklären; Ladefehler gesondert kennzeichnen. Bestehende Anmeldeseite als Zugang zu den geschützten Übersichten verwenden. Dritte Kachel bleibt der wichtige Spam-/Junkhinweis. Keine Teilnehmernamen oder Verwaltungsdaten anzeigen. [Auswahlregeln](Konten-und-Anmeldung.md#automatische-startseitenlisten-ab-0618). Visuelle Desktop-/Mobilabnahme offen.

## Temporäre Sprachwahl im öffentlichen Kopf ab 0.6.17

Englisch überall als Ausgangssprache verwenden, einschließlich öffentlicher Startseite und Spamhinweis der Anmeldung. Sprachwahl vor Anmeldung im bestehenden dunklen Kopf als beschriftetes Auswahlfeld **Language**, Optionen **English / Deutsch** und expliziter Button **Apply language**. Optionen behalten verständliche Eigennamen. Tooltip erläutert den Sitzungsumfang und den Vorrang der gespeicherten Profilsprache nach Anmeldung. Keine automatische Umschaltung per Browsererkennung und keine ungefragte Änderung persönlicher Einstellungen.

Sprachformular und Anmeldelink in einer gemeinsamen flexiblen Gruppe anordnen; auf schmalen Bildschirmen dürfen Kopf und Gruppe umbrechen. Kontrastreiche native Auswahl und vorhandenen hell umrandeten Kopfbutton verwenden. Sprachwechsel lädt die aktuelle öffentliche Seite in der gewählten Sprache neu. Nach Anmeldung weiterhin Kontoname und Abmelden statt öffentlichem Sprachformular; dauerhafte Wahl bleibt im Profil. Spamhinweis mit bestehendem gelbem Hinweisblock und Titel erhalten, aber nur in der aktiven Sprache. [Bedienung](Sprachen.md#englisch-als-standard-und-temporäre-sprachwahl-ab-0617). Visuelle Desktop-/Mobilabnahme wegen ausgefallenem Browserzugang offen.

## Nutzerorientierte öffentliche Startseite 0.6.16

Freigegebener Entwurf: vorhandenes zweispaltiges Intro beibehalten, links deutlicher Nutzentitel **Dein Einstieg ins MakerLab.** und erklärender Fließtext, rechts bestehendes Logo auf dunkler Fläche mit Kontoaufforderung. Gelber Primärbutton **Account erstellen**, darunter gut kontrastierter weißer Anmeldelink. Technische Statuskarte und historische Entwicklungsversprechen durch Nutzerinformationen ersetzen. Keine zusätzliche Versionszeile im Hero; zentrale Version nur im Titel und Footer.

Darunter drei bestehende Kachelspalten weiterverwenden: **Persönliche Einweisungen**, **Neue Einweisungen**, **Wichtige Hinweise**. Zukünftige Datenbereiche ehrlich mit **Bald hier** und beschreibendem Platzhalter markieren. Hinweise-Kachel mit heller gelber Fläche und gelbem oberen Rand hervorheben, Spam-/Junkhinweis fett setzen. Bestehende responsive Umbrüche erhalten, Intro-Kinder dürfen schrumpfen, unten ausreichend Abstand zum Footer. Keine neue Bildmarke oder Icons erforderlich. [Bedienung](Konten-und-Anmeldung.md#öffentliche-startseite-ab-0616). Visuelle Desktop-/Mobilabnahme wegen ausgefallenem Browserzugang noch offen; keine Screenshotabnahme aus HTML-Prüfung ableiten.

## Mailtransport und öffentlicher Spamhinweis ab 0.6.15

SMTP-Auswahl um **Ohne Verschlüsselung (Relay ohne Anmeldung)** ergänzen, STARTTLS als Vorgabe erhalten. Direkt am Formular die Klartextübertragung und den Relaybetrieb ohne Zugangsdaten erläutern; Zertifikatsprüfung nur für die TLS-Modi beschreiben. Die öffentliche Anmeldeseite erhält vor den Eingabefeldern einen gelben Hinweisblock mit wichtigem Titel, ausdrücklicher Nennung von Spam/Junk und Bezug auf Bestätigungs-/Passwortmails. Beide Sprachen vor Kenntnis der Kontopräferenz sichtbar anbieten; semantisches aside mit role note, betiteltem Hinweis und lang-Attributen. Keine bestimmte Zustellung oder Ursache der Spamklassifizierung behaupten. [Bedienung](Konten-und-Anmeldung.md#wichtiger-spamhinweis-auf-der-anmeldeseite-ab-0615). Visuelle Desktop-/Mobilabnahme offen.

## Maximale Teilnehmerzahl ab 0.6.14

Bei Erstellung/Bearbeitung von Terminen ein beschriftetes Pflicht-Zahlenfeld Maximale Teilnehmerzahl mit Schrittweite 1 anbieten. Ganzzahlbereich und Schutz bereits gebuchter Plätze verständlich erläutern. Keine ungefragte Vorgabe auswählen. Maximale und bei offenen Terminen freie Plätze als kurze Detailzeilen bei der Platzzahl anzeigen, Ausgebucht zusätzlich als Text. Bei Vollbelegung Buchung für weitere Personen ausblenden; die eigene Stornierung bleibt verfügbar. In der persönlichen Tabelle die Detailbuttons vollständig lesbar halten und Kapazitäts-/Freizeilen umbrechen lassen. Unbegrenzte alte Termine ausdrücklich als bestehende Termine kennzeichnen. [Laufzeitbilder bei der Bedienung](Einweisungen.md#maximale-teilnehmerzahl-ab-0614).

## Persönliche Termintabelle ab 0.6.13

Termine im persönlichen Menü direkt nach Meine Einweisungen platzieren, mit Kalendericon und gelber aktiver Markierung. Alle Termine in einer semantischen Tabelle wie Deine Nachweise zeigen: fett gesetzter Titel mit Fassung/Ersteller als Detailzeilen, Datum/Beginn, Dauer/Ort, gebuchte Plätze, textlicher Status mit Farbergänzung und Detailbutton. Eigene Buchung/Anwesenheit unter den passenden Zellen. Keine fremden Teilnehmerlisten in dieser persönlichen Tabelle. Auf kleinen Bildschirmen beschrifteten fokussierbaren Scrollbereich und seitlichen Scrollhinweis verwenden; lange Texte dürfen umbrechen. 30 Termine je Seite mit Zurück/Weiter. Persönliches Ziel auch in den zugehörigen Details aktiv halten und Rücklink zur Tabelle anbieten. [Laufzeitbilder bei der Bedienung](Einweisungen.md#persönliches-menü-termine-ab-0613).

## Einweisungstermine ab 0.6.12

Auf der Übersicht eigenen nativen, zunächst geschlossenen Terminbereich anbieten; Direktlinks öffnen ihn. Terminkarten zeigen Fassung/Sprache, Datum und Uhrzeit, Dauer, Ort, Ersteller und gebuchte Plätze. Berechtigte Mitarbeiter sehen Teilnehmer direkt unter dem Termin; persönliche Ansichten zeigen nur eigene Buchung und Gesamtzahl. Datum/Start/Dauer im Formular bei großer Breite nebeneinander, mobil untereinander. Status immer als Text.

Gruppendurchführung führt zuerst durch die Anwesenheitsauswahl ohne Vorauswahl, danach durch eine gemeinsame Checkliste und optionale gemeinsame Notizen. Entwurf und endgültigen Abschluss klar unterscheiden, ausdrückliche Bestätigungscheckbox vor dem Primärbutton. Nach dem Abschluss Anwesende/Abwesende und ausstehende/eigene Bestätigungen erklären. Fehlende Voraussetzungen am jeweiligen Teilnehmer kennzeichnen; gültige Eingaben bei unvollständiger Abgabe erhalten. Laufzeitbilder gehören zur [Bedienungsanleitung](Einweisungen.md#persönliche-einweisungstermine-ab-0612).

## Modulauswahl im Modulzugang ab 0.6.11

Das Modul-Auswahlfeld bei einem fremden Konto nur mit veröffentlichten aktiven Modulen ohne dessen Bearbeitungshistorie füllen. Beginn eines Durchlaufs, Nachweise und anerkannte nicht gelöschte externe Zertifikate schließen das ganze Modul einschließlich anderer Sprachen/Versionen aus. Ein Eintrag je Modul, aktuelle veröffentlichte Beschriftung bevorzugt in der Teilnehmersprache. Ohne Treffer einen verständlichen Hinweis statt leerem Select/Zuweisungsbutton anzeigen. Vorhandene Pause-/Freigabebuttons und die gesonderte Präsenznachweisauswahl beibehalten. [Bedienung und Laufzeitbilder](Einweisungen.md#modulzugang-nur-unbearbeitete-module-ab-0611).

## Eigene Einweisungsaufgaben sichtbar halten, Korrektur 0.6.10

Eigene offene aktive Einweisungen als sichtbare Karte Deine offenen Einweisungen vor den Kontokarten anzeigen. Modulname, textlicher Fortschritt und Start-/Fortsetzen-Button dürfen nicht nur im geschlossenen allgemeinen Katalog stehen. Eigene Gesamtzahl und höchstens fünf Vorschauen, mit Direktlink zur geöffneten vollständigen Modulliste. Kein leerer Zusatzbereich ohne offene Aufgaben. Aktuelle gültige Nachweise, pausierte oder nicht mehr veröffentlichte Inhalte nicht als aktive eigene Verpflichtung hervorheben. Vorhandene Start-/Fortsetzen-/Sprachwahlaktionen zentral mit dem Katalog teilen. Der Katalog bleibt standardmäßig geschlossen. Eigene Lernaufgaben und Verwaltungsaufgaben bleiben eigenständige Bereiche mit eigenen Zahlen; die System-Admin-Selbsttestausnahme erhalten. [Bedienung und synthetische Laufzeitbilder](Einweisungen.md#eigene-zugewiesene-einweisungen-auf-der-übersicht-korrektur-0610).

## Datensicherung und Hiwi-Ansichten ab 0.6.10

Datensicherung als System-Admin-Ziel direkt nach Berechtigungen in der umrandeten Einstellungsnavigation. Getrennte Karten für vollständigen Download und vollständigen Ersatz. Umfang, Ausschluss der Logdateien, Vertraulichkeit der Datei und Folgen der Rücksicherung vor dem Formular nennen. Import mit beschriftetem Dateifeld, aktuellem Zieladminpasswort, wörtlicher RESTORE-Bestätigung und Pflichtcheckbox zum vollständigen Ersatz. Maximalgröße und nachfolgende Anmeldung/Mailprüfung sichtbar erklären. Neueste Zielsicherungen als geschützte Downloadbuttons, keine öffentlichen Dateilinks.

Hiwi-Kontoliste nur mit E-Mail-Suche und den Buttons Einweisungsstand ansehen sowie Chat öffnen. Keine Profildatenfilter, Namen, Bilder oder indirekten Namens-Suchtreffer. Einweisungsansicht zeigt ausschließlich E-Mail, erfolgte Nachweise und noch erforderliche persönliche Schritte; keine Verwaltungsformulare. Persönliche Aufgabenliste und Übersicht verwenden E-Mail-Bezeichnungen und reine Leseziele. Chatüberschriften, Absender und Auswahl ebenfalls mit E-Mail und neutralem Bild; eigene Profilansichten erhalten. Nur die jeweiligen Kontolesebereiche anbieten. [Aktuelle Bedienungsbilder](Datensicherung.md) und [Hiwi-Ansichten](Konten-und-Anmeldung.md#hiwi-datenschutz-ab-0610) stehen bei den Anleitungen.

## Kompakte Oberfläche ab 0.6.9

Einstellungsziele als umrandete, abgerundete Navigationsbuttons mit mindestens 44 px Höhe; aktuelles Ziel gelb und mit aria-current=page markieren. Reihenfolge: Allgemein, Berechtigungen, Einweisungsvorgaben, Zertifikate, Tätigkeiten, Stationen, E-Mail, Chat, Protokolle, Webpage. Nach Rechten ausblenden, mobil umbrechen. Vollständige Seitenwechsel bleiben normale Navigationslinks. Protokollseite: Tagesvorschau und Downloadbutton zuerst, Aufbewahrung und anfangs geschlossene Aktionsgruppen danach, Exportinformation zuletzt.

Verwaltungsfilter bei großer Desktopbreite in vier Spalten, bei mittlerer Breite drei beziehungsweise zwei, mobil eine Spalte. Suche erhält mehr Platz und steht direkt neben Anwenden/Zurücksetzen. Erläuterungen bei Bedarf aufklappbar. Mindesthöhe der Eingaben und Aktionsbuttons 44 px. Neues Konto erstellen als gelber Primärbutton mit dekorativem Person-plus-Symbol. Aktionen in den Ergebnissen als Buttons. Je Datensatz eine Spaltenzeile und eine beschreibend zugeordnete Statuszeile über die gesamte Tabellenbreite; Status möglichst einzeilig, bei langen Inhalten umbrechen. Mobile Tabellen bleiben im beschrifteten, fokussierbaren Scrollbereich.

Auf Übersicht und Meine Einweisungen verfügbare Einweisungen beziehungsweise Module standardmäßig schließen; Deine Nachweise bleibt offen und verwendet fette Einweisungstitel. Native Details-/Summary-Bedienung und automatisch öffnende Direktlinks erhalten. Die Hinweise auf der Übersicht trennen eigene ungelesene Nachrichten vom berechtigten Team-Postfach und verlinken direkt zum passenden Chat. Vorbereitete Terminfläche geschlossen und eindeutig als künftige Funktion kennzeichnen; keine tatsächlichen Einladungen oder Termine suggerieren. [Bedienung und aktuelle synthetische Bilder](Oberflaechenpruefung.md#lokale-prüfung-069-kompaktere-oberfläche).

## Verwaltungsaufgaben für persönliche Einweisungen ab 0.6.8

Eigene Aufgaben von System-Admins auf Nutzerfreigabe als Selbsttest einschließen und in Liste/Dashboard kennzeichnen. Eigene Protokollansicht zeigt einen sichtbaren Selbsttesthinweis und nach dokumentierter Durchführung einen Button Teilnahme bestätigen zur separaten Teilnehmeransicht. Normale Admin-/Mitarbeiteransichten behalten die Sperre eigener Durchführung. Matrixeintrag schützt die Ausnahme fest für System-Admins. [Bedienung und synthetische Selbsttestbilder](Einweisungen.md#eigene-einweisung-als-super-admin-testen).

Eigener Menüpunkt Persönliche Einweisungen in der Verwaltungszeile mit textlich zugänglichem Zähler, auch bei null. Die bestehende persönliche Übersicht zeigt die drei Statuszahlen und einen dauerhaften Einstieg. Die Aufgabenliste bietet drei Statuslinks, beschriftete Filter und eine Tabelle mit Teilnehmer, Modul/Sprachfassung, Status und passender Aktion. Maximal 30 Treffer je Seite; Menü-/Statuszahlen bleiben unabhängig von den Filtern. Online-Rückstände und Kontohindernisse textlich nennen; nur bereite Aufgaben mit Einweisung durchführen verlinken. Mobile Tabelle in einem beschrifteten, fokussierbaren Bereich horizontal verschieben; keine überbreite Gesamtseite. Neues Verwaltungsziel auch auf Protokollseiten aktiv markieren, Modulverwaltung dort nicht zusätzlich aktiv. [Synthetische Laufzeitbilder bei der Bedienung](Einweisungen.md#persönliche-einweisungen-auffinden-ab-068).

## Protokolleinstellungen ab 0.6.7

Tägliche Logdateien zeigen die neuesten 20 Ereignisse mit Zeit, Aktion, Ergebnis, Konto-/Stationsreferenzen und optionalen Eintragsdetails. Auf 24 rem begrenzter, fokussierbarer Scrollbereich verhindert wachsende Seitenlänge; lange Inhalte auch mobil umbrechen. Button Logdateien herunterladen führt auf eine eigene Seite mit maximal 30 Tagesdateien und Seitennavigation. Rücklink direkt zur Vorschau. Noch ausstehender Export ist textlich markiert; Aktualisierung durch Neuladen.

Bestehende Einstellungsreiter, Formularflächen und Checkboxen verwenden. Aufbewahrung als beschriftetes Zahlenfeld, Ereignisse in unabhängig per Tastatur bedienbaren Klappgruppen, Speichern ober- und unterhalb der langen Auswahl. Auf Mobilgeräten lange Aktionscodes umbrechen. Exportstatus, ausstehende Einträge und geschützte Tagesdownloads im selben Bereich. Zugang ausschließlich für System-Admins, da ganze Dateien auch geschützte Kontoaktivität enthalten. Englische/deutsche UI, Aktionscodes für die Zuordnung zur Datei unverändert lassen. Synthetische Laufzeitbilder bei der [Bedienung](Protokollierung.md), nicht als Designvorlage ablegen.

## Individuelle Admin-Lesungen ab 0.5.19

Nur bei Admin-/Super-Admin-Nachrichten an MakerLab zeigt der Teamleser seinen eigenen Status Von dir gelesen. Andere Konten bleiben bis zur eigenen sichtbaren Bestätigung ungelesen, auch bei Live-Aktualisierung. Der Absender sieht bei erster Teamlesung Von einem Teammitglied gelesen; normale Absender behalten Vom Team gelesen. Keine Bestätigung aller Konten suggerieren. Englische Entsprechungen Read by you / Read by a team member. Aktuelle Bilder in [Chat und Nachrichten](Chat-und-Nachrichten.md).

## Zweizeiliges Hauptmenü ab 0.5.18

Persönliche Funktionen in oberer Gruppe Persönlich, Verwaltungsfunktionen darunter in Verwaltung. Gruppen immer über volle Breite trennen; sichtbare kurze Gruppenbeschriftung und Trennlinie. Verwaltungsbuttons kompakter, bei normaler Desktopbreite eine Zeile je Gruppe. Mobil jede Gruppe unabhängig umbrechen; alle persönlichen Links bleiben vor der Verwaltung. Nur erlaubte Aufgaben zeigen, leere Verwaltung ausblenden. Aktive Markierung nach tatsächlicher Aufgabe und Scope: Modulverwaltung unten, eigene Einweisungen oben. Eigene und Teamnachrichten mit getrennten Hinweisen/Zählern. Aktuelle Bilder in [Konten und Anmeldung](Konten-und-Anmeldung.md).

## Klappbereiche in Meine Einweisungen, 0.5.17

Vier unabhängig bedienbare Bereiche in der Reihenfolge Nachweise, verfügbare Module, Durchläufe, Archiv. Ursprünglich erste zwei geöffnet; ab 0.6.9 nur Nachweise standardmäßig geöffnet, verfügbare Module, Durchläufe und Archiv geschlossen. Native Details-/Summary-Semantik mit sichtbarem Dreieck, Überschrift und Tastaturfokus; mindestens 44 px hohe Klickzeile. Keine gespeicherte Klapppräferenz. Direktlinks öffnen den Zielbereich, auch bei wiederholtem Klick. Aktuelle Bilder in [Einweisungen](Einweisungen.md).

## Archivhinweise ab 0.5.17

Korrektur nach Nutzerfeedback: Pflichtfeld auch im Abschnitt Modul archivieren direkt vor dessen Button. Nutzerhinweis auf Titel/Sprachfassung, Begründung und genau einen kurzen nächsten Schritt begrenzen. Maximal drei Absätze, keine doppelten allgemeinen Erklärungen oder Kontaktaufforderungen. Beide Gründe separat speichern; nach ganzer Modularchivierung den Modulgrund anzeigen. Aktuelle Bilder in [Einweisungen](Einweisungen.md).

Archivierungsgrund als beschriftetes Pflicht-Textfeld unmittelbar vor Diese Version archivieren, mit sichtbarem Hinweis auf die spätere Teilnehmeranzeige. Bei Validierungsfehler Archivabschnitt offen halten und Eingabe erhalten. Persönliche Archivhinweise im standardmäßig geschlossenen Archivbereich als gelb hinterlegte, auch textlich erkennbare Meldungen: Titel, Sprache/Version, Grund und passende nächste Aktion. Grund als Klartext mit erhaltenen Zeilenumbrüchen, lange Inhalte umbrechen. Durchläufe/Nachweise mit zusätzlicher Archivmarkierung; bisherige Nachweisgültigkeit separat erhalten. Fehlenden Ersatz und pausierten Zugang ausdrücklich benennen. Laufzeitbilder in [Einweisungen](Einweisungen.md).

## Modulfilter ab 0.5.16

Beschriftetes GET-Formular über der Modultabelle: gemeinsame Titel-/Codesuche, Sprache, Version, Status, Sortierspalte und Richtung. Bestehendes Formularraster verwenden, mobil einspaltig. Filter anwenden als primäre Aktion, Filter zurücksetzen als Link; Treffer/Gesamtzahl unmittelbar vor der Tabelle. Bei keinen Treffern verständliche Meldung in der Tabelle, Auswahl und Erstellzugang erhalten. Bedienelemente ohne JavaScript nutzbar und über Tastatur erreichbar. Laufzeitbilder in [Einweisungen](Einweisungen.md).

## Modulverwaltung ab 0.5.15

Tabellarische Übersicht mit Modulcode als Zeilenkopf, Titel, Sprachkürzel, Version, letzter Änderung, Status und eindeutig beschriftetem Bearbeiten-Button. Eine Zeile je Sprach-/Versionsfassung, keine Erstell-/Archivformulare in der Übersicht. Prominente Aktion Neues Modul erstellen führt auf eine eigene Formularseite. Seit 0.5.18 bleibt Hauptmenü Module verwalten in der Verwaltungszeile auf Liste, Formular und Editor aktiv. Tabelle mobil innerhalb eines beschrifteten, tastaturfokussierbaren Bereichs horizontal verschieben; die Seite selbst darf nicht überlaufen. Aktuelle Laufzeitbilder stehen in [Einweisungen](Einweisungen.md).

## Footer-Linkblöcke ab 0.5.14

Neben der Projektmarke zwei getrennte vertikale Linkblöcke: frei konfigurierbare Links und ganz rechts Impressum, Datenschutz, Hilfe. Ohne Unterstreichung; Hover in Akzentfarbe und sichtbare Fokusumrandung erhalten. Auf Nutzerwunsch kompakte Linkzeilen mit mindestens 26 px Höhe und Zeilenhöhe 1,5; Abstand zwischen den Blöcken unverändert. Bis 640 px die Blöcke untereinander anordnen. Lange Titel umbrechen, leeren eigenen Block ausblenden. Laufzeitbilder stehen in [Webpage und Rechtstexte](Webpage-und-Rechtstexte.md).

## Kurze Einstiegshilfe ab 0.5.13

Prominente, aber nicht blockierende Karte oberhalb der Statuskacheln auf der persönlichen Übersicht. Vier kurze Schritte, Desktop zweispaltig und mobil untereinander. Deutliche Aktion Weiter zur Übersicht zum dauerhaften Ausblenden, Hinweis auf den späteren Footer-Zugang. Die Haupthilfe verwendet dieselbe knappe Zusammenfassung; ausführlichere Abläufe bleiben auf eigenen Hilfeseiten. Keine technischen Versions-/Speicherungsdetails in den Hilfeabläufen anzeigen.

Englische Quelltexte mit deutscher Übersetzung über die vorhandene Kontosprache. Öffentliche Aufrufe bleiben englisch, bestehende deutsche Wahl erhalten. Noch nicht nutzbare Kontofunktionen nicht als direkte Aktionen anbieten; stattdessen passender Einrichtungs-/Passworthinweis. Hilfe im Footer immer anzeigen, unabhängig von den fünf frei belegbaren Links. Aktuelle synthetische Laufzeitbilder stehen in [Hilfe und erste Schritte](Hilfe-und-Erste-Schritte.md).

## Galerie-Dialog ab 0.5.12

Nativer modaler Dialog mit abgedunkeltem Hintergrund, großem eingepasstem Seitenbild und fast bildschirmfüllender mobiler Darstellung. Titel, Schließen/Zoom und untere Seitennavigation liegen außerhalb des scrollbaren Inhaltsbereichs. Innerhalb der Galerie keine Website-Menüs oder Footer anzeigen. Zoom über CSS-Klassen, Textfassung separat aufklappbar, vorhandene Dokumentinhalte unverändert.

Pfeiltasten zum Blättern, Esc und × zum Schließen. Tab-/Umschalt-Tab-Fokus im Dialog halten, danach zum aktuellen Einweisungslink beziehungsweise zur ausdrücklichen Namensbestätigung zurückgeben. Lade-/Fehlerzustände zugänglich melden, bei Verbindungsfehler Wiederholung anbieten und Schließen erlauben. Veraltete Ladeantworten nach dem Schließen verwerfen. Bereits eingegebene Bestätigungsdaten beim Aktualisieren der Übersicht erhalten. Ohne JavaScript/Dialog-Unterstützung normale Links weiter nutzbar lassen. Aktuelle synthetische Laufzeitbilder stehen in [Einweisungen](Einweisungen.md).

## Einweisungsseiten ab 0.5.11

Gut erkennbare Navigation oberhalb und unterhalb der Einweisungsinhalte, mit mindestens 44 px hohen Schaltflächen für Vorherige/Nächste Seite beziehungsweise den Abschluss des Leseschritts. Aktuelle Position als Seite X von Y; auf Mobilgeräten oberhalb der beiden Aktionen anordnen. Erste vorherige Seite deaktiviert, nicht erlaubte nächste Aktion nicht anbieten. Bereits freigeschaltete Seiten als normale Links ohne Fortschrittsänderung öffnen. Abschlussbestätigung ausdrücklich separat halten.

Bedienelemente als Einweisung benennen: weiterlesen, ansehen, herunterladen, hochladen und ersetzen. PDF nur dort verwenden, wo das Dateiformat erklärt wird. Originale Dateinamen und Inhalte nicht bearbeiten. Zoom bleibt getrennt von der Seitennavigation; Alternativtexte und zugängliche Beschriftungen lokalisieren. Aktuelle synthetische Laufzeitbilder stehen in [Einweisungen](Einweisungen.md).

## Markdown-Seiten und fünf Footer-Links ab 0.5.10

Fünf klar nummerierte Linkgruppen mit eigenen Labels für Titel, Adresse und Öffnungsart. Desktop dreispaltig innerhalb jeder Gruppe, mobil untereinander. Zwei große Markdown-Textfelder in Monospace-Schrift und jeweils eine ausdrücklich ungespeicherte Vorschau. Speichern oben und unten im langen Formular; Tastatur-Standardaktion speichert und öffnet nicht unbeabsichtigt eine Vorschau.

Öffentliche Rechtstextseiten übernehmen Wortmarke, Anmeldung beziehungsweise eigene Kontodaten und Footer. Ein H1 für den Seitentitel; Markdown-Überschriften darunter einordnen. Lange Links/Code umbrechen, Tabellen innerhalb ihres Inhaltsbereichs scrollbar. Neue Browseransichten mit Pfeil und zugänglicher Textbeschreibung kennzeichnen. Eigene Linktitel und Rechtstexte unverändert ausgeben. Aktuelle synthetische Laufzeitbilder stehen in [Webpage und Rechtstexte](Webpage-und-Rechtstexte.md).

## Optionale Avatare und Postanschrift ab 0.5.9

Ein gemeinsamer runder Avatar-Baustein für Profil und Chat: 40 px im Chatkopf/Listen, 26 px bei Nachrichtenautoren und größer im Profil. Ohne Bild zwei Initialen aus Vor- und Nachname, für den gemeinsamen MakerLab-Gesprächspartner ML. Namen daneben sichtbar lassen; Bilder und Initialen sind dekorativ, keine Ersatzbeschriftung. Fehlgeschlagene Bilder ausblenden und Initialen sichtbar machen. Vorschau im eigenen Profil lokal, mittig quadratisch und mit Hinweis auf erforderliches Speichern. Mobile Bildvorschau darf den Nachbartext nicht überdecken.

Optionale Postanschrift als eigener Formularabschnitt mit separatem Speichern und international nutzbarer Text-Postleitzahl. Keine Anschrift im Chat. Es werden keine neuen Standardbilder oder fremden Logos vorgegeben. Aktuelle synthetische Laufzeitbilder stehen in [Konten und Anmeldung](Konten-und-Anmeldung.md), keine neuen Designvorlagen.

## Hauptmenü und Profillink ab 0.5.8

Hauptmenü als umrandete, mindestens 44 px hohe Flächen mit sichtbaren Texten und passenden SVG-Linienicons gestalten. Icons bleiben für Screenreader dekorativ; Beschriftungen benennen das Ziel. Aktuellen Bereich gelb und mit aria-current markieren, Tastaturfokus deutlich zeigen. Bei kleinen Breiten flexibel umbrechen. Der Nachrichtenhinweis bleibt zusätzlich zum normalen Nachrichtenicon sichtbar. Keine externen Iconbibliotheken oder neuen Bildassets nötig.

Der eigene Name in der Titelzeile ist ein unterstrichener Link zum eigenen Profil; die zusätzliche Beschriftung „Angemeldet als“ und der Profil-Menüeintrag entfallen. Der Footer enthält Version/Beschreibung und die konfigurierten Links auf MakerLab-Homepage, Impressum und Datenschutz. Leere URLs ergeben keinen Link. Aktuelle Laufzeitbilder stehen in [Konten und Anmeldung](Konten-und-Anmeldung.md).

## Sprachen ab 0.5.4

Englisch bleibt Standard, Deutsch ist im eigenen Profil dauerhaft wählbar. Längere deutsche Beschriftungen müssen bei 390 px ohne Seitenüberlauf umbrechen; zugängliche Beschriftungen und dynamische JavaScript-Texte mit übersetzen. Gespeicherte Namen und Inhalte nicht übersetzen. Sprachwahl separat von Profildaten und Einweisungsinhalten darstellen. Aktuelle Laufzeitbilder stehen in [Sprachen](Sprachen.md); historische englische Designvorlagen bleiben erhalten.

## Titelzeile ab 0.5.3

Gemeinsame Textwortmarke mit „Safety. Skills. Making.“ darunter; rechts gelber Log-in-Button beziehungsweise angemeldeter Name, E-Mail und Sign out. Mobile Kontodaten umbrechen innerhalb der Titelzeile. Kein neues Bildasset. Im Hauptmenü erhält Messages bei ungelesenen Nachrichten zusätzlich ein gelbes Sprechblasensymbol mit Textbeschreibung für Screenreader. Aktuelle Laufzeitaufnahmen stehen in der [Oberflächenprüfung](Oberflaechenpruefung.md); die folgenden Designvorlagen bleiben historische Entwürfe.

## Bezug zur MakerLab-Homepage

Als Vorlage dient das vorhandene Projekt `technik-makerspace-website` für die Technik-MakerLab-Homepage. Gelesen wurden insbesondere `src/styles/global.css`, `src/layouts/Base.astro` und `src/pages/index.astro`. Übernommen werden der gelbe Markenakzent, die dunkle schmale Kopfzeile mit gelber Trennlinie, die helle Grundfläche, Systemschriften, großzügige Überschriften, klare Handlungsbuttons und Karten mit feinen Konturen. Die Gestaltung wird auf die Aufgaben Einweisungen, Nachweise, Ablauf und Verwaltung übertragen.

Die Startseite erklärt den Dienst und führt zur nächsten sinnvollen Handlung. Nach dem Login stehen Aufgaben und Status im Vordergrund. Die bestehende MakerLab-Pass-Bildmarke bleibt erhalten; sie wird nicht durch ein fremdes Hochschul-Logo ersetzt. Es werden keine Fotos oder weiteren Bildmotive aus dem Referenzprojekt kopiert. Die dunkle Pass-Karte ist direkt mit HTML/CSS gestaltet.

Dieser Guide enthält Gestaltungsregeln und ausschließlich Bilder, die als Designvorlagen dienen. Die „Beispielansichten“ zeigen lokale HTML-Entwürfe mit Beispieldaten. Screenshots der laufenden Anwendung gehören zur [Bedienungsbeschreibung](Konten-und-Anmeldung.md#bedienung-mit-bildschirmaufnahmen-024); lokale Prüfbilder und historische Teststände stehen unter [Oberflächenprüfungen](Oberflaechenpruefung.md). Englisch ist die Standardsprache; Deutsch folgt als zusätzliche Sprache.

## Farben und Typografie

| Token | Farbe | Verwendung |
|---|---|---|
| `--accent` | `#ffc20a` | Primäre Aktion, Trennlinie, Markierung der aktiven Navigation |
| `--accent-hover` | `#e5ad00` | Hover auf primären Aktionen |
| `--ink` | `#292927` | Text, dunkle Kopf-/Fußzeile, Pass-Karte |
| `--muted` | `#55524d` | Erläuterungen und sekundäre Beschriftungen |
| `--bg` | `#f7f6f2` | Helle Grundfläche gemäß MakerLab-Referenz |
| `--white` | `#ffffff` | Formulare und Datenkarten |
| `--line` | `#dedbd3` | Kartenkonturen und Tabellenlinien |
| `--yellow-soft` | `#fff5d6` | Handlungsbedarf und erläuternde Hinweise |
| `--green` | `#226044` | Text für gültige Nachweise, mit heller grüner Fläche |
| `--red` | `#a12c2c` | Fehler beziehungsweise gesperrte Zustände, mit heller roter Fläche |

Gelb erhält dunkle Schrift; weiße Schrift auf Gelb ist nicht vorgesehen. Status wird immer mit verständlichem Text erklärt. Rot und Grün allein dürfen keine Bedeutung tragen. Ziel sind mindestens 4,5:1 Kontrast für normalen Text und 3:1 für große Schrift beziehungsweise wichtige Bedienelemente; Kontraste beim späteren Ausbau erneut prüfen.

Die Schriftfamilie ist `system-ui, -apple-system, "Segoe UI", sans-serif`, ohne externe Font-Dienste. Fließtext ist 16 px, wichtige Einführungen 18 px, Beschriftungen und sekundäre Angaben mindestens 14 px. Hauptüberschriften skalieren bis etwa 75 px auf der öffentlichen Desktop-Startseite und werden mobil kleiner. Überschriften erhalten kompakte Zeilenhöhen; Fließtext bleibt mit etwa 1,6 gut lesbar.

Die native Desktop-App ab 0.6.0 liefert für plattformübergreifend zuverlässige Textdarstellung **Noto Sans** samt SIL-Open-Font-Lizenz offline mit. Farben und freigegebenes MakerLab-Pass-Logo bleiben übernommen. Native Einstellungen haben Readerwahl, verdeckte Schlüsseleingabe mit Zeichenzähler/Einblenden, Status und feste Speichern-/Abbrechen-Aktionen; der Inhaltsbereich kann bei geringer Höhe scrollen. Namen und Serverstatus werden als einfacher Text gesetzt. Aktuelle synthetische Ansichten: [Einstellungen](screenshots/desktop-terminal-settings.png), [Logo](screenshots/desktop-terminal-logo.png), [Person](screenshots/desktop-terminal-person.png).

## Layout und Komponenten

- Inhalt maximal 1200 px breit, zentriert; außen mindestens 32 px auf Desktop und 18 px mobil.
- Desktop-Startseite mit zweigeteiltem Einstieg: links Zweck und nächste Handlung, rechts eine beispielhafte Statuskarte. Darunter drei Schnellzugriffe und ein kurzer Ablauf.
- Teilnehmerportal mit prominenter fälliger Aufgabe, Statusübersicht, Nachweistabelle und erklärenden nächsten Schritten. Die Anerkennung eines PDFs muss klar von einem bloßen Upload getrennt bleiben.
- Interner Chat mit Gesprächsliste, Ungelesen-Zählern, chronologischen Nachrichtenblasen, Zeitstempeln und klaren Statusangaben **Sent**/**Read**. Mitarbeitende/Admins und Teilnehmende erreichen eigene Gespräche unter **Messages**; ein Link aus einer Info-Mail öffnet den zugehörigen Vorgang nach Anmeldung.
- Verwaltung mit eindeutig beschrifteten Formularfeldern und einer begleitenden Statuskarte. Vorwarnfrist, Wiederholungsfrist einer Einweisung und Versandaktivierung dürfen nicht verwechselt werden.
- Primärer Button mit gelber Fläche und dunkler Schrift; sekundäre Aktion mit Kontur. Keine Pfeile als reine Buttondekoration.
- Karten mit 4–8 px Rundung und feinen Rahmen. Schatten werden sparsam eingesetzt; der versetzte helle Hintergrund ist auf die illustrative Pass-Karte begrenzt.
- Formulare mit sichtbaren Labels, verständlichen Hilfetexten und konkreten Fehlermeldungen am Feld. Pflichtfelder und Fehler auch textlich kennzeichnen.

## Geplanter Ausbau für Studierenden Dashboard und Anwesenheitslevel

Eine separate Dashboard-Seite kann die freigegebene aktuelle Anwesenheit von Studierenden, die freiwillige Monats-Challenge und freigegebene Anwesenheitslevel darstellen. Mitarbeitende werden nicht angezeigt und ihre Stunden nicht gewertet. Die Logoanzeige des NFC-Terminals bleibt eine eigene Ansicht. Publikum und Zugang zum Dashboard sind noch festzulegen.

Im Profil drei voneinander unabhängige, zunächst ausgeschaltete Freigaben mit klaren Beschriftungen vorsehen: Anwesenheitsanzeige, Monats-Challenge und öffentliche Ranganzeige. Vorname oder Alias als Anzeigenamen erläutern. Ohne jeweilige Freigabe keine individuelle Dashboard-Zeile anzeigen. Deaktivierung muss die betreffende Anzeige aktualisieren; die Umsetzung darf keine ausgeblendeten Personendaten über die API ausliefern.

Die Monatsstunden und das kumulative Anwesenheitslevel in getrennten Bereichen zeigen. Einen Rang etwa als „Anwesenheitslevel: Maker“ beschriften; ein Fortschrittsbalken benötigt zusätzlich einen lesbaren Text zur erreichten Zeit und nächsten Stufe. Die Werte Rookie 0 h, Explorer 10 h, Maker 50 h, Veteran 150 h und Senior Maker 300 h sind noch unbestätigte Entwurfswerte. Farben oder Rangabzeichen dürfen keine Maschinenfreigabe oder bestätigte Fachkompetenz suggerieren.

Leere Listen, fehlende Freigaben, unvollständige Besuche, Ladezustände und Verbindungsausfälle verständlich darstellen. Für Entwürfe und Screenshots ausschließlich synthetische Daten verwenden. Die vorhandenen Screenshots enthalten diesen Ausbau noch nicht. Anforderungen und Prüfkriterien stehen in der [Arbeitsanweisung für Codex](Arbeitsanweisung-Codex.md).

## Verhalten und Zugänglichkeit

Das Türterminal erhält eine eigene reduzierte Oberfläche. Im Ruhezustand erscheint ausschließlich das vorhandene MakerLab-Pass-Logo, ohne Kopfzeile, Menü oder Dashboard. Nach einem Teilnehmer-Scan zeigt es gut lesbar, welche Zertifikate gültig, abgelaufen oder erforderlich und noch nicht vorhanden sind; Namen bleiben öffentlich standardmäßig ausgeblendet. Anschließend kehrt es zur reinen Logoanzeige zurück. Die Anzeigedauer ist noch festzulegen.

Ein Mitarbeiter-Scan bietet optional eine Anmeldung an. Das Terminal-Dashboard enthält ausschließlich Benutzersuche, Zertifikatsansicht, Zertifikatsbestätigung und Abmeldung. Es gibt dort keine Navigation zu den übrigen Verwaltungsfunktionen oder zum Chat. Der vollständige Verwaltungszugang wird über einen gesonderten Link am Arbeitsplatz-PC genutzt; die Terminalrechte müssen zusätzlich serverseitig durchgesetzt werden. Abmeldung und Inaktivitätsablauf entfernen Personendaten und führen zum Logo zurück. Anmeldemethode, Zeitlimit und Bedienung weiterer Scans während einer Sitzung sind noch offen.

Ab etwa 1000 px werden zweispaltige Anwendungsbereiche untereinander angeordnet. Unter 640 px wechseln die Schnellzugriffe und Formularfelder auf eine Spalte; die Hauptnavigation wird zu einem aufklappbaren Menü. Eine breite Nachweistabelle darf innerhalb ihres eigenen Bereichs horizontal scrollen, aber nicht die gesamte Seite verbreitern.

Alle wichtigen Aufgaben sind per Tastatur erreichbar. Fokus wird mit dunkler Kontur und gelbem Außenrand sichtbar. Interaktive Ziele sind mindestens etwa 44 px hoch. Ein Sprunglink führt direkt zum Inhalt. Statusrückmeldungen verwenden einen zugänglichen Live-Bereich. Ein Passwortfeld zeigt niemals das gespeicherte SMTP-Geheimnis an. Der echte Backendzugriff wird serverseitig kontrolliert; sichtbare Navigation ersetzt keine Berechtigungsprüfung.

Im Chat werden Nachrichten erst nach sichtbarer Anzeige im aktiven Gespräch als gelesen bestätigt; Hintergrundaktualisierung und Gesprächsliste verändern diesen Status nicht. Neue Nachrichten und Lesestatus sind auch für Bildschirmleseprogramme verständlich anzukündigen. Mobil führt die Gesprächsliste in eine eigene Gesprächsansicht; Eingabefeld und Sendeaktion bleiben erreichbar. Die Backend-Einstellung für die Ungelesen-Frist wird in Minuten mit verständlicher Daueranzeige beschriftet und von der Zertifikatsvorwarnung in Tagen getrennt dargestellt.

Im späteren Produkt erhalten Teilnehmende keine Administrationslinks. Die Entwurfsnavigation erlaubt den Wechsel zwischen Beispielrollen lediglich für den Designvergleich. Die Entwurfsmarkierung wird im echten Portal durch den tatsächlichen Anwendungszustand ersetzt. Versionsangaben werden aus der zentralen Projektversion abgeleitet; die lokalen statischen Entwürfe sind auf 0.0.0 datiert.

## Beispielansichten

Die vorhandenen Screenshots zeigen Startseite, Teilnehmerportal und Mail-Konfiguration vor der Chat- und Terminal-Erweiterung. Eigene Chat- und Terminalansichten sowie die neue Backend-Einstellung sind als Gestaltungsvorgaben oben aufgenommen und noch nicht als HTML-Entwurf oder Screenshot umgesetzt.

### Öffentliche Startseite

Zweck, nächste Handlung und ein anschaulicher Trainingsstatus greifen die Struktur der MakerLab-Homepage auf. Eine Nutzungsfreigabe wird nicht als Türberechtigung dargestellt.

![Startseite als Desktop-Designentwurf](screenshots/startseite-desktop.png)

[HTML-Entwurf öffnen](design/index.html) · [PNG in Originalgröße](screenshots/startseite-desktop.png)

### Teilnehmerportal

Die bevorstehende Verlängerung steht vor der Tabelle. Anerkannte Nachweise, erforderliche Aufsicht und noch ungeprüfte Uploads werden getrennt bezeichnet. Der Beispieldatensatz ist auf den 1. Dezember 2026 bezogen.

![Teilnehmerportal als Desktop-Designentwurf](screenshots/teilnehmerportal-desktop.png)

[HTML-Entwurf öffnen](design/dashboard.html) · [PNG in Originalgröße](screenshots/teilnehmerportal-desktop.png)

### Backend für Mail und Erinnerungen

SMTP-Einstellungen, Vorwarnfrist, lokale Versandzeit und Zeitzone werden gemeinsam gezeigt. Die Statuskarte erklärt Versandaktivierung und Queue. Die Testaktion im Entwurf ist nur eine lokale Rückmeldung und führt keine Verbindung zum Mailserver aus. Die spätere echte Testmail benötigt zusätzlich eine angegebene Empfängeradresse, Berechtigungsprüfung und ein Audit-Ereignis.

![Backend für Mail und Ablaufbenachrichtigungen als Designentwurf](screenshots/mail-backend-desktop.png)

[HTML-Entwurf öffnen](design/mail-settings.html) · [PNG in Originalgröße](screenshots/mail-backend-desktop.png)

### Mobile Startseite

Die 390 px breite Ansicht ordnet Inhalt, Pass-Karte und Schnellzugriffe untereinander an. Das Menü bleibt erreichbar; Texte und Statusangaben bleiben im Bildschirm.

<img src="screenshots/startseite-mobil.png" alt="Mobile Startseite als Designentwurf bei 390 Pixel Breite" width="390">

[Mobile PNG in Originalgröße](screenshots/startseite-mobil.png)

## Lokale Vorschau und reproduzierbare Screenshots

Die HTML-Dateien lassen sich direkt öffnen. Für die reproduzierbare Browserprüfung mit Node.js und Chrome:

```bash
node tools/preview-server.mjs
```

Die lokale Vorschau liegt unter `http://127.0.0.1:8765/docu/design/index.html`. In einer zweiten Konsole:

```bash
node tools/capture-design.mjs
```

Der Screenshot-Generator verwendet eine eigene temporäre Chrome-Sitzung, rendert alle drei Desktopansichten und die mobile Startseite und überschreibt die entsprechenden PNGs unter `docu/screenshots/`. Unter anderen Systemen `CHROME_BIN` auf die lokale Chrome-/Chromium-Programmdatei setzen. Er prüft zusätzlich fehlende Bilder, horizontale Seitenüberläufe in allen drei mobilen Layouts und die lokale Rückmeldung des Mailformulars. Es gibt keine echten SMTP-Aufrufe oder Speicherung von Zugangsdaten. Die Vorschau wird mit Strg+C beendet und dient nicht als Produktionsserver.

Noch offen sind Tests mit realen Bildschirmleseprogrammen, vollständigen Fehlerzuständen und echten Backenddaten. Designentwürfe und Screenshots ersetzen diese spätere Anwendungsabnahme nicht.
