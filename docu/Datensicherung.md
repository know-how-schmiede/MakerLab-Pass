# Datenbanksicherung und Umzug in eine neue Installation

[README](../README.md) · [Installation](Installation-und-Updates.md) · [Betrieb](Betrieb.md) · [Datenbank](Datenbank.md) · [Timeline](Timeline.md)

**Version:** 0.6.16 · **Stand:** 15. Dezember 2026 · **Status:** lokal mit zwei synthetischen Installationen geprüft; reale Übernahme und Abnahme offen

## Aktuellen Stand exportieren

Als **System-Admin** anmelden und **Einstellungen → Datensicherung → Datenbanksicherung herunterladen** wählen. Andere Rollen dürfen weder diese Seite noch Export, Import oder Zielsicherungsdownloads verwenden. Das feste Matrixrecht **Vollständige Datenbanksicherungen exportieren und importieren** kann nicht delegiert werden. Der Export ist eine ZIP-Datei mit einer konsistenten SQLite-Datenbank und einem Manifest für Prüfung und Wiederherstellung. Ein normales Kopieren der laufenden Datenbankdatei ist dafür nicht erforderlich.

Enthalten sind Konten und Passwort-Hashes, Stammdaten, Berechtigungen, Einweisungen, hochgeladene PDFs/Bilder, Checklisten und persönliche Protokolle, Nachweise, externe Zertifikate, NFC-Kartenzuordnungen, Anwesenheiten, Chatverläufe und Datenbankeinstellungen einschließlich Datenbank-Audithistorie. **Logdateien sind nicht enthalten.** Die Dateilog-Warteschlange und der bisherige Exportstatus werden nicht übertragen, damit nach einem Import keine alten Dateilogs nacherzeugt werden.

Die Datei enthält persönliche Daten und notwendiges Schlüsselmaterial. Sie ist **nicht passwortverschlüsselt**; außerhalb öffentlich zugänglicher Verzeichnisse aufbewahren und über einen geeigneten geschützten Weg übertragen. ZIP-Inhalt und Manifest unverändert lassen. Downloadantworten werden nicht im Browsercache gespeichert.

![Datenbankexport und bestätigter Import als System-Admin, synthetischer Desktoptest](screenshots/backup-hiwi-datensicherung-desktop.png)

[Datensicherung mobil](screenshots/backup-hiwi-datensicherung-mobil.png).

## In einer neuen Installation einspielen

1. Neue Zielinstallation regulär einrichten. Für den Umzug möglichst denselben MakerLab-Pass-Stand verwenden; das Datenbankschema muss übereinstimmen, aktuell **0024**. Die Zielfelder und Datenbankstruktur werden zusätzlich geprüft. Ein neuerer oder älterer Schema-Stand wird nicht automatisch angepasst.
2. Einen **System-Admin der Zielinstallation** anlegen und dort anmelden. Die neue Installation vor dem Import noch nicht für die allgemeine Nutzung freigeben. Genügend Speicher für Upload, entpackte Datenbank, Zielsicherung und SQLite-WAL bereitstellen.
3. **Einstellungen → Datensicherung → Vollständige Sicherung importieren** öffnen und die exportierte ZIP-Datei wählen. Maximale Sicherungsdatei und entpackte Datenbank: jeweils **512 MiB**. Bei größeren Beständen zunächst ein separates Betriebsverfahren planen; Aufteilen oder selektives Einspielen ist in dieser Version nicht vorgesehen.
4. Das **aktuelle Passwort des angemeldeten Ziel-System-Admins** eingeben, **RESTORE** eintippen und die Checkbox zum vollständigen Ersatz bestätigen. **Daten durch Sicherung ersetzen** wählen. Alle bisherigen Zieldaten werden ersetzt; es findet keine Zusammenführung statt.
5. Die Anwendung prüft die Sicherung und erstellt vor der ersten Zieländerung eine vollständige Zielsicherung. Erst danach wird der Datenbestand atomar übernommen. Beschädigte ZIPs, fremde Dateien/Pfade, unpassende Prüfsummen/Strukturen, ungültige Verweise oder fehlende eingerichtete aktive System-Admins verhindern die Übernahme. Ein Fehler während der Übernahme rollt den Datenersatz zurück.
6. Nach Erfolg erfolgt die Abmeldung. Jetzt mit einem **Konto und Passwort aus der importierten Quellsicherung** anmelden. Der zuvor für den Import angelegte Zieladmin ist nur dann weiter vorhanden, wenn er auch in der Quellsicherung enthalten war.
7. E-Mail-Einstellungen als System-Admin prüfen und bei Bedarf bewusst wieder aktivieren. Vorhandene Konten, private Dateien, Einweisungsstände, Nachweise und Chatverläufe stichprobenartig prüfen. Für NFC-Geräte die neue Serveradresse und lokale HTTPS-/Stationsanbindung prüfen. Erst danach die Zielinstallation freigeben.

Alle Portal-/Terminalsitzungen und laufenden Scans werden verworfen. Unverbrauchte Bestätigungs-/Reset-/E-Mail-Änderungslinks werden ungültig. Ausstehende Mails werden abgebrochen, **SMTP wird deaktiviert**, um alte Zustellungen nicht auf der neuen Installation auszulösen. Gespeicherte fachliche Zustände und Mailkonfiguration bleiben ansonsten erhalten. Neue benötigte Kontolinks über die normalen Wege anfordern.

