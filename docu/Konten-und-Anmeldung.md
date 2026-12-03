# Konten und Anmeldung

[README](../README.md) · [Roadmap](Roadmap.md) · [Arbeitsanweisung](Arbeitsanweisung-Codex.md) · [Datenbank](Datenbank.md) · [Betrieb](Betrieb.md) · [Timeline](Timeline.md)

**Version:** 0.2.0 · **Stand:** 3. Dezember 2026 · **Status:** lokal implementiert und geprüft; Update und Mailabnahme im LXC offen

## Umfang und bestätigte Entscheidungen

Die Anwendung bietet Anmeldung, Abmeldung, serverseitige Sitzungen, Selbstregistrierung, E-Mail-Bestätigung, Passwort-Reset, eigenes Profil, E-Mail-/Passwortänderung, Kontofreischaltung sowie Konten- und Stammdatenverwaltung. Neue selbst registrierte Konten erhalten ausschließlich `participant` und `pending`. E-Mail-Bestätigung und anschließende Freischaltung durch Staff, Admin oder System-Admin sind getrennte Schritte. Ein NFC-Tag ist dafür nicht nötig.

Am 3. Dezember 2026 hat der Nutzer `@hs-pforzheim.de` als erste erlaubte Domain bestätigt und eine **im Backend von Admins bearbeitbare, kommagetrennte Liste** verlangt. Migration `0002` legt `hs-pforzheim.de` einmalig an. Admins und System-Admins ändern die Liste unter **Settings → Allowed registration domains**. Ein führendes `@`, Großschreibung und Leerraum um Einträge werden normalisiert; doppelte Werte zusammengeführt. Nur exakt eingetragene Domains gelten, keine automatischen Subdomains. Die leere Liste sperrt Selbstregistrierung. Änderungen gelten ebenfalls bei E-Mail-Wechseln; vorhandene bestätigte Adressen bleiben erhalten.

Die Organisation ist verpflichtend. Die vorhandene Vorauswahl „Fakultät für Technik“ kann der System-Admin ändern. Studiengänge müssen zunächst im Backend gepflegt werden; es werden keine erfundenen realen Studiengänge ausgeliefert. Studierende in einer Fakultät brauchen einen passenden aktiven Studiengang. Bei Organisationen entfällt das Feld. Ein Organisationswechsel setzt die bisherige Studiengangsauswahl in der Oberfläche zurück; der Server prüft die Kombination unabhängig davon. Bestehende inaktive Zuordnungen bleiben lesbar und können unverändert gespeichert werden. Geburtsdatum und Rückrufnummer sind vorläufig optional; deren endgültige Pflicht und Aufbewahrung sind vor dem Einsatz mit echten Personen abzustimmen.

## Rechte und Kontozustände

| Rolle / Zustand | Verfügbare Kontofunktionen |
|---|---|
| Nicht angemeldet | Anmeldung, Registrierung bei aktivem Mailtransport und erlaubten Domains, neutrale Reset-Anforderung |
| Noch nicht bestätigt oder freigeschaltet | Anmeldung und eigene Übersicht mit ausstehenden Schritten; bei fehlender E-Mail-Bestätigung erneute Mail anfordern |
| Participant, aktiv und bestätigt | Eigenes Profil und eigene E-Mail-/Passwortänderung; keine fremden Konten oder Verwaltungsfunktionen |
| Staff | Teilnehmerkonten suchen und erforderliche Angaben lesen, bestätigte ausstehende Teilnehmerkonten freischalten |
| Admin | Zusätzlich ungeschützte Konten einladen, Profile bearbeiten, sperren, entsperren und löschen; Domainliste bearbeiten |
| System-Admin | Zusätzlich Rollen vergeben, geschützte System-Admin-Konten und Stammdaten/Sitzungseinstellungen verwalten |

Ein Admin darf keine Rollen vergeben und keine System-Admin-Konten lesen oder ändern. Das letzte aktive bestätigte System-Admin-Konto kann nicht gelöscht, gesperrt oder herabgestuft werden. Eine Entsperrung setzt den Status auf `pending`; eine erneute Freischaltung bleibt erforderlich. Rollenwechsel, Sperre, Passwort-Reset sowie Passwort-/E-Mail-Wechsel widerrufen betroffene Sitzungen und offene Tokens. Die Rolle wird bei jeder Anfrage erneut aus der Datenbank geprüft.

