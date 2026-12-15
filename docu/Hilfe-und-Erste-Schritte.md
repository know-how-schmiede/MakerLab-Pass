# Hilfe und erste Schritte

[README](../README.md) · [Konten](Konten-und-Anmeldung.md) · [Einweisungen](Einweisungen.md) · [Webpage](Webpage-und-Rechtstexte.md) · [Updates](Installation-und-Updates.md) · [Timeline](Timeline.md)

**Version:** 0.6.17 · **Stand:** 15. Dezember 2026 · **Status:** Lokal umgesetzt und geprüft; reale Übernahme/Abnahme offen

## Kurzer Einstieg auf der Startseite

Beim ersten Aufruf der persönlichen Übersicht nach Anmeldung erscheint **Your next steps / Deine nächsten Schritte**. Die vier Punkte fassen das Wesentliche kurz zusammen:

1. Eigenes Profil und Sprache prüfen.
2. Einweisungen lesen und ausdrücklich bestätigen.
3. Erforderliche weitere Schritte erledigen und Nachweise prüfen.
4. Bei Fragen das MakerLab-Team über Nachrichten kontaktieren.

**Continue to overview / Weiter zur Übersicht** blendet diese Karte dauerhaft für das eigene Konto aus. Das gilt auch nach Abmeldung, in anderen Sitzungen und auf anderen Geräten nach erneuter Anfrage. Das Ausblenden bestätigt keine Lektüre oder Einweisung. Solange die Karte nicht ausdrücklich ausgeblendet wurde, erscheint sie bei weiteren Übersichtsaufrufen wieder. Andere Funktionen lassen sich direkt öffnen; gespeicherte Anmelde-Weiterleitungen bleiben erhalten.

Bestehende Konten sehen die neue Karte ebenfalls beim nächsten Übersichtsaufruf nach dem Update. Es werden keine bisherigen Kontodaten oder Lese-/Abschlussstände verändert. Bei Pflichtpasswortwechsel bleibt zunächst dieser Sicherheitsablauf erforderlich; die Karte folgt nach erfolgreicher Änderung und erneuter Anmeldung. Noch nicht freigegebene Konten erhalten einen passenden Hinweis auf Bestätigung/Freigabe, ohne Zugriff auf gesperrte Funktionen zu bekommen.

## Dauerhafte Hilfe im Footer

**Help / Hilfe** bleibt immer im Footer erreichbar, auch wenn keine eigenen Footer-Links konfiguriert sind oder die Einstiegskarte bereits ausgeblendet wurde. Die Haupthilfe unter `/help` verwendet dieselbe kurze Zusammenfassung. Drei separate Seiten erläutern die Abläufe:

| Seite | Inhalt |
| --- | --- |
| `/help/profile` | Profil über den Namen öffnen, Sprache speichern, optionale Bilder/Anschrift. |
| `/help/training` | Einweisung auswählen, Galerie bedienen, unterbrechen/fortsetzen, Namen/Haken bestätigen und weitere Abschlussbedingungen erledigen. |
| `/help/messages` | Gemeinsames Team kontaktieren, Antworten erkennen und Wirkung einer bestätigten Verlaufslöschung. |

Die Hilfe ist auch ohne Anmeldung lesbar. Direkte Aktionen zum eigenen Profil, Einweisungen und Nachrichten erscheinen erst, wenn das angemeldete Konto diese Funktionen nutzen kann. Hilfe bleibt während eines Pflichtpasswortwechsels erreichbar. Der separate Terminalbereich erhält keine Hilferouten oder neuen Portalzugriff.

Weitere Anleitungen können als eigene Themen ergänzt werden. Die Haupthilfe soll weiterhin nur die vier wichtigsten Schritte enthalten und kurz bleiben.

## Englisch als Quelle, Deutsch über das Profil

Alle neuen Hilfetexte sind zuerst als englische Quelltexte erstellt. Neue Konten und öffentliche Aufrufe verwenden den bisherigen englischen Standard. Unter **My profile → Interface language** lässt sich **Deutsch** wählen und speichern. Danach folgen Einstiegskarte, Haupthilfe, Ablaufhilfen und Footer-Link der persistenten Kontosprache. **English** stellt wieder auf Englisch um. Eine bereits gespeicherte deutsche Sprachwahl bleibt beim Update erhalten.

Es gibt keine automatische Browser-Sprachauswahl oder gemeinsame globale Umschaltung. Andere Konten und nicht angemeldete Besucher bleiben unabhängig. Die Oberflächensprache verändert weder Einweisungsunterlagen noch fremde Chattexte.

## Lokale Bedienungsbilder

Die folgenden Aufnahmen zeigen ausschließlich synthetische Testkonten in der lokalen Vorschau.

![Erster Übersichtsaufruf mit kurzer englischer Einstiegskarte, synthetischer Desktoptest](screenshots/help-erstanmeldung-en-desktop.png)

![Deutsche Haupthilfe nach gespeichertem Sprachwechsel, synthetischer Mobiltest](screenshots/help-hauptseite-de-mobil.png)

Weitere Prüfbilder: [Erste Anmeldung mobil](screenshots/help-erstanmeldung-en-mobil.png), [Haupthilfe Englisch Desktop](screenshots/help-hauptseite-en-desktop.png), [Haupthilfe Englisch mobil](screenshots/help-hauptseite-en-mobil.png), [Haupthilfe Deutsch Desktop](screenshots/help-hauptseite-de-desktop.png), [Einweisungsablauf Deutsch Desktop](screenshots/help-einweisungen-de-desktop.png), [Einweisungsablauf Deutsch mobil](screenshots/help-einweisungen-de-mobil.png), [Ausgeblendete Karte Desktop](screenshots/help-ausgeblendet-desktop.png), [Ausgeblendete Karte mobil](screenshots/help-ausgeblendet-mobil.png), [Wartendes Konto Desktop](screenshots/help-wartendes-konto-desktop.png), [Wartendes Konto mobil](screenshots/help-wartendes-konto-mobil.png).

## Speicherung und offene Abnahme

Migration **0014** ergänzt ausschließlich account_help_state mit account_id und dismissed_at. Erst der ausdrückliche CSRF-geschützte POST speichert die eigene Ausblendung, zusammen mit einem Audit ohne weitere Profildaten. Öffnen der Übersicht/Hilfe erzeugt keinen Präferenzdatensatz. Mehrfaches Ausblenden ist unschädlich; ein Auditfehler rollt die Änderung zurück. Reguläres erlaubtes Kontolöschen entfernt den Eintrag mit. Die vorhandenen Rollen, Passwörter, Sprache, Chats, Avatare, Anschriften und Nachweise bleiben erhalten.

260 Pythonprüfungen einschließlich neun neuer Hilfe-Fälle sowie Desktop-/Mobilbrowser erfolgreich. Browser bei 1440/390 px: englischer Einstieg, alle drei Anleitungen, persistenter Sprachwechsel, dauerhaftes Ausblenden, zweiter Browserkontext, öffentliche Hilfe, wartendes Konto und kompletter Pflichtpasswortwechsel mit anschließendem Einstieg. Keine fehlenden Formularlabels, defekten Bilder oder horizontaler Überlauf. Englischer Einstieg Desktop und deutsche Haupthilfe mobil visuell kontrolliert.

Keine reale Installation oder echten Konten verändert. Update auf Schema 0014 und Benutzerabnahme von 0.5.13 bleiben offen.
