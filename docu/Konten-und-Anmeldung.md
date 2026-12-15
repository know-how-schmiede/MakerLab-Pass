# Konten und Anmeldung

[README](../README.md) · [Roadmap](Roadmap.md) · [Arbeitsanweisung](Arbeitsanweisung-Codex.md) · [Datenbank](Datenbank.md) · [Betrieb](Betrieb.md) · [Timeline](Timeline.md)

**Version:** 0.6.18 · **Stand:** 15. Dezember 2026 · **Status:** Rollenwahl, Profillink und Avatar-Anzeige im Chat/Profil bestätigt; weitere Funktions-/Betriebsabnahme offen

## Automatische Startseitenlisten ab 0.6.18

Vor der Anmeldung zeigen die ersten beiden Kacheln automatisch jeweils höchstens drei vorhandene Einträge. **Upcoming personal instruction / Anstehende persönliche Einweisungen** enthält die nächsten drei geplanten Termine in zeitlicher Reihenfolge: Titel, Inhaltssprache, Datum/Uhrzeit in Europe/Berlin, Dauer und Ort. Vergangene, abgesagte und abgeschlossene Termine sowie Entwürfe und archivierte Module/Versionen erscheinen nicht. Ohne passende Termine steht eine ausdrückliche Leermeldung in der Kachel.

**New training / Neue Einweisungen** enthält die drei zuletzt veröffentlichten aktuellen Einweisungen aktiver Module, einmal pro Modul. Bevorzugt wird die ausgewählte Oberflächensprache, danach Englisch, danach eine vorhandene andere Inhaltssprache. Aktuelle Versionsnummer je Sprache berücksichtigen und die ausgewählten Veröffentlichungen nach Veröffentlichungszeit absteigend ordnen; ältere Veröffentlichungen ohne Datumsangabe zuletzt. Entwürfe und archivierte Inhalte erscheinen nicht. Titel bleiben im Original, Sprachkürzel sind sichtbar. Ohne veröffentlichte Einweisungen zeigt auch diese Kachel eine Leermeldung.

