# Einweisungen erstellen und bearbeiten

[README](../README.md) · [Konten und Anmeldung](Konten-und-Anmeldung.md) · [Oberflächenprüfungen](Oberflaechenpruefung.md) · [Betrieb](Betrieb.md) · [Timeline](Timeline.md)

**Version:** 0.3.0 · **Stand:** 3. Dezember 2026 · **Status:** Lokal implementiert und geprüft; Serverupdate, fachliche Pilotinhalte und Nutzerabnahme offen

## Ablauf und Einstieg

Teilnehmende können veröffentlichte Einweisungen unter **My Training** selbst starten. Eine vorherige Zuweisung ist nicht erforderlich. Eine Teilnahme besteht aus Pflichtinhalten und einer ausdrücklichen Lesebestätigung. Je nach Einweisung folgen ein Quiz, eine Praxisbestätigung und/oder eine zusätzliche Team-Bestätigung. Erst wenn alle Bedingungen erfüllt sind, entsteht ein befristeter Nachweis. Wiederholungen erzeugen neue Teilnahmen und Nachweise; frühere Abschlüsse bleiben erhalten.

Admins erreichen die Modulverwaltung über **My Training → Manage modules**. Welche Teamfunktionen verfügbar sind, legt der System-Admin unter **Settings → Permissions** fest. Neue Rechte werden dort als eigene Zeilen ergänzt. Bei einer schon gespeicherten Matrix beginnen neu hinzugekommene konfigurierbare Rechte ausgeschaltet; bestehende Entscheidungen bleiben erhalten. Die früher vorbereiteten Rechte für Modulverwaltung, Zuweisung und Praxis sind jetzt angebunden.

Es werden keine fachlichen Einweisungen automatisch installiert. Die folgenden Screenshots zeigen ausschließlich synthetische Inhalte einer isolierten lokalen Testinstanz. Sie dienen der Erklärung der Bedienung und sind keine Designvorlagen oder fachlich freigegebenen Sicherheitsunterlagen.

## Vorgaben für neue Einweisungen festlegen

1. Mit dem Recht **Change defaults for new training versions** unter **Settings → Training defaults** wechseln.
2. Die Gültigkeitsdauer in Tagen, die Bestehensgrenze und die benötigten Schritte wählen.
3. **Save training defaults** wählen. Bestehende Entwürfe, veröffentlichte Versionen und Nachweise ändern sich dadurch nicht.

Ohne gespeicherte Vorgaben startet ein neuer Entwurf mit 365 Tagen Gültigkeit, deaktiviertem Quiz, 100 % Bestehensgrenze bei aktiviertem Quiz, erforderlicher Praxis und ohne zusätzliche Team-Bestätigung. Das sind bearbeitbare Startwerte. Gültigkeit: 1–3650 Tage; Bestehensgrenze: 1–100 %. Für jede einzelne Version lassen sich alle Werte ändern. Eine kopierte Version übernimmt die Bedingungen ihrer Vorlage, ein leerer neuer Entwurf die aktuellen Vorgaben.

![Einweisungsvorgaben in den Settings, lokaler Stand 0.3.0](screenshots/einweisung-vorgaben-desktop.png)

[Mobile Ansicht der Vorgaben](screenshots/einweisung-vorgaben-mobil.png)

## Eigene Einweisung erstellen

1. **My Training → Manage modules** öffnen. Unter **Create a module** einen eindeutigen Code, den Titel und die Inhaltssprache eingeben, etwa `en` oder `de`.
2. Mit **Create draft** einen Entwurf anlegen. Er ist nur für berechtigte Inhaltseditoren sichtbar.
3. Titel, Beschreibung, eine Ansprechperson für Rückfragen und die Abschlussbedingungen pflegen. **Save conditions** speichert diese Angaben.
4. Unter **Add a content page** Seitennummer, Titel und Text eingeben. Benötigte Seiten als **Required page** markieren und **Add page** wählen. Die Reihenfolge folgt den Seitennummern. Texte werden als Klartext angezeigt; HTML wird nicht ausgeführt.
5. Unter der gespeicherten Seite **Add a PDF or image** öffnen, Datei und gegebenenfalls Bildbeschreibung wählen und **Upload file** verwenden. Mehrere Dateien je Seite sind möglich. Eine optionale HTTPS-Videoverknüpfung öffnet das Video separat.

Unterstützt werden PDF, PNG, JPEG und WebP bis **8 MiB je Datei**, höchstens 16 Dateien je Seite. Bilder müssen eine Beschreibung haben und dürfen höchstens 16 Megapixel umfassen. PDFs werden als verknüpfte Unterlagen heruntergeladen, Bilder direkt auf der Seite angezeigt. Es handelt sich um Unterrichtsmaterial, nicht um den späteren Upload persönlicher Zertifikatsnachweise. ZIP-/SCORM-Kurspakete werden nicht importiert.