Die Verwaltungsanlage versendet eine Einladung zur E-Mail-Bestätigung und erzeugt kein bekanntes Anfangspasswort. Nach Bestätigung setzt die Person ihr Passwort über **Forgot your password?**. Anschließend erfolgt die Teamfreischaltung. Ein Admin kann so auch Personen außerhalb der Selbstregistrierungsdomains ausdrücklich einladen; deren spätere E-Mail-Änderungen unterliegen der Domainliste.

Die Löschung verlangt die ausdrückliche Texteingabe `DELETE`. Konto, Profil, Sitzungen, Tokens und zugehörige Mailaufträge werden entfernt; Audit-Ereignisse bleiben mit gelöschten Fremdschlüsselreferenzen erhalten. Der Löschvorgang bewahrt die ehemalige numerische Konto-ID als Metadatum. Es gibt noch keine Nachweise, Zertifikate oder Chats; deren spätere Modelle müssen eine Löschung entsprechend den festzulegenden Aufbewahrungsregeln blockieren oder erweitern. Bis zur Abstimmung mit der Hochschule nur synthetische Testkonten verwenden.

## Ersten System-Admin bereitstellen

Ein bereits per Runtime angelegter aktiver Bootstrap-Admin bleibt mit seinem Passwort nutzbar. Migration `0002` übernimmt vorhandene aktive, administrativ provisionierte Konten als bestätigt; ausstehende oder gesperrte Konten erhalten keine Bestätigung. Alte Profile ohne Organisation bleiben beim Upgrade erhalten und können anschließend ergänzt werden.

Falls noch kein System-Admin existiert, in der Proxmox-Konsole des Server-LXC als root interaktiv aufrufen:

```bash
runuser -u makerlab-pass -- env MAKERLAB_PASS_CONFIG=/etc/makerlab-pass/config.toml /opt/makerlab-pass/current/.venv/bin/python /opt/makerlab-pass/current/tools/runtime.py create-admin
```

Namen, E-Mail und ein mindestens zwölf Zeichen langes Passwort eingeben; das Passwort wird verdeckt abgefragt. Es gibt kein ausgeliefertes Standardpasswort. Anschließend am Arbeitsplatzbrowser die installierte Serveradresse mit `/login` öffnen. Dieser Ablauf setzt ein tatsächlich eingespieltes 0.2.0 voraus; die bisherige Nutzerinstallation ist weiterhin als 0.1.2 dokumentiert.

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
| Migration 0001 → 0002 mit befülltem Konto, Passwort-Hash und Audit | Automatisiert; Daten erhalten, wiederholbare Migration | Offen |
| Registrierung, Bestätigung und getrennte Freischaltung | Automatisiert einschließlich Pending-/Staff-/Fremdzugriffen | Offen |
| Domainliste durch Admin, Kommas, führendes @, exakte Domains, leere Liste | Automatisiert; Nutzerentscheidung umgesetzt | Offen |
| Passwort-Reset, E-Mail-Wechsel, einmaliger Tokenverbrauch | Automatisiert einschließlich parallelem Verbrauch und Sitzungswiderruf | Echte Mailzustellung offen |
| Rollenwechsel, Sperre, geschützte Konten, letzter System-Admin | Automatisiert | Offen |
| Profilkombinationen, inaktive Bestandszuordnung, Ausgabe-Escaping | Automatisiert | Offen |
| CSRF, neutrale Reset-Antwort, sichere Rücksprünge, gemeinsame Limits, Sitzungsablauf | Automatisiert | Proxy/HTTPS und reale mehrere Worker offen |
| Audit-Fehler rollt Datenänderung zurück; Löschung erhält Verlauf | Automatisiert mit Fehler-Injektion | Wiederherstellung offen |
| Queue, parallele Versandprozesse, Dateitransport, SMTP-Fehler und Abbruch veralteter Aufträge | Automatisiert mit temporären Daten / simuliertem SMTP-Fehler | SMTP-TLS, Absender und Zustellung offen |
| Oberfläche | Lokaler Browsercheck für Anmeldung, Registrierung, Übersicht, Profil, Verwaltung und Einstellungen bei 1440/390 px | Nutzerabnahme offen |

Die Installation wurde am 3. Dezember 2026 vom Nutzer erneut allgemein bestätigt; ohne weitere Versions-/Statusausgabe bleibt der belegte installierte Serverstand 0.1.2. 0.2.0 wurde lokal umgesetzt. Veröffentlichung, reales Update, SMTP-Daten, Testzustellung, Studiengangsliste und Betriebs-/Datenschutzfreigabe sind noch nicht bestätigt.
