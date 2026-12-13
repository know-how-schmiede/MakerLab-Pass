# Webpage, Footer und Rechtstexte

[README](../README.md) · [Konten](Konten-und-Anmeldung.md) · [Betrieb](Betrieb.md) · [Updates](Installation-und-Updates.md) · [Timeline](Timeline.md)

**Version:** 0.6.12 · **Stand:** 13. Dezember 2026 · **Status:** Lokal umgesetzt und geprüft; reale Übernahme und Betriebsinhalte offen

## Footer in zwei Blöcken ab 0.5.14

Auf Nutzerwunsch sind die Linkzeilen kompakt: 26 statt bisher 44 px Mindesthöhe. Der Abstand zwischen den beiden Blöcken bleibt gleich.

Die frei erstellbaren Links erscheinen in einem eigenen Block in ihrer konfigurierten Reihenfolge. Ganz rechts stehen **Impressum**, **Datenschutz** und **Hilfe**. Alle Footer-Links sind ohne Unterstreichung; Hover-Farbe und Tastaturfokus bleiben sichtbar. Mobil stehen die Blöcke untereinander. Nicht konfigurierte Links und der leere eigene Block entfallen, Hilfe bleibt erreichbar.

Lokale Aufnahmen mit synthetischen Konten und Testlinks, keine Betriebsinhalte:

![Footer mit eigenen Links und rechtem Block für Impressum, Datenschutz und Hilfe](screenshots/footer-blocks-desktop.png)

![Footer mit untereinander angeordneten Linkblöcken auf einem Mobilgerät](screenshots/footer-blocks-mobil.png)

## Einstellungen öffnen und Links pflegen

Als **System-Admin → Einstellungen → Webpage** öffnen. Es stehen **fünf frei belegbare Footer-Links** zur Verfügung. Impressum und Datenschutz kommen zusätzlich hinzu. Ab 0.5.13 steht außerdem immer **Hilfe** im Footer; bei vollständig belegter Konfiguration erscheinen somit acht Links. Hilfe belegt keinen der fünf freien Plätze. [Bedienung der Hilfe](Hilfe-und-Erste-Schritte.md). Die unten gezeigten Webpage-Aufnahmen dokumentieren den ursprünglichen Stand 0.5.10 ohne den späteren Hilfe-Link.

Je Link einen **Linktitel**, die vollständige **HTTP-/HTTPS-Linkadresse** und die gewünschte **Öffnungsart** angeben. Beispielsweise kann „MakerLab-Homepage“ auf die bestehende Homepage des Labors zeigen. Eigene Linktitel werden so angezeigt, wie sie eingegeben wurden, und nicht automatisch übersetzt. Die Reihenfolge entspricht Link 1 bis Link 5. Beide Felder leeren, um einen Eintrag auszublenden; ein halber Eintrag wird beim Speichern abgewiesen. Titel höchstens 120 Zeichen, URL höchstens 2048 Zeichen.

| Öffnungsart | Verhalten |
| --- | --- |
| Gleiches Fenster | Link im aktuellen Tab öffnen. |
| Neuer Tab | Neue Browseransicht anfordern, ohne Zugriff auf das Ursprungsfenster. |
| Neues Fenster | Separates Fenster anfordern; ohne JavaScript oder bei blockierter Fensteranforderung bleibt der normale Link für eine neue Browseransicht verfügbar. |