[Editor auf dem Desktop](screenshots/einweisung-editor-desktop.png) · [Editor mobil](screenshots/einweisung-editor-mobil.png)

## Verständnisfragen und Veröffentlichung

Unter **Add a quiz question** die Frage und zwei bis vier Antwortmöglichkeiten eingeben. Genau eine Antwort ist richtig. Die Frage mit **Add question** übernehmen. Bei aktiviertem Quiz muss die Version mindestens eine Frage enthalten; bei deaktiviertem Quiz werden vorhandene Fragen nicht abgefragt. Teilnehmende erhalten keine Korrektheitsmarker im HTML. Nach einem Versuch wird das Ergebnis angezeigt; Wiederholungen sind möglich, begrenzt auf 20 Abgaben pro Teilnahme innerhalb von 15 Minuten.

Vor **Publish version** müssen mindestens eine Pflichtseite, eine Ansprechperson und die erforderlichen Quizfragen vorhanden sein. Die Inhalts- und Bedingungsprüfung ausdrücklich bestätigen. Anschließend ist die veröffentlichte Version für Teilnehmende verfügbar und unveränderlich: Texte, Dateien, Antworten und Abschlussbedingungen können nicht nachträglich überschrieben werden.

Änderungen unter **Manage modules → Add a version or language** als neuen Entwurf anlegen. Entweder eine vorhandene Version samt Seiten, Dateien, Fragen und Bedingungen kopieren oder leer mit aktuellen Vorgaben beginnen. Sprachfassungen haben eigene Versionsnummern und werden getrennt veröffentlicht; eine Kopie übersetzt die Inhalte nicht automatisch. Für jeden Einweisungstyp und jede Sprache wird im Katalog die jüngste veröffentlichte Version angeboten. Begonnene Teilnahmen bleiben an ihrer ursprünglichen Version.

## Einweisung selbst starten und fortsetzen

1. **My Training** öffnen und unter **Available modules** die gewünschte Sprachfassung über **Start / resume** wählen.
2. Die Inhaltsseiten öffnen, Unterlagen durcharbeiten und jeweils **Mark as read and return** wählen. Reines Aufrufen der Seite zählt nicht als Lesebestätigung.
3. Nach allen Pflichtseiten die gemeinsame Lesebestätigung setzen und **Confirm reading** wählen.
4. Falls erforderlich, **Take quiz** öffnen, je Frage eine Antwort auswählen und **Submit answers** wählen. Bei nicht bestandenem Test erneut versuchen oder die Unterlagen wiederholen.
5. Falls Praxis oder zusätzliche Team-Bestätigung erforderlich sind, die angegebene Ansprechperson kontaktieren. Der Fortschritt zeigt die noch fehlenden Schritte.

**Your attempts** setzt eine begonnene Teilnahme mit ihrem gespeicherten Fortschritt fort. Ein erneuter Start derselben noch offenen Version öffnet dieselbe Teilnahme. Nach ihrem Abschluss beginnt ein weiterer Start eine neue Wiederholung. Wird eine neue Version veröffentlicht, kann sie zusätzlich begonnen werden; die vorhandene Teilnahme ändert sich dadurch nicht.

[Katalog Desktop](screenshots/einweisung-katalog-desktop.png) · [Katalog mobil](screenshots/einweisung-katalog-mobil.png) · [Inhaltsseite Desktop](screenshots/einweisung-inhalt-desktop.png)

<img src="screenshots/einweisung-inhalt-mobil.png" alt="Mobile Inhaltsseite mit Bild, PDF-Download und ausdrücklicher Lesebestätigung, lokale Testdaten 0.3.0" width="390">

[Quiz Desktop](screenshots/einweisung-quiz-desktop.png) · [Quiz mobil](screenshots/einweisung-quiz-mobil.png)

## Praxis und Abschlüsse als Team bestätigen

Unter **Accounts → Open account → Training progress and records** stehen die Teilnahmen und Nachweise einer Person. Die bestehenden Datensatzgrenzen gelten weiterhin; ein Recht zur Praxisbestätigung allein erlaubt keinen Zugriff auf geschützte System-Admin-Konten.

- **Assign / enable module** weist ein Modul optional zu beziehungsweise hebt eine Zugriffspause auf. Teilnehmende benötigen diese Zuweisung grundsätzlich nicht zum Selbststart.
- **Pause access** unterbindet Selbststart und weitere Bearbeitung dieser Einweisung. Vorhandene Nachweise werden damit nicht widerrufen.
- **Confirm practical training** steht bei entsprechendem Recht nach Lesebestätigung und gegebenenfalls bestandenem Quiz bereit.
- **Confirm training completion** bestätigt eine zusätzlich konfigurierte Teamfreigabe. Falls Praxis verlangt wird, muss sie zuvor bestätigt sein.
- **Record completed in-person training** erfasst einen bereits vollständig erfüllten Präsenzabschluss. Version und vergangenes Abschlussdatum wählen und ausdrücklich bestätigen, dass alle Bedingungen einschließlich erforderlicher Praxis erfüllt sind. Das Ablaufdatum ergibt sich aus der gewählten Version.