Serveradresse, lokale Anwendungskonfiguration, HTTPS-/Proxykonfiguration, private Zertifikatsschlüssel, installierte Programme und externe Dateien werden **nicht** ersetzt oder aus dem Quellsystem installiert. Die Datenbank enthält die nötigen Dateien der Anwendung bereits als BLOBs. Verschlüsselte Daten und NFC-UID-Zuordnungen bleiben durch eine neu unter dem Zielschlüssel verschlüsselte Datenkey-Ablage verwendbar. Die lokale Cookie-Signierung bleibt beim Zielschlüssel. Alte Logdateien im Ziel werden durch den Import weder übernommen noch gelöscht.

Für einen endgültigen Umzug die Nutzung des Quellsystems vor dem letzten Export anhalten beziehungsweise organisatorisch sperren, damit danach keine neuen, im Ziel fehlenden Änderungen entstehen. Eine Sicherung ist ein Zeitpunktstand, keine laufende Synchronisation. Auch bereits früher gelöschte Chatdaten können in einer älteren Sicherung noch vorhanden sein; das bestehende Lösch-/Aufbewahrungsverfahren nach einer Rücksicherung beachten.

## Zielsicherung und Rückkehr

Vor jedem gültigen Import wird unter dem privaten Datenverzeichnis in **backups/** eine Datei **pre-import-…zip** angelegt. Unter **Sicherungen vor dem Import** stehen die zehn neuesten Dateien als ausschließlich für System-Admins zugängliche Downloads. Ältere Dateien bleiben auf dem Server erhalten; keine automatische Löschung. Die Dateien werden mit privaten Dateirechten angelegt. Der lokale Sicherungspfad ersetzt keine Sicherung außerhalb des Servers.

Eine heruntergeladene Zielsicherung lässt sich über denselben bestätigten Import wiederherstellen. Dafür mit einem System-Admin des dann aktuellen Bestands anmelden. Dabei gelten wieder vollständiger Ersatz, neue vorherige Zielsicherung, Abmeldung und deaktivierter Mailversand. Wenn die automatische Zielsicherung nicht erstellt werden kann, beginnt keine Zieländerung. Bei einem späteren Importfehler bleibt die vorab erstellte Zielsicherung erhalten.

## Betrieb hinter einem Reverse Proxy

Das normale Backendupdate erzeugt den Webdienst mit **300 Sekunden Gunicorn-Zeitlimit** für die begrenzten synchronen Sicherungsvorgänge. Diese Änderung wirkt nach regulärer Übernahme der neuen Dienstdatei. Ein reales Serverupdate wurde durch die lokale Entwicklung nicht durchgeführt.

Beim vorhandenen Reverse Proxy für **/admin/settings/backups/import** eine Uploadgrenze von **513 MiB** einschließlich Formularrahmen und passende Proxy-Zeitlimits vorsehen. Bei NGINX sind die ergänzenden Direktiven in der passenden vorhandenen Location beispielsweise:

```nginx
client_max_body_size 513m;
proxy_read_timeout 300s;
proxy_send_timeout 300s;
```

Bestehenden Upstream, Header, HTTPS- und Zugriffsschutz beibehalten; keine pauschale Öffnung eines anderen Backendports. Die Flask-Grenze für die eigentliche Datei bleibt 512 MiB, andere Formulare behalten ihre bisherigen Grenzen. Für Downloadantworten ebenfalls ausreichend Proxy-Lesezeit vorsehen. Während der begrenzten Sicherungs-/Importtransaktion können andere Schreibzugriffe warten oder eine temporäre Nichtverfügbarkeit melden; ein kurzes Wartungsfenster verwenden. Speicherkapazität und Zeitbedarf mit dem tatsächlichen Bestand separat abnehmen.

## Prüfstand und spätere Erweiterungen

Lokal geprüft: ausschließlich System-Admin-Zugriff und CSRF, Export ohne Logdateien und alte Dateilogwarteschlange bei erhaltener Quellhistorie, Import zwischen getrennten Installationen mit unterschiedlichen lokalen Schlüsseln, Erhalt von Konten/Datei-BLOBs/NFC-Zuordnungen/verschlüsselten Daten, unveränderte Zielkonfiguration, erneute Anmeldung, Zielsicherung sowie Ablehnung beschädigter oder inkompatibler Sicherungen. Ein erzwungener Fehler nach dem Datenersatz und ein Fehler beim abschließenden Audit-Commit bestätigen den vollständigen Rollback einschließlich weiterhin gültiger alter Zielsitzung. Der Browserablauf bestätigt den Import in eine zweite Installation und den anschließenden Zielsicherungslink. Vollständige Regression mit **482 Pythonprüfungen** und **38 Betriebsskripttests** erfolgreich. [Aktuelle Regressionsergebnisse](Timeline.md) und [Browsernachweis](Oberflaechenpruefung.md#lokale-prüfung-0610-datensicherung-und-hiwi-ansichten).

Reales Backendupdate, Reverse-Proxy-Limits, Rücksicherung mit echtem Datenvolumen und Nutzerabnahme bleiben offen. **Selektiver Export und Import von Nutzern, Stammdaten und Einweisungen folgt erst später.** Diese Version bietet ausschließlich die vollständige Sicherung und den vollständigen Ersatz.