Ob die angeforderte neue Ansicht tatsächlich als Tab oder Fenster erscheint, entscheidet auch der Browser. Ein Fenster kann angefordert werden, aber nicht für jede Browserkonfiguration erzwungen werden. [MDN zu window.open](https://developer.mozilla.org/en-US/docs/Web/API/Window/open). Nutzer können weiterhin eigene Browseraktionen wie Strg-/Umschalt-Klick verwenden. Neue Ansichten sind am Pfeil und einer zusätzlichen Screenreader-Beschriftung erkennbar.

## Impressum und Datenschutz als Markdown

Die Abschnitte **Impressum · Markdown** und **Datenschutz · Markdown** nehmen je bis zu **50.000 Zeichen** auf. Bestehende eigene Texte einsetzen. Unterstützt sind Überschriften, Absätze, Fettdruck, Kursivtext, Listen, Tabellen, Zitate, Links und Codeblöcke. HTML wird als Text ausgegeben; Bildsyntax erscheint als Alternativtext. Die Anwendung erzeugt oder übersetzt die Inhalte nicht automatisch.

**Impressum voransehen** beziehungsweise **Datenschutz voransehen** öffnet eine eigene Vorschau. Sie zeigt den aktuellen ungespeicherten Entwurf und veröffentlicht nichts. Das bearbeitete Formular bleibt offen. Erst **Einstellungen speichern** übernimmt alle Links und beide Texte zusammen; die Schaltfläche steht oben und unten im Formular.

Nach dem Speichern ist das Impressum öffentlich unter `/impressum`, der Datenschutz unter `/datenschutz` erreichbar. Der Footer verweist automatisch auf die jeweilige interne Seite, sobald ihr Markdown-Feld Text enthält. Die Seiten bleiben auch vor Anmeldung und während eines verpflichtenden Passwortwechsels erreichbar. Die gespeicherten Texte behalten ihre eigene Sprache; feste Oberflächenbeschriftungen folgen wie bisher der Kontosprache beziehungsweise dem englischen öffentlichen Standard.

Leeres Markdown entfernt die interne Seite und ihren automatischen Link. Falls ein externer Ersatzlink vorhanden ist, wird dieser stattdessen verwendet. Um einen Rechtstextlink vollständig zu entfernen, auch dessen Ersatz-URL leeren.

## Vorhandene URLs und gleichzeitige Bearbeitung

Die bisherige MakerLab-URL wird ohne Datenverlust als erster frei benennbarer Link angezeigt. Vorhandene externe Impressums-/Datenschutzadressen bleiben im aufklappbaren Abschnitt **Externe Rechtstextlinks (optional)** erhalten. Diese gelten nur bei leerem zugehörigem Markdown-Feld. Beim ersten ausdrücklichen Speichern wird die neue Struktur in derselben vorhandenen Einstellung gespeichert; allein das Öffnen des Formulars verändert keine Daten.

Wurde inzwischen in einer anderen Sitzung gespeichert, wird das veraltete Formular abgewiesen und der aktuelle Stand angezeigt. Danach die gewünschten Änderungen mit diesem Stand abgleichen und neu speichern. Die Texte werden dabei nicht still überschrieben.

## Lokale Bedienungsbilder

Die folgenden Aufnahmen zeigen ausschließlich synthetische Testkonten, lokale Linkziele und erfundene Testtexte. Sie sind keine Betriebs- oder Rechtstextvorlagen.

![Webpage mit fünf Linkzeilen und zwei Markdown-Feldern, synthetischer Desktoptest](screenshots/webpage-content-einstellungen-desktop.png)

![Öffentliche Markdown-Seite mit sieben Footer-Links, synthetischer Mobiltest](screenshots/webpage-content-impressum-mobil.png)

Weitere Prüfbilder: [Einstellungen mobil](screenshots/webpage-content-einstellungen-mobil.png), [Vorschau Desktop](screenshots/webpage-content-vorschau-desktop.png), [Vorschau mobil](screenshots/webpage-content-vorschau-mobil.png), [Impressum Desktop](screenshots/webpage-content-impressum-desktop.png), [Datenschutz Desktop](screenshots/webpage-content-datenschutz-desktop.png), [Datenschutz mobil](screenshots/webpage-content-datenschutz-mobil.png), [Footer Desktop](screenshots/webpage-content-footer-desktop.png), [Footer mobil](screenshots/webpage-content-footer-mobil.png), [Bearbeitungskonflikt Desktop](screenshots/webpage-content-konflikt-desktop.png), [Bearbeitungskonflikt mobil](screenshots/webpage-content-konflikt-mobil.png).

## Umsetzung und offene Abnahme

Schema bleibt **0013**, keine neue Datenbankmigration. Die aktualisierte Abhängigkeitsdatei ergänzt markdown-it-py und mdurl mit gesperrten Versionen und Hashes. Einstellungen bleiben ausschließlich System-Admin vorbehalten; CSRF, Revision und atomarer Audit sichern Änderungen. Das Audit enthält Revision, Anzahl Links und Veröffentlichungskennzeichen, keine Markdown-Volltexte. Nicht gespeicherte Vorschauen sind nicht öffentlich.

238 Pythonprüfungen erfolgreich, darunter zwölf Webpage-Prüfungen mit acht neuen Fällen. Browser bei 1440/390 px mit Admin-, Nutzer- und öffentlicher Sitzung: alte Werte, Vorschau ohne Veröffentlichung, Speichern, beide öffentlichen Seiten, fünf eigene Links plus Rechtstextlinks, tatsächlicher Tab-/Fensterwechsel, fehlender opener/Referrer, Popup-Rückfall und veraltetes Formular. Keine fehlenden Formularlabels, defekten Bilder oder horizontaler Überlauf. Einstellungen Desktop und Impressum mobil visuell kontrolliert.

Keine echte Installation, echten Linkziele oder Rechtstexte verändert. Reales Update, konkrete Inhalte, Linkziele und Benutzerabnahme offen.