Niemand kann die eigene Praxis, den eigenen zusätzlichen Teamabschluss oder einen eigenen Präsenznachweis bestätigen. Dafür ist eine zweite berechtigte Person erforderlich. Gesperrte, noch nicht aktive oder noch im Erstpasswortwechsel befindliche Konten können keine neuen Abschlüsse erhalten.

[Teamansicht Desktop](screenshots/einweisung-teambestaetigung-desktop.png) · [Teamansicht mobil](screenshots/einweisung-teambestaetigung-mobil.png)

## Nachweise, Wiederholung und Widerruf

Ein Nachweis entsteht automatisch, sobald alle Bedingungen der konkreten Teilnahme erfüllt sind. Die Gültigkeitsdauer beginnt am Abschlusstag, nicht beim Start. Abschluss- und Ablaufdaten werden für `Europe/Berlin` berechnet; **Valid through** gilt einschließlich dieses Datums. Unter **Your records** beziehungsweise in der Teamansicht sind **Valid**, **Expired** und **Revoked** erkennbar.

Mit dem Recht **Revoke training records** kann das Team einen Nachweis mit Begründung widerrufen. Er bleibt in der Historie sichtbar. Andere gültige Nachweise derselben Einweisung werden dadurch nicht widerrufen. Archivieren einer Version oder eines gesamten Moduls verhindert neue Starts und weitere Bearbeitung, erhält jedoch Fortschritt, Dateien und bereits erstellte Nachweise. Archivieren allein macht einen gültigen Nachweis nicht ungültig.

![Abgeschlossene Teilnahme mit befristetem Nachweis und getrennten Bestätigungen, lokale Testdaten 0.3.0](screenshots/einweisung-abschluss-desktop.png)

[Mobile Abschlussansicht](screenshots/einweisung-abschluss-mobil.png)

Konten mit Einweisungshistorie können vorerst nicht physisch gelöscht werden; stattdessen sperren. Die Aufbewahrungs-/Löschregeln müssen vor dem Produktivbetrieb festgelegt werden. Diese Nachweise steuern in 0.3.0 weder Türen noch Maschinen. Erinnerungsmails, persönliche PDF-Zertifikate, Gerätefreigaben und NFC-Auswertung folgen in späteren Schritten.

## Technischer Prüfstand und offene Abnahme

Migration **0005** ergänzt Einweisungstypen, Sprachversionen, Seiten, geschützte Datei-Inhalte, Fragen/Antworten, Zuweisungen, Teilnahmen, Lesefortschritt, Quizabgaben und Nachweise. Datei-Inhalte liegen in der Anwendungsdatenbank und werden mit ihr gesichert. Änderungen, Bestätigungen, Abschlüsse und Widerrufe teilen dieselbe Transaktion mit dem Audit-Eintrag. Versionierungs- und Vorgabenformulare erkennen veraltete Bearbeitungsstände.

Die Bildprüfung nutzt die Formatbeschränkung und Validierungsfunktionen von [Pillow](https://pillow.readthedocs.io/en/stable/reference/Image.html). PDFs erhalten eine Formatkennungsprüfung und werden ausschließlich als Download ausgeliefert; es erfolgt keine automatische Umwandlung von PDF-Seiten in interaktive Inhalte. Alle Dateien werden über authentifizierte Routen ausgeliefert. Entwurfsdateien bleiben Inhaltseditoren vorbehalten; alte Dateien bleiben für die eigene Teilnahme abrufbar.

Automatisiert geprüft sind der gesamte Abschlussablauf einschließlich Quizfehler und Wiederholung, getrennte Praxis-/Teamrechte, Zugriff auf fremde Teilnahmen, manipulierte Antworten/Seiten, Selbstbestätigungsverbot, paralleler Start/Abschluss, Archivierung, Zugriffspause, Versionserhalt, Uploadschutz, Matrixwiderruf in bestehenden Sitzungen, Audit-Rollback und Upgrade ab 0004 mit erhaltener Matrix. Der vollständige Browsertest erstellt einen synthetischen Kurs mit Bild/PDF und Quiz, veröffentlicht ihn, absolviert ihn mit einer anderen Person und prüft Darstellung bei 1440/390 px sowie einen unberechtigten direkten Bestätigungsaufruf.

Offen sind das tatsächliche Serverupdate auf 0.3.0, fachlich freigegebene Pilotinhalte, die Nutzerabnahme mit den eigenen Unterlagen und die Wiederherstellung einer befüllten Sicherung. Einweisungsvorgaben und Rollenrechte nach dem Update bewusst prüfen; neu ergänzte Rechte werden in einer bereits gespeicherten Matrix nicht automatisch erteilt.
