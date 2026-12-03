# Design-Guide

[README](../README.md) · [Projekt](MakerLab-Pass_Projektdokumentation.md) · [Betrieb](Betrieb.md) · [Roadmap](Roadmap.md) · [Timeline](Timeline.md)

**Version:** 0.2.4 · **Stand:** 3. Dezember 2026 · **Status:** Gestaltungsentwürfe, Backend-Statusseite und lokal geprüfte Kontooberflächen

## Bezug zur MakerLab-Homepage

Als Vorlage dient das vorhandene Projekt `technik-makerspace-website` für die Technik-MakerLab-Homepage. Gelesen wurden insbesondere `src/styles/global.css`, `src/layouts/Base.astro` und `src/pages/index.astro`. Übernommen werden der gelbe Markenakzent, die dunkle schmale Kopfzeile mit gelber Trennlinie, die helle Grundfläche, Systemschriften, großzügige Überschriften, klare Handlungsbuttons und Karten mit feinen Konturen. Die Gestaltung wird auf die Aufgaben Einweisungen, Nachweise, Ablauf und Verwaltung übertragen.

Die Startseite erklärt den Dienst und führt zur nächsten sinnvollen Handlung. Nach dem Login stehen Aufgaben und Status im Vordergrund. Die bestehende MakerLab-Pass-Bildmarke bleibt erhalten; sie wird nicht durch ein fremdes Hochschul-Logo ersetzt. Es werden keine Fotos oder weiteren Bildmotive aus dem Referenzprojekt kopiert. Die dunkle Pass-Karte ist direkt mit HTML/CSS gestaltet.

Die Aufnahmen unter „Beispielansichten“ zeigen die lokalen HTML-Entwürfe mit Beispieldaten. Die folgenden Abschnitte zur installierbaren Startseite und zum LXC-Teststand zeigen dagegen die tatsächliche Flask-Anwendung. Englisch ist die Standardsprache; Deutsch folgt als zusätzliche Sprache.

## Erste installierbare Startseite

Die Flask-Startseite in `makerlab_pass/templates/index.html` und `makerlab_pass/static/site.css` verwendet die vorhandene Bildmarke, Farbwelt und Systemschriften. Sie zeigt die Version aus `version.py`, den Betriebsmodus und die tatsächliche Datenbank-/Release-Bereitschaft. Ab 0.2.0 führt die Statusseite zur tatsächlich implementierten Anmeldung; Einweisungen, Zertifikate, Chat und Anwesenheit bleiben als spätere Schritte gekennzeichnet. Die bisherigen Vorschau-Screenshots unterhalb dieses Dokuments zeigen weiterhin die getrennten Designentwürfe.

Die folgenden beiden Aufnahmen zeigen die lokal gestartete Anwendung mit Testdatenbank, keine bereits abgenommene LXC-Installation:

![Installationsseite auf dem Desktop](screenshots/installation-desktop.png)

![Installationsseite auf dem Mobilgerät](screenshots/installation-mobil.png)

Bei laufender lokaler Anwendung lassen sich diese Bilder mit `node tools/capture-runtime.mjs` erneuern. Standardadresse ist `http://127.0.0.1:8766`; abweichende Adresse über `PREVIEW_URL`, Chrome-/Chromium-Pfad über `CHROME_BIN` setzen. Der Test prüft HTTP-Erfolg, Version, Bereitschaft, Bilder und horizontale Überläufe bei 1440 und 390 Pixeln.

## Kontooberflächen in 0.2.0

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

Anmeldung, Registrierung, Kontoübersicht, Profil, Benutzerverwaltung und Einstellungen verwenden die vorhandene Farbwelt, Systemschrift, beschriftete Formularfelder und Tastaturfokus. Die tatsächlich laufende Flask-Anwendung wurde mit synthetischen Konten lokal bei 1440 und 390 Pixeln geprüft, einschließlich Anmeldung im Browser, Studiengangsfilter, Versionstitel und horizontalem Seitenüberlauf. Diese Aufnahmen sind keine LXC- oder SMTP-Abnahme. Die nachfolgenden historischen Nutzeraufnahmen bleiben getrennt.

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
