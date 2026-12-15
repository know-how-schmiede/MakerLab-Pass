# Oberflächensprache

[README](../README.md) · [Konten und Anmeldung](Konten-und-Anmeldung.md) · [Einweisungen](Einweisungen.md) · [Oberflächenprüfung](Oberflaechenpruefung.md) · [Timeline](Timeline.md)

**Version:** 0.6.16 · **Stand:** 15. Dezember 2026

## Öffentliche Startseite auf Deutsch ab 0.6.16

Der vorab freigegebene deutsche Textentwurf gilt ausschließlich für die öffentliche Startseite /. Dort werden deutsche Katalogtexte, HTML-lang de und Content-Language de ausgeliefert. Die Auswahl ist ausdrücklich festgelegt und erfolgt nicht anhand von Browserheader, IP-Adresse oder URL-Parametern. Englische Originalkennungen bleiben im Katalog vorhanden. Andere öffentliche Seiten behalten Englisch, die Anmeldeseite zusätzlich den zweisprachigen Spamhinweis aus 0.6.15. Persönliche Kontosprachen bleiben unverändert; angemeldete Nutzer werden von / zur eigenen Übersicht weitergeleitet.

Öffentliche Kacheltexte verwenden eigene Kennungen, damit die vorhandene Übersetzung **Termine für persönliche Einweisungen** im geschützten Portal unverändert bleibt. Root-/Login-/Portalsprachabgrenzung, unveränderte Kontopräferenz und Katalogabdeckung sind Teil der Regressionen.

## Sprache im eigenen Profil wählen

1. Anmelden und **My profile** öffnen. Bei bereits gewähltem Deutsch heißt der Menüpunkt **Mein Profil**.
2. Unter **Interface language / Oberflächensprache** die Auswahl **Deutsch** oder **English** treffen.
3. **Save language / Sprache speichern** drücken. Die Seite wird unmittelbar in der gespeicherten Sprache angezeigt.

Die Auswahl wird am eigenen Benutzerkonto gespeichert. Sie bleibt nach Abmeldung, erneutem Anmelden und einem Neustart der Anwendung erhalten. Andere bereits angemeldete Sitzungen übernehmen sie bei der nächsten Anfrage beziehungsweise beim nächsten vollständigen Seitenaufruf. Eine bereits geladene Seite wird durch eine Sprachänderung in einem anderen Fenster nicht automatisch komplett neu übersetzt. Ein neues Gerät verwendet nach Anmeldung dieselbe Kontoeinstellung.

Das separate Sprachformular benötigt keine erneute Eingabe der übrigen Profildaten. Das Speichern der persönlichen Angaben verändert die Sprache nicht. Bei der Verwaltung eines fremden Kontos bleibt die eigene Oberflächensprache maßgeblich; die Sprachwahl ändert ausschließlich das angemeldete Konto.

Englisch bleibt der Standard für neue und bestehende Konten. Öffentliche Konto-/Hilfeseiten bleiben ohne angemeldetes Konto englisch; Ausnahme ist die ausdrücklich deutsch gestaltete Startseite / ab 0.6.16. Es gibt keine automatische Auswahl anhand von Browser, IP-Adresse oder URL-Parametern.

## Umfang und Inhalte

Übersetzt sind die Portalnavigation, Titelzeile, Profil und Kontoabläufe, Einweisungsablauf mit Lesebestätigung und Wissenstest, Zertifikate, Ablaufübersichten, Anwesenheit, Chat und Verwaltungsoberflächen. Auch Formularhinweise, zugängliche Beschriftungen, Statusanzeigen, häufige Validierungs- und Erfolgsmeldungen sowie dynamische Chat-Lesestatus und Netzwerkhinweise verwenden Deutsch.

Namen, E-Mail-Adressen, Chatnachrichten, Betreffe früherer Chats, Kursnamen, Organisations- und Studiengangsbezeichnungen, Begründungen, Fragen/Antworten, PDF-Texte und hochgeladene Dokumente sind gespeicherte Inhalte. Die Oberflächensprache übersetzt oder verändert diese nicht. Die Inhaltssprache einer Einweisung wird weiterhin bei deren Start ausgewählt. Ein begonnener Durchlauf bleibt an seine ursprüngliche Version gebunden. Der Markenslogan „Safety. Skills. Making.“ bleibt erhalten.

Die Spracheinstellung gilt für das Arbeitsplatzportal. Die getrennte NFC-Terminaloberfläche, ausgehende E-Mails und technische Betriebs-/Konsolenausgaben werden in diesem Schritt nicht lokalisiert. Fehlende neue Übersetzungsschlüssel fallen auf den englischen Originaltext zurück; neue Oberflächentexte müssen ausdrücklich in den Katalog aufgenommen werden. Einzelne zusammengesetzte technische Fehlermeldungen können weiterhin englisch erscheinen.