Die Listen aktualisieren sich bei jedem Seitenaufruf. Anmeldelinks führen anschließend zu den geschützten Übersichten; die öffentliche Vorschau bestätigt keine persönliche Buchbarkeit oder Modulzuweisung. Teilnehmer und interne Notizen erscheinen nicht. Bei einer Ladefehlfunktion steht eine Verfügbarkeitsmeldung statt einer falschen Leermeldung. Die dritte Kachel behält den wichtigen Spam-/Junkhinweis. Englisch bleibt Standard; die temporäre Sprachwahl gilt für Beschriftungen und Meldungen. [Prüfstand](Oberflaechenpruefung.md#lokale-prüfung-0618-startseitenlisten-und-100-logeinträge).

## Öffentliche Sprache und Anmeldung ab 0.6.17

Ohne bewusste Auswahl sind Startseite, Anmeldung, Registrierung und Hilfe durchgängig englisch. Besucher können im Kopf **Language** auf **Deutsch** stellen und **Apply language** wählen. Danach bleiben diese öffentlichen Seiten für die aktuelle Sitzung deutsch; **English** stellt sie wieder zurück. Der Spam-/Junkhinweis der Anmeldung wird in derselben Sprache angezeigt. Die Kachelaufteilung, Registrierung und der wichtige Hinweis aus 0.6.16 bleiben bestehen.

Bei der Anmeldung übernimmt MakerPass die gespeicherte Profilsprache; die temporäre Auswahl wird dabei gelöscht. Neue Konten beginnen mit Englisch. Eine dauerhafte Änderung erfolgt im eigenen Profil unter **Interface language / Oberflächensprache**. Für eine Prüfung des englischen Standards eine neue private Browsersitzung ohne vorherige Sprachwahl öffnen. [Sprachregeln und Prüfstand](Sprachen.md#englisch-als-standard-und-temporäre-sprachwahl-ab-0617). Auf dem echten Server noch nicht abgenommen.

## Öffentliche Startseite ab 0.6.16

Vor der Anmeldung begrüßt **Dein Einstieg ins MakerLab.** neue Nutzer. Der Einführungstext erklärt Online-Einweisungen, Buchung persönlicher Einweisungstermine, Nachweise und deren Gültigkeit sowie Nachrichten an das MakerLab-Team. Im dunklen Kasten mit dem bestehenden Logo führt **Account erstellen** direkt zur vorhandenen Registrierung /register. **Schon registriert? Anmelden** sowie der Anmeldebutton im Kopf führen zu /login. Die sichtbare Version steht dezent im Footer; die Titelzeile enthält ebenfalls die zentrale Projektversion.

Unter **Aktuelles aus dem MakerLab** stehen genau drei Kacheln: **Persönliche Einweisungen**, **Neue Einweisungen** und **Wichtige Hinweise**. Die ersten beiden sind mit **Bald hier** gekennzeichnet und erklären, dass später Termine beziehungsweise neue Einweisungen erscheinen. In 0.6.16 werden dort keine tatsächlichen Termine, personenbezogenen Buchungen oder Einweisungslisten geladen. Die dritte, gelb hervorgehobene Kachel bittet bereits jetzt um Kontrolle des Spam-/Junkordners für Bestätigungs-E-Mails und Passwortlinks. Die spätere Datenanbindung bleibt eine eigene Erweiterung.

Die öffentliche Startseite ist wie im freigegebenen Textentwurf deutsch. Bestehende Kontosprachen und die anderen öffentlichen Konto-/Hilfeseiten behalten ihr bisheriges Verhalten. Nach Anmeldung führt / weiterhin zur persönlichen Übersicht. Zum Prüfen der neuen öffentlichen Startseite daher abmelden oder ein privates Browserfenster verwenden. HTML, Links, Hinweis, Version und Sprachabgrenzung lokal geprüft; visuelle Desktop-/Mobilabnahme und reales Serverupdate noch offen.

## Spamhinweis 0.6.15 auf dem Produktionsserver ausgeliefert

Lesende HTTPS-Prüfung am 15. Dezember 2026 bestätigt HTTP 200, Version 0.6.15 sowie den deutsch-/englischsprachigen Spam-/Junkhinweis im öffentlichen HTML von /login. Nutzer bestätigt tatsächlichen Mail-Empfang. Visuelle Desktop-/Mobilabnahme und der tatsächliche Ablageordner bleiben offen; aus HTML-Prüfung keine Screenshotabnahme ableiten. Die folgenden ursprünglichen lokalen Prüfstände bleiben als Verlauf erhalten.

## Wichtiger Spamhinweis auf der Anmeldeseite ab 0.6.15

Vor den Zugangsfeldern steht ein gelb hinterlegter, als Hinweis ausgezeichneteter Block **Wichtig / Important**. Er bittet auf Deutsch und Englisch ausdrücklich darum, Spam- oder Junkordner nach Bestätigungs-E-Mails und Passwortlinks von MakerLab Pass zu durchsuchen. Beide Sprachen sind bewusst schon vor der Anmeldung sichtbar, bevor eine persönliche Sprachwahl bekannt ist. Die bestehende Kontosprachwahl und die englische öffentliche Oberfläche bleiben bestehen. Der Hinweis behauptet keine garantierte Zustellung und keine bereits nachgewiesene Spamklassifizierung des neuen Servers. Nutzer meldet Spamablage bei NeoFab und erwartet sie auch bei MakerPass.

Öffentliches Rendering und Position vor dem Passwortfeld lokal geprüft. Visuelle Desktop-/Mobilprüfung wegen technischer Störung der Browsersteuerung offen; echtes Backendupdate und Nutzerabnahme des Hinweises ebenfalls offen. [SMTP-Modus und Prüfplan](E-Mail-und-Zertifikate.md#smtp-relay-ohne-verschlüsselung-ab-0615).

## Hiwi-Datenschutz ab 0.6.10

Auf Nutzerfreigabe zeigt die Rolle **Hiwi** bei anderen zugänglichen Konten nur die **E-Mail-Adresse** als persönliche Profilangabe. Vor-/Nachname, Geburtsdatum, Telefonnummer, Postadresse, Profilbild und Organisations-/Studienangaben werden nicht angezeigt. Unter **Konten** nur nach E-Mail suchen; der Button **Einweisungsstand ansehen** führt zur beschränkten Ansicht mit **Erfolgte Einweisungen** und **Persönliche Einweisung noch erforderlich**. Dort stehen Titel, Sprachfassung, Abschluss-/Gültigkeitsdaten beziehungsweise offener persönlicher Schritt. Protokollnotizen und andere Profildaten werden darüber nicht geöffnet.

![Hiwi-Kontoliste nur mit E-Mail und erlaubten Aktionen, synthetischer Desktoptest](screenshots/backup-hiwi-hiwi-konten-desktop.png)

[Hiwi-Konten mobil](screenshots/backup-hiwi-hiwi-konten-mobil.png).

![Erfolgte und noch persönlich erforderliche Einweisungen ohne fremde Profildaten, synthetischer Mobiltest](screenshots/backup-hiwi-hiwi-einweisungen-mobil.png)

[Einweisungsstand am Desktop](screenshots/backup-hiwi-hiwi-einweisungen-desktop.png) · [Persönliche Aufgabenliste am Desktop](screenshots/backup-hiwi-hiwi-aufgaben-desktop.png) · [Aufgabenliste mobil](screenshots/backup-hiwi-hiwi-aufgaben-mobil.png). **Chat öffnen** bleibt verfügbar, wenn das betreffende Konto die normalen Chatbedingungen erfüllt. Im Team-Postfach werden fremde Konten und Absender mit E-Mail und neutralem Bild bezeichnet. Eigene Profildaten und die eigene Profilbearbeitung bleiben erhalten.

Die feste Hiwi-Grenze gilt serverseitig auch für direkte URLs und für bereits gespeicherte großzügigere Berechtigungsmatrizen. Sensible fremde Konto-/Karten-/Zertifikats-/Besuchsverwaltung, Mailqueue und Einweisungsänderungen sind für Hiwis fest gesperrt. Chat- und Einweisungseinsicht sind fest freigegeben; der konfigurierbare Kontolesebereich gilt weiter und geschützte System-Admin-Konten bleiben geschützt. Eine bloße Einweisungseinsicht berechtigt nicht zur Durchführung. Normale Mitarbeiter und Admins behalten ihre bisherigen fachlichen Rechte. Reale Übernahme und Abnahme der neuen Hiwi-Ansicht offen.

## Kompakte Kontenverwaltung und Einstellungen ab 0.6.9

**Neues Konto erstellen** steht als gelber Button mit Person-plus-Symbol direkt unter der Seitenüberschrift. Die Filter zeigen am großen Desktop bis zu vier Auswahlfelder nebeneinander; mobil stehen sie untereinander. **Name oder E-Mail suchen** erhält die breite untere Zeile direkt neben **Filter anwenden** und **Filter zurücksetzen**. Die Filterhilfe ist anfangs geschlossen; Studiengang bleibt abhängig von der Personengruppe auswählbar.

Ergebnisse bestehen aus zwei zusammengehörigen Zeilen: oben Name, E-Mail, Zugehörigkeit, Organisation, Rolle und Aktionsbuttons; darunter Status, E-Mail-Bestätigung und gegebenenfalls der Grund für einen nicht verfügbaren Chat über die volle Breite. **Konto öffnen** und **Chat öffnen** sind klar erkennbare Buttons. Lange Statusangaben dürfen umbrechen; auf schmalen Geräten wird nur die Tabelle horizontal verschoben.

![Kompakte Filter, Kontoanlage und zweizeilige Ergebnisse, synthetischer Desktoptest](screenshots/ui-cleanup-konten-desktop.png)

[Kontenverwaltung mobil](screenshots/ui-cleanup-konten-mobil.png). Unter **Einstellungen** sind die Ziele als umrandete Buttons erkennbar, das aktuelle Ziel gelb. Reihenfolge nach grundlegender Konfiguration, Fachregeln, Infrastruktur und Diagnose: **Allgemein → Berechtigungen → Einweisungsvorgaben → Zertifikate → Tätigkeiten → Stationen → E-Mail → Chat → Protokolle → Webpage**. Sichtbar bleiben ausschließlich erlaubte Ziele. [Aktuelle Einstellungsansicht](screenshots/ui-cleanup-protokolle-desktop.png).

## NFC-Kartenzuordnung ab 0.5.21

Nach Kontosuche und **Konto öffnen** bietet der Abschnitt **NFC-Karten** zusätzlich **NFC-Karte scannen** an. Sicherheitsabfrage bei bestehenden Karten; Ersatz erfolgt erst nach Scan, Prüfung und ausdrücklichem Speichern. Mitarbeitende dürfen bis zu drei aktive Karten haben, andere Personen eine. Maßgeblich ist die Personengruppe, nicht die Rolle. Der neue Verwaltungseintrag **NFC-Karten verwalten** zeigt Karten mit Konto-/Statusfilter, Suche und Sperren/Aktivieren; Bezeichnungen werden auf der jeweiligen Kontokartenseite bearbeitet. Das vorhandene NFC-Matrixrecht und der Kontozugriff gelten weiterhin. [Einrichtung, Readerkopplung, Browserbilder und offener Hardwareprüfplan](NFC-und-Anwesenheit.md#scan-im-benutzerkonto-ab-0521).

## Persönliche und Verwaltungsmenüs ab 0.5.18

Das Hauptmenü trennt zwei beschriftete Zeilen:

| Oben: Persönlich | Unten: Verwaltung, nach Berechtigung |
| --- | --- |
| Übersicht | Konten |
| Meine Einweisungen | Module verwalten |
| Zertifikate | Zertifikatsprüfung |
| Gültigkeit für eigene Nachweise | Fristenübersicht für Teilnehmende |
| Eigene Anwesenheit | Besuchsübersicht für Teilnehmende |
| Persönliche Nachrichten mit dem MakerLab | Gemeinsames Team-Postfach |
| | Einstellungen |

Die Verwaltungszeile erscheint nur, wenn mindestens eine ihrer Funktionen freigegeben ist. Auch berechtigte Hiwis/Mitarbeitende sehen ausschließlich ihre erlaubten Aufgaben. Teilnehmende haben nur die obere Zeile. Auf schmalen Bildschirmen können beide Gruppen intern umbrechen; persönliche Funktionen bleiben vor der Verwaltung.

![Persönliche Funktionen oben, Verwaltung darunter, synthetischer Admin-Desktoptest](screenshots/navigation-admin-desktop.png)

**Module verwalten** markiert jetzt den eigenen Eintrag in der Verwaltungszeile; **Meine Einweisungen** bezeichnet die eigenen Lerninhalte. **Gültigkeit**, **Anwesenheit** und **Nachrichten** oben öffnen persönliche Ansichten. Die drei entsprechenden Verwaltungseinträge öffnen die Teamansichten. Die aktive Markierung folgt jeweils dem tatsächlichen Bereich. Beim Zurückgehen im persönlichen Chat bleibt die persönliche Ansicht erhalten; der Wechsel zum Team-Postfach ist weiterhin möglich.

Persönliche Nachrichten und Team-Postfach zeigen getrennte Ungelesen-Zähler. Lesen eines persönlichen Gesprächs verändert den Teamzähler nicht und umgekehrt. Lesen bleibt an die bisherigen sichtbaren, fokussierten Nachrichten gebunden; ein Menüaufruf allein bestätigt keine Nachricht.

![Teilnehmende ohne Verwaltungszeile, synthetischer Mobiltest](screenshots/navigation-teilnehmer-mobil.png)

Weitere Ansichten: [Admin mobil](screenshots/navigation-admin-mobil.png), [Teilnehmende Desktop](screenshots/navigation-teilnehmer-desktop.png), [Module Desktop](screenshots/navigation-module-desktop.png), [Module mobil](screenshots/navigation-module-mobil.png), [Mitarbeitende Desktop](screenshots/navigation-staff-desktop.png), [Mitarbeitende mobil](screenshots/navigation-staff-mobil.png), [Englisch Desktop](screenshots/navigation-english-desktop.png), [Englisch mobil](screenshots/navigation-english-mobil.png). Synthetische Konten und Testinhalte, keine reale Installation verändert. Schema bleibt 0016; reale Übernahme und Nutzerabnahme offen.

## Erste Schritte und Hilfe ab 0.5.13

Die persönliche Übersicht zeigt beim ersten Aufruf nach Anmeldung eine kurze Einstiegskarte. **Weiter zur Übersicht** blendet sie dauerhaft für das eigene Konto aus; der feste **Hilfe**-Link im Footer bleibt erreichbar. Englischer Standard und deutsche Übersetzung folgen der vorhandenen Profil-Sprachwahl. Hauptseite bewusst kurz, zusätzliche Ablaufhilfen zu Profil/Sprache, Einweisungen und Nachrichten. Kontofreigabe und Pflichtpasswortwechsel behalten ihre bisherigen Grenzen. [Bedienung und aktuelle Bilder](Hilfe-und-Erste-Schritte.md). Schema jetzt 0014, reale Übernahme/Abnahme offen.

## Nutzerbestätigung: Profillink und Avatar-Anzeige

Am 5. Dezember 2026 bestätigt der Nutzer, dass der Profillink funktioniert und das Avatar-Bild im Chat sowie auf der Profilseite angezeigt wird. Eine genaue installierte Version, Revision oder neue Schemaausgabe wurde dabei nicht genannt. Diese Bestätigung betrifft die genannten Funktionen; daraus keine Abnahme weiterer Profil-/Datenschutz-/Löschfunktionen ableiten. Die neue Einweisungsnavigation ist als Version 0.5.11 beauftragt, ihre reale Übernahme/Abnahme bleibt offen. [Aktueller Einweisungsablauf](Einweisungen.md).

## Webpage-Einstellungen ab 0.5.10

Unter **Einstellungen → Webpage** stehen System-Admins jetzt fünf freie Footer-Links mit Titel, URL und Öffnungsart sowie je ein Markdown-Feld für Impressum und Datenschutz zur Verfügung. Die beiden öffentlichen Rechtstextseiten kommen zusätzlich zu den fünf Links hinzu. Vorschau ohne Speicherung, bisherige externe URLs erhalten und veraltete Formulare abweisen. [Bedienung mit aktuellen Bildern](Webpage-und-Rechtstexte.md). Die nachstehenden früheren Webpage-Aufnahmen zeigen den Stand 0.5.8.

## Profilbild und Postanschrift (Erweiterung 0.5.9)

Über den eigenen Namen in der Titelzeile **Mein Profil** öffnen. Unter **Profilbild** ein PNG-, JPEG- oder WebP-Bild auswählen. Die lokale Vorschau zeigt den mittigen quadratischen Ausschnitt; erst **Profilbild speichern** übernimmt ihn dauerhaft. Zulässig sind unbewegte Bilder bis **4 MiB und 16 Megapixel**. Die Anwendung speichert ein 256×256-PNG ohne ursprüngliche Metadaten wie GPS-Position, Kameraangaben oder Dateinamen. Es wird kein externes Bildkonto verwendet.

Ein anderes Bild auswählen und speichern ersetzt das bisherige. **Profilbild entfernen** löscht die gespeicherten Bilddaten; danach erscheinen die Initialen aus Vor- und Nachname, etwa **AE** für Alex Example. Das gilt auch für Konten, die noch nie ein Bild hatten. Bei einem fehlgeschlagenen Bildabruf blendet die Oberfläche das Bild aus und zeigt ebenfalls die Initialen. Ein anderer bereits geöffneter Chat übernimmt Änderungen beim Neuladen.

Im Team-Postfach erscheinen Nutzerbilder in der Chatliste, im Gesprächskopf und bei der Auswahl eines Nutzers. Einzelne Nachrichten zeigen das Bild oder die Initialen des tatsächlichen Autors. Der gemeinsame Gesprächspartner bleibt für Nutzer **MakerLab mit ML**. Bilder sind nur nach Anmeldung und mit eigenem, passendem Kontolese- oder tatsächlichem Chatverlaufszugriff abrufbar. Ein Fremdkonto kann das eigene Bildformular nicht zum Ändern fremder Bilder verwenden. Ein Erreichbarkeits-/Onlinestatus ist nicht Teil dieser Erweiterung.

Unter **Postanschrift (optional)** lassen sich **Straße und Hausnummer, Adresszusatz, Postleitzahl, Ort und Land** speichern. Führende Nullen und internationale Postleitzahlen bleiben als Text erhalten. **Postanschrift speichern** ist unabhängig von Profil-, Sprach- und Bildänderungen. Zum Entfernen sämtliche Adressfelder leeren und speichern. Die Adresse ist nur im eigenen Profil und für Teammitglieder mit den bestehenden Kontoleserechten unter **Konto öffnen** sichtbar; dort wird sie schreibgeschützt angezeigt. Sie erscheint weder im Chat noch auf öffentlichen Seiten.

![Profilbild auswählen und vor dem Speichern lokal ansehen, synthetischer Desktoptest](screenshots/avatar-vorschau-desktop.png)

![Gemeinsamer MakerLab-Chat mit persönlichen Autorenbildern, synthetischer Desktoptest](screenshots/avatar-chat-user-desktop.png)

Weitere lokale Bilder: [Initialen Desktop](screenshots/avatar-initialen-desktop.png), [Initialen mobil](screenshots/avatar-initialen-mobil.png), [Vorschau mobil](screenshots/avatar-vorschau-mobil.png), [Profil mit Anschrift Desktop](screenshots/avatar-profil-desktop.png), [Profil mit Anschrift mobil](screenshots/avatar-profil-mobil.png), [Team-Chat Desktop](screenshots/avatar-chat-team-desktop.png), [Team-Chat mobil](screenshots/avatar-chat-team-mobil.png), [Nutzer-Chat mobil](screenshots/avatar-chat-user-mobil.png), [Bild entfernt Desktop](screenshots/avatar-entfernt-desktop.png), [Bild entfernt mobil](screenshots/avatar-entfernt-mobil.png).

Schema jetzt **0013**, Projektversion **0.5.9** gemäß Nutzervorgabe. Bestehende Konten beginnen beim ersten Upgrade ohne Avatar und ohne Anschrift. Reale Übernahme und Benutzerabnahme offen; die Bilder zeigen ausschließlich synthetische Testkonten.

## Profil, Hauptmenü und Footer (0.5.8)

Der eigene **Name rechts in der Titelzeile** öffnet das eigene Profil einschließlich Sprachwahl und Passwortänderung. „Angemeldet als“ und der separate Menüpunkt „Mein Profil“ entfallen. E-Mail und Abmelden bleiben daneben sichtbar. Auch beim Bearbeiten eines fremden Kontos führt der Name zum eigenen Profil. Bei noch offenem Pflichtpasswortwechsel bleibt zuerst dieser Schritt erforderlich.

Das Hauptmenü zeigt beschriftete Schaltflächen mit passenden Linienicons; der aktuelle Bereich ist gelb hervorgehoben. Mobil umbrechen die Einträge. Neue Chatnachrichten erscheinen weiterhin mit zusätzlichem Symbol und Zähler bei Nachrichten.

Als **System-Admin → Einstellungen → Webpage** die vollständigen HTTP-/HTTPS-Adressen für **MakerLab-Homepage**, **Impressum** und **Datenschutz** eintragen und **Einstellungen speichern** wählen. Die drei Links werden dauerhaft gespeichert und im Footer sowohl öffentlich als auch nach Anmeldung angezeigt. Ein leeres Feld blendet den zugehörigen Link aus. Bestehende externe Seiten verwenden; diese Funktion erstellt keine Rechtstexte. Die Beispieladressen in den folgenden Bildern sind synthetisch und keine Betriebsvorgabe.

![Webpage-Einstellungen mit drei Footer-Links, synthetischer Desktoptest](screenshots/webpage-einstellungen-desktop.png)

![Menü, verlinkter Benutzername und Footer im synthetischen Mobiltest](screenshots/webpage-portal-mobil.png)

Weitere lokale Prüfbilder: [Profil Desktop](screenshots/webpage-profil-desktop.png), [Profil mobil](screenshots/webpage-profil-mobil.png), [Webpage mobil](screenshots/webpage-einstellungen-mobil.png), [Portal Desktop](screenshots/webpage-portal-desktop.png), [öffentliche Startseite Desktop](screenshots/webpage-oeffentlich-desktop.png), [öffentliche Startseite mobil](screenshots/webpage-oeffentlich-mobil.png), [Nachrichtenhinweis Desktop](screenshots/webpage-nachrichtenhinweis-desktop.png), [Nachrichtenhinweis mobil](screenshots/webpage-nachrichtenhinweis-mobil.png). Reale Übernahme und Abnahme offen.

## Benutzerpasswort als Admin zurücksetzen (0.5.7)

Diese Funktion setzt für ein bestehendes fremdes Konto ein neues Startpasswort. Sie funktioniert ohne E-Mail-Versand, insbesondere auch bei aktiven, vom Team angelegten Konten mit unbestätigter E-Mail.

1. **Teambereich → Konten → Konto öffnen** für die gewünschte Person wählen. Name und E-Mail in der Kopfzeile prüfen.
2. Im Abschnitt **Benutzerpasswort zurücksetzen** das **eigene aktuelle Adminpasswort** zur Bestätigung eingeben.
3. Ein **neues Startpasswort mit 12–256 Zeichen** festlegen und wiederholen. Es muss sich vom bisherigen Benutzerpasswort und vom eigenen Adminpasswort unterscheiden.
4. **Neues Startpasswort setzen** drücken. Das Startpasswort direkt an die Person weitergeben; es wird nicht per E-Mail verschickt und nach dem Speichern nicht erneut angezeigt.
5. Die Person meldet sich mit dem neuen Startpasswort an und muss unmittelbar ein eigenes, anderes Passwort setzen. Erst danach sind Profil, Einweisungen und Chat wieder zugänglich. Anschließend gilt nur noch das selbst gewählte Passwort.

Der Reset beendet bestehende Portal- und Terminalsitzungen des Zielkontos und widerruft ungenutzte Bestätigungs-, E-Mail-Wechsel- und Passwortresetlinks. Kontostatus, Rolle, Sprache, Profil und E-Mail-Bestätigung bleiben erhalten. Ein gesperrtes Konto bleibt gesperrt; ein ausstehendes Konto benötigt weiterhin seine Freigabe und gegebenenfalls E-Mail-Bestätigung. Ein bisher selbst registriertes Konto wird durch den Reset nicht automatisch zu einem vom Team eingerichteten Konto.

Das erforderliche Recht heißt **Passwörter anderer Konten zurücksetzen** (`accounts.reset_password`). Ohne gespeicherte Berechtigungsmatrix ist es für Admins und System-Admins vorgesehen. In einer bereits gespeicherten Matrix bleiben fehlende neue Rechte für andere Rollen aus: Als System-Admin unter **Einstellungen → Berechtigungen** ausdrücklich freischalten. Die vorhandenen Konto-Leserechte bleiben zusätzlich erforderlich. Geschützte System-Admin-Konten können weiterhin nur andere berechtigte System-Admins verwalten. Für das eigene Passwort **Mein Profil** verwenden; der administrative Selbstreset wird abgewiesen.

Falsches Adminpasswort, ungültige Startpasswörter oder unpassende Wiederholung ändern nichts. Passwortfelder werden bei Fehlern geleert und niemals in HTML, Meldungen oder Audit übernommen. Ein in einer anderen Sitzung oder vor einer zwischenzeitlichen Passwortänderung geöffnetes Resetformular wird abgewiesen; Konto neu öffnen und Angaben erneut eingeben. Ein Datenbank-/Auditfehler rollt auch Passwort, Sitzungs- und Linkwiderruf vollständig zurück.

| Synthetischer Ablauf 0.5.7 | Desktop | Mobil |
|---|---|---|
| Admin-Resetformular | [Aufnahme](screenshots/password-reset-formular-desktop.png) | [Aufnahme](screenshots/password-reset-formular-mobil.png) |
| Falsches Adminpasswort, geleerte Felder | [Aufnahme](screenshots/password-reset-fehler-desktop.png) | [Aufnahme](screenshots/password-reset-fehler-mobil.png) |
| Reset erfolgreich, Wechselpflicht gesetzt | [Aufnahme](screenshots/password-reset-erfolg-desktop.png) | [Aufnahme](screenshots/password-reset-erfolg-mobil.png) |
| Benutzer muss ein eigenes Passwort setzen | [Aufnahme](screenshots/password-reset-erstwechsel-desktop.png) | [Aufnahme](screenshots/password-reset-erstwechsel-mobil.png) |
| Portal nach Anmeldung mit eigenem Passwort | [Aufnahme](screenshots/password-reset-portal-desktop.png) | [Aufnahme](screenshots/password-reset-portal-mobil.png) |

Alle Bilder zeigen synthetische Testkonten. Keine echten Passwörter oder Benutzerkonten wurden verändert. Schema bleibt 0012; kein neuer Maildienst und keine neue Migration erforderlich. Reale Übernahme und Benutzerabnahme von 0.5.7 bleiben offen.

## Chat direkt aus der Kontenliste

Unter Teambereich/Konten steht bei zulässigen Zielkonten neben Konto öffnen der Button **Chat öffnen**. Er öffnet den vorhandenen Verlauf oder das vorbereitete Formular für die ausgewählte Person. Erfordert dieselben Rechte für Teamzugriff, Gesprächsbeginn und Kontoeinsicht wie die Nutzerauswahl im Chat. Gesperrte, nicht freigegebene oder noch nicht eingerichtete Konten sowie das eigene Konto erhalten diesen Team-Button nicht. Dauerhafte Löschung für beide Seiten und neues Teamrecht siehe [Chat und Nachrichten](Chat-und-Nachrichten.md).

Ab 0.5.6 steht bei fehlender Chataktion der konkrete Grund dabei. Insbesondere kann ein manuell erstelltes Konto bereits aktiv sein und noch sein Startpasswort ändern müssen. Die Person meldet sich mit diesem Startpasswort an und setzt ein eigenes Passwort; anschließend ist der Chat bei sonst erfüllten Bedingungen verfügbar. Eine unbestätigte E-Mail allein blockiert ein vom Team angelegtes Konto nicht. Für das eigene Konto Nachrichten statt einer Teamnachricht an sich selbst verwenden.

## Spracheinstellung ab 0.5.4

Unter **My profile → Interface language** Deutsch oder English wählen und speichern. Die Kontoeinstellung bleibt über Abmeldung und Appneustart erhalten. Auf Deutsch heißt der Weg **Mein Profil → Oberflächensprache → Sprache speichern**. Andere Profileinstellungen ändern die Sprache nicht. Inhaltssprache von Einweisungen und eigene Texte bleiben getrennt. Siehe [Sprachen mit Bedienungsbildern](Sprachen.md).

## Titelzeile ab 0.5.3

Auf der öffentlichen Homepage führt **Log in** rechts oben zur Anmeldung. Nach der Anmeldung stehen dort eigener Name, E-Mail und **Sign out**. Die Kontodaten wurden aus dem Hauptmenü in die Titelzeile verschoben und bleiben auch auf Profil-, Trainings- und Verwaltungsseiten sichtbar. Bei der Bearbeitung fremder Konten wird weiterhin das eigene angemeldete Konto angezeigt. Der Slogan steht als Text unter MakerLab Pass; mobile Ansichten behalten ihn bei.

## Nachrichten ab 0.5.2 und bestätigter Update-Stand

Der Nutzer bestätigt das erfolgreiche Update auf **0.5.0**. Version 0.5.2 ergänzt den korrigierten gemeinsamen MakerLab-Chat: normale Nutzer sehen einen eigenen persistenten Verlauf, berechtigte Teamrollen alle für sie freigegebenen Nutzerchats und können gemeinsam antworten. **Read and reply in the shared MakerLab team inbox** sowie **Start team chats with users** steuern Teamzugriff und Initiierung. Hiwis können optional über die Matrix freigeschaltet werden; vorhandene Konto-Leserechte bleiben nötig. Keine Kontaktauswahl für den Nutzer. 60 Minuten Startfrist und Mail aus; [Chat und Nachrichten](Chat-und-Nachrichten.md) zeigt aktuelle Bilder. Einfache Kontolöschung bei Chat-/Autoren-/Leserhistorie wird blockiert.

## NFC und Anwesenheit ab 0.5.0

Unter **Manage NFC cards** am verwalteten Konto Karten zuordnen und sperren; UID wird nach Speicherung nicht angezeigt. **Attendance** zeigt eigene Besuche beziehungsweise mit Matrixrecht die geschützte Teamübersicht. Korrekturen brauchen zusätzliche Berechtigung und Begründung. Karten- und Besuchshistorie verhindert die einfache Kontolöschung; Kontosperren bleiben nutzbar.

Mitarbeitende melden sich am getrennten Terminal nach eigener Karte mit dem vorhandenen Passwort an. Diese Sitzung ersetzt keine Arbeitsplatzsitzung und erlaubt ausschließlich Suche, Nachweisansicht und genehmigte Bestätigungen. Passwortwiderruf und Kontosperre wirken auch hier. Neue Matrixrechte, Bedienungsbilder und Abnahmeplan stehen in [NFC und Anwesenheit](NFC-und-Anwesenheit.md). Inzwischen bestätigt der Nutzer das Update auf 0.5.0; echte E-Mail-Tests sind weiterhin verschoben.

## SMTP und Zertifikate ab 0.4.0

Die [Admin-Ersteinrichtung](Installation-und-Updates.md#nach-der-installation-ersten-admin-einrichten) steht direkt hinter dem Installationsabschluss. Der Nutzer hat am 4. Dezember eine erfolgreiche Neuinstallation von **0.3.4** im neuen LXC bestätigt; genaue Revision und die spätere Version 0.4.0 sind dadurch nicht separat abgenommen.

**Settings → Email** ersetzt für neue Einrichtungen das manuelle Bearbeiten des lokalen Kontomailblocks. System-Admin: speichern, Testmail an die eigene bestätigte Adresse, Teststatus/Posteingang prüfen und Versand aktivieren. Vorhandene lokale Mailsettings bleiben als Fallback erhalten, solange keine Backendkonfiguration gespeichert wurde. Die zentrale Rechtematrix enthält neue Zertifikats-, Tätigkeits-, Erinnerungs- und Retryrechte; bei schon gespeicherter Matrix konfigurierbare Rechte ausdrücklich erteilen. Anleitung mit neuen Bedienungsbildern und Prüfplan: [E-Mail und Zertifikate](E-Mail-und-Zertifikate.md).

Die bisherigen Benutzeranlage-, Login- und Passwortabnahmen bleiben erhalten. Echte SMTP-Verbindung und Zustellung in 0.4.0 sind noch offen; lokale Prüfungen verwenden simulierten SMTP. Die nachfolgenden lokalen TOML-Beispiele dokumentieren den kompatiblen früheren Einrichtungsweg.

## Angemeldetes Konto und persönliche Startseite (0.3.4)

Im Kopfbereich der Kontoseiten zeigt **Signed in as** den Namen und die E-Mail des angemeldeten Kontos. Beim Öffnen eines anderen Benutzerprofils bleibt diese Anzeige beim eigenen Konto. Nach **Sign out** erscheint sie nicht mehr. Die Anmeldung und der MakerLab-Pass-Link führen zur persönlichen Übersicht mit den drei Kontokacheln und der neuen Trainingsliste. Noch nicht freigegebene Konten sehen ihren Kontostatus; die Trainingsliste setzt ein aktives, vollständig eingerichtetes Konto voraus.

Starten, Fortsetzen und OK samt Ablaufdatum sind im [Einweisungsleitfaden mit Originalaufnahmen aus dem Nutzerbetrieb und lokalen Desktop-/Mobilbeispielen](Einweisungen.md) beschrieben. Die fünf Nutzeraufnahmen aus 0.3.4 zeigen auch die Anzeige des angemeldeten Kontos neben Sign out. Die neuen Aufnahmen sind Bedienungsbilder; der Design-Guide bleibt auf Gestaltungsvorlagen beschränkt.

## Bedienung mit Bildschirmaufnahmen (0.2.4)

Die folgenden fünf Originalaufnahmen aus dem Nutzerbetrieb zeigen Version **0.2.4** und erläutern die wichtigsten Seiten. Sie wurden am 3. Dezember 2026 übermittelt und unverändert im Repository gespeichert. Welche Verwaltungsfunktionen sichtbar sind, hängt von den Rechten des angemeldeten Kontos ab.

### Kontoübersicht

Nach der Anmeldung **Overview** öffnen. Die Karten zeigen, ob die Kontoeinrichtung bestätigt und das Konto freigeschaltet ist. Über **Edit profile** zur Bearbeitung der eigenen Angaben wechseln. Einweisungen, Zertifikate, Chat und Anwesenheit folgen später.

![Nutzeraufnahme 0.2.4: angemeldete Kontoübersicht mit bestätigtem und freigeschaltetem Konto](screenshots/nutzer-0.2.4-kontenuebersicht-desktop.png)

### Eigenes Profil

**My profile** öffnen, persönliche Angaben und Zugehörigkeit bearbeiten und mit **Save profile** speichern. Für einen E-Mail-Wechsel die neue Adresse und das aktuelle Passwort unter **Change email address** eingeben und **Send confirmation** wählen; bis zur Bestätigung bleibt die bisherige Adresse gültig. Für einen Passwortwechsel unter **Change password** das aktuelle und das neue Passwort eingeben und speichern. Danach ist auf jedem Gerät eine erneute Anmeldung erforderlich.

![Nutzeraufnahme 0.2.4: eigenes Profil mit persönlichen Angaben und Formularen für E-Mail- und Passwortänderung](screenshots/nutzer-0.2.4-eigenes-profil-desktop.png)

### Accounts mit Hiwi-Rollenfilter

**Accounts** öffnen, die gewünschten Filter setzen und **Apply filters** wählen. Das Beispiel zeigt **Role → Hiwi – Student assistant** mit einem passenden Treffer. **Student** und Studiengang beschreiben unabhängig davon die Personengruppe. Über **Open account** das Konto ansehen; **Reset filters** entfernt die Auswahl und Textsuche. **Create a new user** erscheint bei entsprechendem Anlagerecht.

![Nutzeraufnahme 0.2.4: Accounts-Liste mit Hiwi-Rollenfilter und passendem Treffer](screenshots/nutzer-0.2.4-accounts-hiwi-filter-desktop.png)

### Allgemeine Einstellungen

**Settings → General** öffnen. Erlaubte E-Mail-Domains kommagetrennt eintragen und mit **Save domains** übernehmen. Unter **Account email** den Versandstatus prüfen; im Beispiel ist der Mailversand deaktiviert. System-Admins können außerdem Sitzungsgrenzen, Fakultäten, Organisationen, die Standardorganisation und Studiengänge verwalten. Jede Änderung mit dem zugehörigen Button speichern; geänderte Sitzungsgrenzen melden alle Konten ab.

![Nutzeraufnahme 0.2.4: allgemeine Einstellungen mit Domainliste, Mailstatus, Sitzungsgrenzen und Organisationslisten](screenshots/nutzer-0.2.4-settings-allgemein-desktop.png)

### Rollen- und Rechtematrix

Als System-Admin **Settings → Permissions** öffnen. In der Spalte der gewünschten Rolle den Haken für ein Recht setzen oder entfernen und **Save permissions** wählen. Änderungen gelten ab dem nächsten Seitenaufruf für alle Konten dieser Rolle. Für eine Hiwi-Kontofreischaltung beispielsweise **Approve accounts** in der Hiwi-Spalte aktivieren; der benötigte Teilnehmer-Lesezugriff muss ebenfalls erlaubt sein. In der Aufnahme ist diese Freischaltung noch aus. Geschützte Zellen bleiben fest. Mit **Prepared** markierte Einweisungsrechte sind vorbereitet; das Einweisungsmodul folgt später.

![Nutzeraufnahme 0.2.4: vollständige Rollen- und Rechtematrix mit geschützten Zellen und vorbereiteten Einweisungsrechten](screenshots/nutzer-0.2.4-rechtematrix-desktop.png)

Die Aufnahmen dokumentieren die sichtbaren Ansichten. Technische Browserprüfungen und historische Bildschirmaufnahmen sind gesondert unter [Oberflächenprüfungen](Oberflaechenpruefung.md) beschrieben.

## PDF-Einweisungen ab 0.3.1

Unter **My Training** lesen Teilnehmende veröffentlichte PDFs Seite für Seite und bestätigen am Schluss mit vollständigem Profilnamen und Haken. Kontrollfragen bleiben optional; eine noch erforderliche persönliche Einweisung ist getrennt in der Liste erkennbar. Der Textseiten-Editor entfällt für neue Versionen. [Einweisungen](Einweisungen.md) beschreibt Upload, Vorschau, Namensprüfung und Status mit aktuellen Bedienungsbildern. Die bestehenden Matrixrechte bleiben maßgeblich; keine neue Rolle wird dafür eingeführt.

## Einweisungen ab 0.3.0

**My Training** ergänzt die Kontonavigation. Die [Bedienungsanleitung Einweisungen](Einweisungen.md) beschreibt Selbststart, Inhaltseditor, PDF-/Bildmaterial, Quiz, Team-Bestätigungen und Nachweise. Unter **Settings** ergänzt **Training defaults** die bisherigen Reiter. Die in 0.2.4 vorbereiteten Rechte sind jetzt an tatsächliche Fachfunktionen angebunden; neue Matrixzeilen decken Teamabschluss, Präsenznachweise, Einweisungsansicht, Widerruf und Vorgaben ab. Bei schon gespeicherter Matrix neue Rechte ausdrücklich erteilen. Physisches Löschen von Konten mit Einweisungshistorie wird abgewiesen; stattdessen sperren.

Die folgenden Abschnitte und Aufnahmen zum Stand 0.2.4 bleiben als damalige Kontenbedienung erhalten. Insbesondere ihre Kennzeichnung „vorbereitet“ beschreibt 0.2.4; die aktuelle Einweisungsfunktion ist in der verlinkten Anleitung dokumentiert.

## Umfang und bestätigte Entscheidungen

Die Anwendung bietet Anmeldung, Abmeldung, serverseitige Sitzungen, Selbstregistrierung, E-Mail-Bestätigung, Passwort-Reset, eigenes Profil, E-Mail-/Passwortänderung, Kontofreischaltung sowie Konten- und Stammdatenverwaltung. Neue selbst registrierte Konten erhalten ausschließlich `participant` und `pending`. E-Mail-Bestätigung und anschließende Freischaltung durch Staff, Admin oder System-Admin sind getrennte Schritte. Ein NFC-Tag ist dafür nicht nötig.

Am 3. Dezember 2026 hat der Nutzer `@hs-pforzheim.de` als erste erlaubte Domain bestätigt und eine **im Backend von Admins bearbeitbare, kommagetrennte Liste** verlangt. Migration `0002` legt `hs-pforzheim.de` einmalig an. Admins und System-Admins ändern die Liste unter **Settings → Allowed registration domains**. Ein führendes `@`, Großschreibung und Leerraum um Einträge werden normalisiert; doppelte Werte zusammengeführt. Nur exakt eingetragene Domains gelten, keine automatischen Subdomains. Die leere Liste sperrt Selbstregistrierung. Änderungen gelten ebenfalls bei E-Mail-Wechseln; vorhandene bestätigte Adressen bleiben erhalten.

Die Organisation ist verpflichtend. Die vorhandene Vorauswahl „Fakultät für Technik“ kann der System-Admin ändern. Studiengänge müssen zunächst im Backend gepflegt werden; es werden keine erfundenen realen Studiengänge ausgeliefert. Studierende in einer Fakultät brauchen einen passenden aktiven Studiengang. Bei Organisationen entfällt das Feld. Ein Organisationswechsel setzt die bisherige Studiengangsauswahl in der Oberfläche zurück; der Server prüft die Kombination unabhängig davon. Bestehende inaktive Zuordnungen bleiben lesbar und können unverändert gespeichert werden. Geburtsdatum und Rückrufnummer sind vorläufig optional; deren endgültige Pflicht und Aufbewahrung sind vor dem Einsatz mit echten Personen abzustimmen.

## Accounts-Liste filtern (0.2.2)

Der Nutzer hat am 3. Dezember 2026 die Benutzeranlage ohne Mailfunktion als funktionierend bestätigt, Version **0.2.2** benannt und eine Vorauswahl für die Accounts-Liste verlangt. Der neue Filterausbau ist lokal geprüft; dafür liegt noch keine gesonderte Nutzerabnahme vor.

Oberhalb der Liste lassen sich **Person group**, ab 0.2.3 separat **Role**, **Faculty / organisation** und **Account status** auswählen und gemeinsam mit der vorhandenen Namens-/E-Mail-Suche über **Apply filters** anwenden. Ohne Auswahl zeigt die Liste wie bisher alle im jeweiligen Rollenbereich zulässigen Konten. Alle Kriterien werden miteinander verknüpft und serverseitig angewendet, bevor höchstens 100 Treffer ausgegeben werden.

Bei **Student** erscheint zusätzlich **Study programme**. Ohne Fakultätsauswahl sind alle Studiengänge wählbar; mit einer Fakultät nur deren Studiengänge. Der Studiengang ist als Filter optional. Ein Fakultätswechsel setzt die bisherige Studiengangsauswahl zurück. Bei einer anderen Personengruppe wird das Feld ausgeblendet und eine gegebenenfalls alte Studiengangsangabe auch serverseitig ignoriert. Inaktive Fakultäten und Studiengänge bleiben als gekennzeichnete Filter für bestehende Zuordnungen verfügbar.

**Account status** bietet **All accounts**, **Not blocked**, **Active**, **Pending approval** und **Blocked only**. Gebannte beziehungsweise gesperrte Konten entsprechen dem bestehenden Status `blocked`; eine neue zweite Sperrkategorie wird dafür nicht angelegt. **Not blocked** umfasst aktive und ausstehende Konten. Personengruppe/Studiengang und Fakultät/Organisation sind zur Kontrolle auch in der Tabelle sichtbar.

Die Auswahl steht als Vorauswahl der angezeigten Liste in der URL und bleibt beim Neuladen erhalten. **Reset filters** entfernt Filter und Textsuche. Es werden keine globalen oder persönlichen Standardfilter in der Datenbank gespeichert. Ungültige IDs, Statuswerte und unpassende Kombinationen aus Fakultät/Studiengang werden abgewiesen. Die Rollenbegrenzung gilt auch bei direkten Filter-URLs: In der Startkonfiguration sehen Hiwi und Staff ausschließlich Teilnehmerkonten, Admin keine geschützten System-Admin-Konten. Ab 0.2.4 steuert die Matrix den Teilnehmer-/Teambereich; System-Admin-Konten bleiben geschützt. Ab 0.2.3 erweitert Migration `0004` die zulässigen Rollen.

## Rechte und Kontozustände

### Rechtematrix ab 0.2.4

Der Nutzer hat den funktionierenden Rollenwechsel bestätigt und eine Matrix unter **Settings** beauftragt: Rollen in den Spalten, Rechte in den Zeilen. Der neue Reiter **Permissions** ist ausschließlich für aktive System-Admins zugänglich. Unter **General** bleiben die bisherigen Einstellungen. Der System-Admin setzt oder entfernt Haken und speichert mit **Save permissions**. Die Änderungen gelten rollenweit für alle entsprechenden Konten, ab der nächsten Anfrage auch in bereits angemeldeten Sitzungen.

Konfigurierbar sind Teilnehmerkonten lesen, Teamkonten lesen, neue Konten anlegen/einladen, fremde Profile bearbeiten, Konten freischalten, sperren/entsperren, löschen, Bestätigungsmails erneut anfordern, erlaubte Domains ändern und den Mailqueue-Status ansehen. Teilnehmer- und Teamzugriff sind getrennte Rechte: Ein Hiwi mit zusätzlichem Recht „Approve accounts“ erhält dadurch keine Einsicht in Teamkonten. Zugriff auf Teamkonten sowie schreibende Kontoaktionen setzen lesenden Teilnehmerzugriff voraus; widersprüchliche Kombinationen werden beim Speichern mit Erklärung abgewiesen.

Die Startwerte entsprechen 0.2.3: Hiwi liest Teilnehmende, Staff darf zusätzlich Konten freischalten, Admin verwaltet ungeschützte Konten und Domains. Nach dem Speichern ist für konfigurierbare Aktionen die Matrix maßgeblich. Eine sofortige Aktivierung bei Benutzeranlage erfordert zusätzlich das Kontofreischaltungsrecht. Buttons, Navigation und direkte GET-/POST-Aufrufe verwenden dieselben Rechte; ein ausgeblendeter Button allein ist keine Zugriffskontrolle. Die nachfolgende Rollentabelle beschreibt diese Startwerte.

Die Rechte **Einweisung zuweisen/freischalten**, **Praxis bestätigen** und **Einweisungsmodule bearbeiten** sind separat vorbereitet und speicherbar. Sie tragen die Kennzeichnung **Prepared · training module pending**: Das Einweisungsmodul ist noch nicht implementiert; ein Haken aktiviert deshalb derzeit keine Einweisungsfunktion. Diese Werte werden für die spätere Integration aufbewahrt. Neue Fachmodule müssen die gemeinsame Rechteprüfung verwenden.

Persönlicher Profil-/Passwortzugang bleibt für alle Rollen erhalten. Rollenvergabe, geschützte System-Admin-Konten, Sitzungseinstellungen/Organisationslisten und Matrixverwaltung bleiben fest auf System-Admins beschränkt. Deren Spalte ist fest erlaubt; geschützte Zellen lassen sich weder in der Oberfläche noch durch gefälschte Formularwerte ändern. Kontostatus, Erstpasswortwechsel und Datensatzgrenzen gelten weiterhin unabhängig von Matrixhaken. Die spätere Terminalbegrenzung darf durch Rollenrechte nicht aufgeweicht werden.

Gespeichert wird eine versionierte Rollenmatrix in der bestehenden Datenbank. Bei paralleler Bearbeitung verhindert eine Revisionsprüfung das Überschreiben eines neueren Stands; die aktuelle Matrix muss dann erneut geprüft werden. Änderung und Audit-Eintrag mit Akteur, Zeitpunkt, Revision und alten/neuen Werten werden gemeinsam gespeichert. Ein Audit-Schreibfehler rollt die Rechteänderung zurück. Es gibt keinen prozessübergreifend veralteten Rechtecache. Ohne gespeicherte Matrix gelten die bisherigen Startwerte; in einer gespeicherten Matrix fehlende neue Rechte beginnen ausgeschaltet, ausgenommen die festen Systemrechte. Schema bleibt 0004.

Ab 0.2.3 gibt es einen eigenen Filter **Role**, zusätzlich zur **Person group**. Personengruppe beschreibt die Zugehörigkeit (Student, Employee, External), die Rolle die Kontorechte. Ein Student kann daher Participant, Hiwi oder Staff sein. Die Rolle **Hiwi – Student assistant** wurde auf ausdrückliche Nutzerentscheidung mit eingeschränkten Rechten umgesetzt: standardmäßig Teilnehmerkonten suchen und ansehen, keine Freischaltung oder sonstige Verwaltung. Ab 0.2.4 kann der System-Admin konfigurierbare Rechte in der Matrix ergänzen. Eigene Profil-/Passwortfunktionen bleiben verfügbar. Aus der Rolle allein werden keine Regeln für die noch geplanten Anwesenheitswertungen abgeleitet.

Ein System-Admin ändert die Rolle unter **Open account → Account role → Save role**. Erst das Speichern übernimmt die Auswahl. Die Rückmeldung nennt die gespeicherte Rolle; Personengruppe und Studiengang bleiben erhalten. Die aktuelle Rolle wird danach in der Liste angezeigt und vom Rollenfilter unabhängig von der Personengruppe ausgewertet. Das erneute Speichern derselben Rolle beendet keine Sitzungen; eine tatsächliche Änderung widerruft weiterhin die betroffenen Sitzungen und Tokens.

Wenn Hiwi nicht auffindbar ist: Im geöffneten Benutzerkonto **unter das Profilformular scrollen**. Die Auswahl steht im separaten Abschnitt **Account role**, nicht bei **Person group**. Nur ein angemeldeter System-Admin sieht den Rollen-Editor. Am 3. Dezember 2026 wurden Veröffentlichung und laufender Serverstand 0.2.3 mit übereinstimmender Revision über GitHub und den Bereitschaftsendpunkt geprüft; der Nutzer bestätigt inzwischen: „ok, funktioniert jetzt mit den Rollen“.

| Rolle / Zustand | Verfügbare Kontofunktionen |
|---|---|
| Nicht angemeldet | Anmeldung, Registrierung bei aktivem Mailtransport und erlaubten Domains, neutrale Reset-Anforderung |
| Noch nicht bestätigt oder freigeschaltet | Anmeldung und eigene Übersicht mit ausstehenden Schritten; bei fehlender E-Mail-Bestätigung erneute Mail anfordern |
| Participant, aktiv und bestätigt | Eigenes Profil und eigene E-Mail-/Passwortänderung; keine fremden Konten oder Verwaltungsfunktionen |
| Hiwi – Studentische Hilfskraft | Zusätzlich Teilnehmerkonten suchen und ansehen. Keine Freischaltung, Anlage, Profil-/Rollenänderung, Sperre, Löschung oder Einladung fremder Konten; kein Zugriff auf andere Teamkonten oder Einstellungen |
| Staff | Teilnehmerkonten suchen und erforderliche Angaben lesen, bestätigte ausstehende Teilnehmerkonten freischalten |
| Admin | Zusätzlich ungeschützte Konten einladen, Profile bearbeiten, sperren, entsperren und löschen; Domainliste bearbeiten |
| System-Admin | Zusätzlich Rollen vergeben, geschützte System-Admin-Konten und Stammdaten/Sitzungseinstellungen verwalten |

Ein Admin darf keine Rollen vergeben und keine System-Admin-Konten lesen oder ändern. Das letzte aktive bestätigte System-Admin-Konto kann nicht gelöscht, gesperrt oder herabgestuft werden. Eine Entsperrung setzt den Status auf `pending`; eine erneute Freischaltung bleibt erforderlich. Rollenwechsel, Sperre, Passwort-Reset sowie Passwort-/E-Mail-Wechsel widerrufen betroffene Sitzungen und offene Tokens. Die Rolle wird bei jeder Anfrage erneut aus der Datenbank geprüft.

Die Benutzeranlage bietet ab 0.2.1 zwei Wege. Admins und System-Admins können auch Personen außerhalb der Selbstregistrierungsdomains ausdrücklich anlegen oder einladen; deren spätere E-Mail-Änderungen unterliegen der Domainliste.

### Benutzer ohne E-Mail-Versand erstellen

Bestätigte Nutzeranforderung vom 3. Dezember 2026: Admins sollen Benutzer auch ohne E-Mail-Funktion erstellen können. Unter **Accounts → Create a new user** ist **Create without email** vorbelegt. Namen, Organisation, gegebenenfalls Studiengang und die E-Mail-Adresse als Anmeldekennung eingeben. Ein Startpasswort mit 12–256 Zeichen festlegen und wiederholen. Die Adresse bleibt als Anmeldekennung erforderlich; es ist kein funktionierender Mailtransport notwendig.

**Activate account immediately** schaltet das Konto bei der Anlage frei. Ohne diesen ausdrücklich gesetzten Haken bleibt es `pending`; Staff, Admin oder System-Admin kann es anschließend unter **Open account → Approve account** freischalten. Die administrative Anlage ersetzt hier die notwendige E-Mail-Bestätigung für den Zugang. Sie wird mit Zeitpunkt und ausführendem Admin protokolliert, während `email_verified_at` leer bleibt. Das Portal zeigt **Created by team**. Eine tatsächliche Bestätigung der Mailadresse ist weiterhin ein gesonderter Vorgang.

Das Startpasswort direkt an die Person übergeben. Bei deren erster Anmeldung erscheint eine eigene Seite zum Passwortwechsel. Bis zur erfolgreichen Änderung sind Profil, Portal und Verwaltungsrouten serverseitig gesperrt; Abmelden und der Passwortwechsel bleiben möglich. Das neue Passwort muss sich vom Startpasswort unterscheiden und zweimal übereinstimmend eingegeben werden. Nach dem Wechsel enden alle Sitzungen; danach mit dem eigenen Passwort erneut anmelden. Ein noch ausstehender Freischaltungsstatus bleibt dabei erhalten.

Es wird kein Token und kein Mailauftrag angelegt. Passwörter werden ausschließlich gehasht gespeichert und weder erneut ausgegeben noch in Audit-Einträge übernommen. Die administrative Anlage bestätigt keinen Besitz der Mailadresse: E-Mail-Passwort-Reset ist für diese Konten erst nach einer tatsächlichen E-Mail-Bestätigung verfügbar. Selbstregistrierung bleibt an aktivierte Domains, Mailtransport, E-Mail-Bestätigung und Teamfreischaltung gebunden. Die Rolle neuer Konten ist weiterhin ausschließlich `participant`; Rollenvergabe bleibt beim System-Admin.

### Einladung per E-Mail

Bei eingerichtetem Mailtransport alternativ **Send email invitation** wählen. Dann entfallen die Startpasswortfelder und die Sofortfreischaltung. Die Person bestätigt ihre Mailadresse, setzt ihr Passwort über **Forgot your password?** und wird danach vom Team freigeschaltet. Ohne Mailtransport ist diese Auswahl in der Oberfläche deaktiviert und wird auch serverseitig abgewiesen. Bereits bestehende Einladungen werden durch das Update nicht automatisch bestätigt oder freigeschaltet.

Die Löschung verlangt die ausdrückliche Texteingabe `DELETE`. Konto, Profil, Sitzungen, Tokens und zugehörige Mailaufträge werden entfernt; Audit-Ereignisse bleiben mit gelöschten Fremdschlüsselreferenzen erhalten. Der Löschvorgang bewahrt die ehemalige numerische Konto-ID als Metadatum. Es gibt noch keine Nachweise, Zertifikate oder Chats; deren spätere Modelle müssen eine Löschung entsprechend den festzulegenden Aufbewahrungsregeln blockieren oder erweitern. Bis zur Abstimmung mit der Hochschule nur synthetische Testkonten verwenden.

## Ersten System-Admin bereitstellen

Ein bereits per Runtime angelegter aktiver Bootstrap-Admin bleibt mit seinem Passwort nutzbar. Migration `0002` übernimmt vorhandene aktive, administrativ provisionierte Konten als bestätigt; ausstehende oder gesperrte Konten erhalten keine Bestätigung. Alte Profile ohne Organisation bleiben beim Upgrade erhalten und können anschließend ergänzt werden.

Falls noch kein System-Admin existiert, in der Proxmox-Konsole des Server-LXC als root interaktiv aufrufen:

```bash
runuser -u makerlab-pass -- env MAKERLAB_PASS_CONFIG=/etc/makerlab-pass/config.toml /opt/makerlab-pass/current/.venv/bin/python /opt/makerlab-pass/current/tools/runtime.py create-admin
```

Namen, E-Mail und ein mindestens zwölf Zeichen langes Passwort eingeben; das Passwort wird verdeckt abgefragt. Es gibt kein ausgeliefertes Standardpasswort. Anschließend am Arbeitsplatzbrowser die installierte Serveradresse mit `/login` öffnen. Dieser Ablauf setzt ein tatsächlich eingespieltes 0.2.0 voraus; die Webversion 0.2.0 ist inzwischen durch Nutzeraufnahmen bestätigt.

## Kontomails konfigurieren

Ohne Konfigurationsblock ist der Kontomailtransport `disabled`. Anmeldung bereits angelegter Konten funktioniert; Selbstregistrierung bleibt gesperrt, neue Reset-Links werden nicht als versendet dargestellt. Die öffentliche Reset-Antwort bleibt unabhängig von der Kontoexistenz neutral. Der Status steht für Admins unter **Settings → Account email**.

Für einen isolierten Homeoffice-Test mit ausschließlich synthetischen Konten kann root folgenden Block in `/etc/makerlab-pass/config.toml` ergänzen:

```toml
[account_mail]
transport = "file"
```

Nach einem Neustart von `makerlab-pass.service` und einem Maillauf entstehen private `.eml`-Dateien unter `/var/lib/makerlab-pass/test-mail/`. Der Dateitransport verschickt keine Nachrichten ins Netz und ist im Produktionsmodus gesperrt. Die Dateien enthalten funktionsfähige Bestätigungs-/Reset-Links und sind wie Zugangsdaten zu schützen; nicht in Git, Screenshots oder Konsolenausgaben übernehmen. Bei lokalem Windows-Test zusätzlich die Verzeichnisrechte der verwendeten Testablage beachten. Dies ersetzt keinen echten SMTP-Nachweis.

Für echten Versand stattdessen den mit der Hochschule abgestimmten Transport eintragen, beispielsweise:

```toml
[account_mail]
transport = "starttls"
host = "SMTP-HOST-EINTRAGEN"
port = 587
from_address = "ABSENDER-EINTRAGEN"
username = "BENUTZER-EINTRAGEN"
password = "GEHEIMNIS-LOKAL-EINTRAGEN"
```

`tls` unterstützt direktes TLS, mit dem vom Mailserver vorgegebenen Port. Zertifikatsprüfung ist verpflichtend; es gibt keinen unverschlüsselten SMTP-Modus. Bei einem Server ohne SMTP-Anmeldung `username` und `password` weglassen. Zugangsdaten gehören ausschließlich in die geschützte lokale Konfiguration, nicht ins Repository. Das bestehende `smtp_enabled = false` bleibt erhalten: Es gehört zur noch ausstehenden Erinnerungs-/SMTP-Backendfunktion aus 0.4.0. Dieser frühe Transport für Kontomails ersetzt deren geplante verschlüsselte Backendverwaltung nicht.

Nach Konfigurationsänderungen den Webdienst neu starten. Einen einzelnen Queue-Lauf als Dienstbenutzer ausführen:

```bash
runuser -u makerlab-pass -- env MAKERLAB_PASS_CONFIG=/etc/makerlab-pass/config.toml /opt/makerlab-pass/current/.venv/bin/python /opt/makerlab-pass/current/tools/runtime.py send-mail --limit 20
```

Die Ausgabe nennt nur die Anzahl vom Transport angenommener Mails und den Transporttyp, keine Empfänger oder Links. Eine Null bedeutet auch eine leere, deaktivierte oder noch nicht wieder fällige Queue. Fehlversuche bleiben mit bereinigtem Fehlercode im Auftrag sichtbar; der Backendstatus zeigt die Anzahl gescheiterter Aufträge. SMTP-Annahme ist kein Beweis der Zustellung.

Nach erfolgreicher Konfiguration und einem geprüften Versand kann der bestehende kurze Timer aktiviert werden:

```bash
systemctl enable --now makerlab-pass-mail.timer
```

Erstinstallation, Dienstneueinrichtung und spätere Updates aktivieren diesen Timer nur bei konfiguriertem Kontomailtransport und nach erfolgreicher Webbereitschaft. Der Erinnerungstimer bleibt ausgeschaltet. Beim Update werden Mailprozess und Webdienst vor der Sicherung gestoppt. Konfigurationsdatei und Datenbank müssen gemeinsam gesichert und wiederhergestellt werden.

## Sicherheits- und Betriebsverhalten

Passwörter werden mit Werkzeugs Scrypt-Verfahren gehasht. Sitzungen verwenden zufällige Referenzen im HttpOnly-/SameSite-Cookie; nur deren SHA-256-Digest liegt in der gemeinsamen Datenbank. Im Produktionsmodus ist das Cookie zusätzlich `Secure`. Serverseitig gelten standardmäßig 30 Minuten Inaktivität und zwölf Stunden maximale Laufzeit. System-Admins können beide Werte ändern; dadurch enden vorhandene Sitzungen.

Registrierung, Anmeldung und sensible Kontoaktionen verwenden gemeinsame, zeitlich begrenzte Anfragelimits über alle Web-Worker. Die Limit-Schlüssel speichern keine E-Mail-Adressen oder IPs im Klartext; alte Limit-Einträge werden bei Folgevorgängen bereinigt. Formulare sind mit CSRF-Prüfung geschützt. Fremde Login-Rücksprungziele werden verworfen. Bestätigungsseiten ändern beim bloßen GET noch keine Daten, damit Linkvorschauen kein Token verbrauchen.

Bestätigungslinks gelten 24 Stunden, Reset-Links eine Stunde. Neue Links widerrufen frühere desselben Zwecks. Ein zufälliger Nonce und ein zweckgetrennter HMAC mit dem lokalen Anwendungsschlüssel erlauben dem Mailprozess die Rekonstruktion des Tokens; gespeichert werden Nonce und Token-Digest, kein Klartext-Bearer. Die Kontomailqueue speichert nur die Tokenreferenz und Versandmetadaten. Sie ist eine frühe separate Queue; die allgemeine, verschlüsselte Mail-Outbox aus dem Fachentwurf folgt in 0.4.0.

Kurze `BEGIN IMMEDIATE`-Transaktionen schützen Tokenverbrauch und Verwaltungsprüfungen auch bei parallelen SQLite-Workern. Fachliche Änderung, Token/Queue und Audit-Eintrag werden gemeinsam gespeichert; ein Audit-Schreibfehler rollt die Änderung zurück. Audit-Einträge enthalten unter anderem Vorgangskennung, Aktion und beim Rollenwechsel alte/neue Rolle, aber keine Passwörter, Bearer oder Mailtexte.

Der Versand reserviert Aufträge mit fünf Minuten Laufzeit und eindeutiger Lease, prüft Ablauf/Sperre/Widerruf vor dem Versuch und wiederholt Fehler höchstens fünfmal mit 1, 5, 30 und 120 Minuten Abstand. Nach Abstürzen können abgelaufene Reservierungen erneut übernommen werden. SMTP kann bei einem Abbruch nach Serverannahme doppelt zustellen; stabile Message-IDs unterstützen die Zuordnung. Eine während eines bereits laufenden SMTP-Aufrufs eintretende Sperre kann eine bereits übertragene Mail nicht zurückholen; ihr widerrufener Link ist anschließend unbrauchbar.

Die generierten Gunicorn-Units protokollieren nur Methode, HTTP-Status und Dauer, damit Bearer-URLs nicht im Zugriffslog stehen. Ein externer Reverse Proxy muss Tokenpfade ebenfalls aus seinen Zugriffslogs ausschließen. `Referrer-Policy: no-referrer` verhindert die Weitergabe des Linkpfads als Referrer.

Diese Version implementiert den Portal-/Arbeitsplatzzugang. Stationsidentität, mTLS und die serverseitige Abgrenzung des eingeschränkten Terminalmitarbeiterzugangs sind weiterhin offen. Bis zu deren Umsetzung keine Verwaltungsanmeldung am gemeinsamen Kiosk einsetzen; der Kiosk-Prüfplan bleibt davon getrennt. Dies ist keine Abnahme der späteren Terminalrechte.

## Prüfplan und tatsächlicher Stand

| Prüfung | Lokaler Stand | LXC / externer Nachweis |
|---|---|---|
| Rechtematrix: Rollen als Spalten, Rechte als Zeilen, System-Admin-Zugriff | Automatisiert und im Browser bei 1440/390 px geprüft; andere Rollen dürfen weder lesen noch speichern | Nutzer bewertet die Matrix positiv und zeigt vollständige Ansicht mit Footer 0.2.4; tatsächliche Rechteänderungen/Betriebsnachweise separat offen |
| Rechte erteilen/entziehen und laufende Sitzungen | Hiwi-Kontofreischaltung erlaubt und wieder gesperrt; direkte POST-Aufrufe, getrennte Teamrechte und eigene Profilrechte geprüft | Reale Abnahme offen |
| Matrixspeicherung, Revision, Audit und geschützte Zellen | Persistenz in zweiter App, Konflikt bei veralteter Revision, CSRF, manipulierte Werte, Voraussetzungen und Audit-Rollback geprüft | Reale Abnahme offen |
| Rollenfilter unabhängig von Personengruppe; Participant → Staff/Hiwi → Participant | Automatisiert und im Browser geprüft: gespeicherte Rolle/Filtertreffer korrekt, Student und Studiengang erhalten | Rollenauswahl vom Nutzer bestätigt; weitergehende Prüffälle bleiben separat offen |
| Hiwi liest Teilnehmende, sämtliche fremden Kontoänderungen gesperrt | GET-Ansichten, direkte POST-Aktionen, Schutz von Teamkonten/Einstellungen und eigener Profilzugang automatisiert; Browser zeigt reine Leseansicht | Neuer Rechteumfang vom Nutzer gewählt; reale Abnahme offen |
| Migration 0003 → 0004 | Bestehende Konten, Audit-Referenzen, Sitzungen, Tokens und Mailqueue erhalten; unterbrochener Tabellenumbau und ungültige Fremdschlüssel rollen zurück; Fremdschlüsselprüfung danach aktiv | Reales Update/Wiederherstellung offen |
| Accounts-Filter für Personengruppe, Studiengang, Fakultät/Organisation und Sperrstatus | Neue kombinierte Serverprüfungen, Rollenbegrenzung, inaktive Zuordnungen, ungültige IDs und Filter vor 100-Treffer-Grenze erfolgreich; Browser bei 1440/390 px einschließlich Rücksetzen und URL-Auswahl erfolgreich | Neuer Filterstand 0.2.2; Nutzerabnahme offen |
| Benutzeranlage ohne Mail, Startpasswort, Erstwechsel und optionale Sofortfreischaltung | Automatisiert und im lokalen Browser bei deaktiviertem Mailtransport geprüft; alte Zugangsdaten danach abgewiesen, neues Passwort und Profilzugriff erfolgreich | Nutzer bestätigt „das funktioniert“ und nennt Version 0.2.2. Die Funktion damit als erfolgreich abgenommen aufgenommen; keine zusätzlichen technischen Status-/Revisionsausgaben übermittelt |
| Upgrade 0002 → 0003 mit ausstehendem Bestandskonto | Automatisiert; Status, Passwort-Hash und fehlende Mailbestätigung bleiben erhalten; kein erzwungener Passwortwechsel für Bestandskonten | Offen |
| Adminanlage, Adminanmeldung, unbekannten Benutzer abweisen, Backend öffnen | Automatisiert und im lokalen Browser geprüft | Alle vier Punkte am 3. Dezember 2026 vom Nutzer als erfolgreich bestätigt |
| Neuen Benutzer im Backend einladen | Automatisiert mit synthetischen Konten und Test-Mailtransport | Am 3. Dezember 2026 vom Nutzer als erfolgreich bestätigt, ausdrücklich ausgenommen die E-Mail-Funktion. Versand, Zustellung und Bestätigungslink bleiben offen; Ursache der offenen Mailfunktion nicht geklärt |
| Benutzerprofil öffnen, Telefonnummer eingeben, Geburtstag ändern | Automatisiert und im lokalen Browser geprüft | Alle drei Punkte am 3. Dezember 2026 vom Nutzer als erfolgreich bestätigt |
| Eigenes Adminpasswort ändern und erneut anmelden | Erweiterter lokaler Test und Browserablauf erfolgreich: Abmeldung, altes Passwort abgewiesen, neues akzeptiert | Am 3. Dezember 2026 vom Nutzer mit Erfolgsmeldung, anschließender angemeldeter Übersicht und „jetzt gehts“ bestätigt. Frühere Fehlermeldung geschlossen; Ursache nicht belegt |
| Migration 0001 → 0002 mit befülltem Konto, Passwort-Hash und Audit | Automatisiert; Daten erhalten, wiederholbare Migration | Offen |
| Registrierung, Bestätigung und getrennte Freischaltung | Automatisiert einschließlich Pending-/Staff-/Fremdzugriffen | Offen |
| Domainliste durch Admin, Kommas, führendes @, exakte Domains, leere Liste | Automatisiert; Nutzerentscheidung umgesetzt | Offen |
| Passwort-Reset, E-Mail-Wechsel, einmaliger Tokenverbrauch | Automatisiert einschließlich parallelem Verbrauch und Sitzungswiderruf | Echte Mailzustellung offen |
| Rollenwechsel, Sperre, geschützte Konten, letzter System-Admin | Automatisiert | Offen |
| Profilkombinationen, inaktive Bestandszuordnung, Ausgabe-Escaping | Automatisiert | Offen |
| CSRF, neutrale Reset-Antwort, sichere Rücksprünge, gemeinsame Limits, Sitzungsablauf | Automatisiert | Proxy/HTTPS und reale mehrere Worker offen |
| Audit-Fehler rollt Datenänderung zurück; Löschung erhält Verlauf | Automatisiert mit Fehler-Injektion | Wiederherstellung offen |
| Queue, parallele Versandprozesse, Dateitransport, SMTP-Fehler und Abbruch veralteter Aufträge | Automatisiert mit temporären Daten / simuliertem SMTP-Fehler | SMTP-TLS, Absender und Zustellung offen |
| Oberfläche | Lokaler Browsercheck für Anmeldung, Registrierung, Übersicht, Profil, Verwaltung und Einstellungen bei 1440/390 px | Adminanmeldung, Backendzugang, Profilaufruf sowie Telefon-/Geburtstagsbearbeitung bestätigt; übrige Ansichten und Mobilbedienung offen |

Am 3. Dezember 2026 bestätigt der Nutzer nach der Adminanleitung die erfolgreiche Adminanlage, Adminanmeldung, Abweisung eines nicht angelegten Benutzers und den erreichbaren Backendzugang. Damit sind diese Kontenfunktionen im Nutzerbetrieb teilabgenommen. Weitere Aufnahmen und „jetzt gehts“ bestätigen danach die Adminpasswortänderung mit erneuter Anmeldung sowie die Webversion 0.2.0. Die zuvor gemeldete fehlende Übernahme ist damit geschlossen; ihre Ursache ist nicht belegt. Profilaufruf, Telefon und Geburtstag sind ebenfalls bestätigt. Eine aktuelle Revisions-/Schemaausgabe und Angaben zum durchgeführten Update liegen nicht vor; der letzte vollständige technische Statusnachweis bleibt der frühere Stand 0.1.2 mit Schema 0001. Dieser historische Nachweis ist keine Aussage, dass weiterhin ausschließlich die alte Anwendung läuft. Registrierung, Domainpflege, weitere Rechte- und Sitzungsfälle, SMTP-Daten/Zustellung, Studiengangsliste, Datenerhalt/Wiederherstellung und Betriebs-/Datenschutzfreigabe bleiben offen.