## Synthetische Bedienungsbilder

Alle Aufnahmen stammen aus temporären Testdaten, nicht aus echten Benutzerkonten.

| Ansicht | Desktop | Mobil |
|---|---|---|
| Sprachwahl Deutsch | [Aufnahme](screenshots/language-profil-de-desktop.png) | [Aufnahme](screenshots/language-profil-de-mobil.png) |
| Deutsche Startseite | [Aufnahme](screenshots/language-startseite-de-desktop.png) | [Aufnahme](screenshots/language-startseite-de-mobil.png) |
| Deutsche PDF-Bedienung, englischer Inhalt | [Aufnahme](screenshots/language-pdf-de-desktop.png) | [Aufnahme](screenshots/language-pdf-de-mobil.png) |
| Chat und unveränderter Nachrichtentext | [Aufnahme](screenshots/language-chat-de-desktop.png) | [Aufnahme](screenshots/language-chat-de-mobil.png) |
| Deutsche Berechtigungsmatrix | [Aufnahme](screenshots/language-berechtigungen-de-desktop.png) | [Aufnahme](screenshots/language-berechtigungen-de-mobil.png) |
| Zurück zu Englisch | [Aufnahme](screenshots/language-profil-en-desktop.png) | [Aufnahme](screenshots/language-profil-en-mobil.png) |

## Umsetzung und Prüfplan

Migration **0011** ergänzt `user_accounts.ui_language` mit `en` als Datenbankstandard und einer Beschränkung auf `en`/`de`. Kein Neuaufbau der referenzierten Kontotabelle. Namen, Passwort-Hashes, Rollen, Sitzungen, Chatverläufe und Quittungen bleiben erhalten. Die Migration läuft über den bestehenden Updateweg vor dem Appstart, niemals durch Web-Worker.

`POST /profile/language` verlangt eine gültige aktive Kontositzung und CSRF. Die Sprache wird gemeinsam mit `account.language_changed` gespeichert. Ungültige Werte werden abgewiesen. Ein Audit-/Datenbankfehler rollt die Auswahl zurück. Kein zusätzliches Recht, keine serverweite Spracheinstellung und keine Sprachpräferenz im Browser-LocalStorage.

Die zentrale Übersetzungsfunktion liegt in `makerlab_pass/i18n.py`, der deutsche Katalog in `makerlab_pass/translations/de.json`. Templates markieren ausschließlich Oberflächentext mit `_()`. Der vollständige deutsche Katalog wird nicht in den Browser übertragen; JavaScript erhält nur seine benötigten Meldungen als sicher codiertes JSON. HTML-`lang` und `Content-Language` entsprechen der Kontoeinstellung. Alle Ausgaben bleiben HTML-escaped.

| Prüfung | Lokaler Nachweis |
|---|---|
| Persistenz | Deutsch speichern, zweites angemeldetes Fenster, Abmelden/Anmelden und neue Appinstanz geprüft |
| Isolation und Validierung | Fremde Ziel-ID verändert nur eigene Sprache; andere Konten behalten ihre Auswahl; Browserheader/URL überschreiben nichts; CSRF und ungültige Sprachen abgewiesen |
| Datenbestand | Befülltes Schema 0010 mit Konten, Sitzungen, Chat, Quittungen und Audit nach Migration unverändert; englischer Standard, Wiederholung und Fremdschlüssel geprüft |
| Atomarität | Simulierter Auditfehler lässt die bisherige Sprache erhalten |
| Übersetzungsgrenzen | Namen, Nachrichtentexte und englische PDF-Inhalte bleiben unverändert; Katalogabdeckung für markierte Texte, Rollen/Rechte und JavaScript-Meldungen geprüft |
| Browser | Zwei Konten und zweite Nutzersitzung bei 1440/390 px; Sprachwechsel in beide Richtungen, Profil, Startseite, PDF, Chat und Berechtigungsmatrix geprüft |
| Dynamische Meldungen | Deutsche Chat-Lesebestätigung, ungelesener Hinweis nach Polling sowie Offlinefehler mit erhaltenem Entwurf geprüft |

Reproduktion: `.venv\Scripts\python.exe tools/preview_i18n.py`, anschließend `node tools/capture-i18n.mjs`. Nur Loopback-Port 8767, temporäre Datenbank und synthetische Konten; keine echten E-Mails. Pythonregression und Dokumentationsprüfung siehe [Oberflächenprüfung](Oberflaechenpruefung.md).

Die lokale Umsetzung ist keine reale LXC-Abnahme. Serverupdate auf 0.5.4 mit Schema 0011, Persistenz über echten Dienstneustart und Bedienungsabnahme im Nutzerbetrieb bleiben offen.
