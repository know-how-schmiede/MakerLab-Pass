# E-Mail, Zertifikate und Ablaufübersicht

[README](../README.md) · [Installation](Installation-und-Updates.md) · [Konten](Konten-und-Anmeldung.md) · [Einweisungen](Einweisungen.md) · [Betrieb](Betrieb.md) · [Timeline](Timeline.md)

**Version:** 0.6.17 · **Stand:** 15. Dezember 2026

Version 0.4.0 ergänzt SMTP im Backend, externe PDF-Zertifikate, Tätigkeitsregeln und automatische Ablaufmails. Die folgenden Bilder stammen aus einem isolierten lokalen Test mit synthetischen Konten und simuliertem Mailserver. Sie belegen keine echte E-Mail-Zustellung oder Installation von 0.4.0 im LXC. Die englische Anwendungssprache bleibt bestehen.

## Sprache des Spamhinweises ab 0.6.17

Der wichtige Spam-/Junkhinweis auf /login bleibt erhalten und folgt nun der aktiven Oberflächensprache. Ohne ausdrückliche temporäre Auswahl erscheint er auf Englisch. Bei der öffentlichen Sprachwahl Deutsch werden Hinweis und übrige Kontooberfläche deutsch angezeigt. Die feste gleichzeitige Ausgabe beider Sprachen aus 0.6.15 wird damit ersetzt. SMTP-Modus, Test-/Aktivierungssperre und Mailinhalte bleiben unverändert. [Sprachwahl](Sprachen.md#englisch-als-standard-und-temporäre-sprachwahl-ab-0617).

## Reale Teilabnahme 0.6.15 am 15. Dezember 2026

Der Nutzer bestätigt nach dem Update **eMail ist angekommen**. Der tatsächliche Empfang ist damit nachgewiesen. Ergänzende lesende HTTPS-Prüfung bestätigt auf dem Produktionsserver Version 0.6.15, Bereitschaftsrevision **2c01c7cd120191037d5dfac8f53cd2394daf38a2** sowie deutschen und englischen Spamhinweis im öffentlichen Login-HTML. Der zuvor offene Serverupdate-/Empfangsnachweis ist damit erbracht. Die tatsächliche Ablage im Posteingang oder Spamordner wurde noch nicht genannt.

Als nächster Bedienungsschritt auf der E-Mail-Seite den Teststatus prüfen und bei **accepted** **Versand aktivieren**, sofern noch nicht erfolgt. Eine erfolgreiche Testmail aktiviert den normalen Versand nicht automatisch. Nutzerbestätigung der Aktivierung und visuelle Desktop-/Mobilabnahme stehen noch aus; ebenso ein verschlüsselter SMTP-Zugang nach RZ-Abstimmung. Die folgenden älteren Prüfstände dokumentieren den jeweiligen Stand vor dieser Rückmeldung.

## SMTP-Relay ohne Verschlüsselung ab 0.6.15

Auf ausdrücklichen Nutzerwunsch steht unter **Einstellungen → E-Mail → Verschlüsselung** zusätzlich **Ohne Verschlüsselung (Relay ohne Anmeldung)** zur Auswahl. Dieser Modus überträgt E-Mail-Inhalte im Klartext und ist für das bestätigte interne Hochschul-Relay vorgesehen. Benutzername und Passwort bleiben leer; ein früher gespeichertes Passwort vor dem Wechsel ausdrücklich über **Gespeichertes Passwort entfernen** löschen. Der Server lehnt Zugangsdaten bei diesem Modus ab, auch wenn Formulardaten manipuliert werden. STARTTLS bleibt die Vorgabe. Bei STARTTLS und direktem TLS bleiben Vertrauens-, Namens- und Gültigkeitsprüfung eingeschaltet; es gibt keinen automatischen Rückfall auf unverschlüsselten Versand.

Nach dem Backendupdate: SMTP-Host **141.47.2.1**, Port **25**, den freigegebenen unverschlüsselten Modus und Absender **makerpass@hs-pforzheim.de** speichern. **Test-E-Mail senden**, nach dem Versandlauf die Seite neu laden und sowohl den Status **accepted** als auch den tatsächlichen Empfang einschließlich Spamordner prüfen. Erst danach **Versand aktivieren**. Die Auswahl gilt für Testmails, Kontobestätigung/Passwortlinks, Chat und Ablauferinnerungen. Änderungen der Verbindung deaktivieren den normalen Versand und verlangen erneut einen erfolgreichen Test.

Der bisherige verschlüsselte SMTP-Test mit 0.6.14 scheitert bereits bei TLS: mail1.fh-pforzheim.de / 141.47.2.1 liefert ein selbstsigniertes Zertifikat mit Ablauf **11. April 2026** aus. Ein vertrauenswürdig hinterlegtes, aber abgelaufenes Zertifikat würde die Gültigkeitsprüfung weiterhin nicht bestehen. NeoFab ist laut Nutzeraufnahme ohne TLS/SSL und ohne Anmeldung konfiguriert. Der Nutzer hat denselben unverschlüsselten Relaybetrieb für MakerPass ausdrücklich freigegeben, bis das RZ einen geeigneten verschlüsselten Zugang bestätigt. Später im selben Auswahlfeld STARTTLS oder TLS und die bestätigten RZ-Werte setzen, speichern, erneut testen und aktivieren. Das HTTPS-Zertifikat der Webseite ist davon unabhängig.

### Prüfstand 0.6.15

Sechs neue Regressionen; alle **526 Pythonprüfungen** ohne Fehler oder ausgelassene Tests erfolgreich. Geprüft: bewusst gewähltes Plain-Relay in beiden Versandwegen, Test-/Aktivierungssperre, Geheimnisentfernung, Ablehnung von Anmeldung im Plain-Modus, fortbestehende TLS-Zertifikatsprüfung ohne Rückfall, spätere Rückkehr zu STARTTLS und zweisprachiger öffentlicher Spamhinweis. SMTP-Aufrufe sind in lokalen Tests simuliert; keine echte Mail versendet. Kein Schemawechsel, keine neue Bibliothek oder Dienstkonfiguration. Visuelle Desktop-/Mobilprüfung wegen ausgefallener Browsersteuerung noch offen. Veröffentlichung durch Nutzerfreigabe V0.6.15 autorisiert; reales Serverupdate, Relayberechtigung, Annahme/Zustellung und Versandaktivierung noch offen.

## LXC-Vorbereitung und verschobener Mailtest

Nutzerentscheidung vom 4. Dezember 2026: Die echten E-Mail-Funktionen können erst später geprüft werden. Diesen Test nicht als abgenommen behandeln und jetzt nicht voraussetzen. SMTP-Versand und Erinnerungen vorerst deaktiviert lassen; die übrigen Funktionen bleiben nutzbar.

Für die Anwendung sind keine zusätzlichen Proxmox-Sonderrechte, kein privilegierter Container und kein eigener Mailserver im LXC erforderlich. Das normale Anwendungsupdate installiert Abhängigkeiten und Migration 0007. Beim erstmaligen Wechsel von einer älteren Version auf 0.4.0 anschließend die Dienste mit dem **neu installierten** Skript einrichten:

```bash
bash /opt/makerlab-pass/current/script/setupMakerLabPassService
```

Der ältere Updater hat seine bisherigen Servicefunktionen bereits vor dem Versionswechsel geladen. Deshalb kann er die Mail-/Erinnerungstimer beim ersten Wechsel noch deaktiviert lassen. Der obige Schritt lädt die Funktionen des neuen Stands, schreibt die Units neu und aktiviert die Timer nach erfolgreicher Webbereitschaft. Bei einer frischen Installation mit 0.4.0 übernimmt das Setup dies bereits. Aktive Timer bedeuten keinen aktivierten Mailversand: Ohne aktivierten Transport beziehungsweise Erinnerungsregel bleiben die normalen Versand-/Planungsläufe ohne Versand.

Vor dem späteren Mailtest muss der Container den gewählten SMTP-Host per DNS auflösen und ausgehend auf dessen vorgegebenen Port zugreifen können, beispielsweise 587 für STARTTLS oder 465 für direktes TLS. Bestehende Proxmox-, Container- oder Netz-Firewalls gegebenenfalls dafür anpassen; ein zusätzlicher eingehender SMTP-Port ist nicht nötig. SMTP-Host, Zugangsdaten, Absender und Erinnerungsregeln werden im Backend gepflegt. Bei Uploadbegrenzung durch einen vorgeschalteten Webproxy gilt weiterhin das dokumentierte Limit von 20 MiB plus Formularrahmen für PDF-Routen.

## SMTP im Backend einrichten

Als System-Admin **Settings → Email** öffnen. Host, Port und den vom Mailanbieter vorgeschriebenen Transport eintragen: **STARTTLS** oder **TLS from connection start**. Bei STARTTLS und direktem TLS werden Zertifikate immer geprüft. Der ausdrücklich gewählte Modus ohne Verschlüsselung verwendet kein TLS und ist nur für ein vertrauenswürdiges Relay ohne Anmeldung vorgesehen. Benutzername und Passwort nur eintragen, wenn der Relayserver eine Anmeldung verlangt. Absenderadresse und optional Absendername sowie Reply-to festlegen.

1. **Save SMTP settings** wählen. Zugangsdaten werden verschlüsselt gespeichert; das Passwort erscheint beim erneuten Aufruf nicht. Ein leeres Passwortfeld behält das vorhandene Passwort. **Remove stored password** entfernt es ausdrücklich; bei einem Relay ohne Anmeldung auch den Benutzernamen leeren.
2. **Send test email** wählen. Die Testmail geht ausschließlich an die bestätigte Adresse des angemeldeten System-Admins. Der Versand läuft im Hintergrund, auch solange normaler Versand deaktiviert ist. Nach etwa 30 Sekunden die Seite neu laden.
3. Erst bei **Last test: accepted** lässt sich **Enable delivery** wählen. Zusätzlich den eigenen Posteingang prüfen: SMTP-Annahme bestätigt noch keine Zustellung. Nach Änderungen an der Verbindung ist ein neuer erfolgreicher Test nötig; Speichern deaktiviert den normalen Versand bis zur erneuten Freigabe.

![SMTP-Konfiguration, Aktivierung und Erinnerungsregeln auf dem Desktop, synthetischer Test](screenshots/zertifikate-mail-smtp-desktop.png)

![SMTP-Konfiguration auf einem schmalen Bildschirm, synthetischer Test](screenshots/zertifikate-mail-smtp-mobil.png)

Die Webanwendung benötigt keine systemd- oder Rootrechte. Setup, Service-Neueinrichtung und Update starten nach erfolgreicher Webbereitschaft den Versandtimer und den stündlichen Erinnerungstimer. Beide lesen bei jedem Lauf die aktuelle Backendkonfiguration. Deaktivierter Versand führt zu keinen normalen SMTP-Aufrufen. Die neue Backendkonfiguration hat Vorrang vor einem alten lokalen `[account_mail]`-Block; ohne gespeicherte Backendkonfiguration bleibt dieser kompatibel nutzbar.

Unter **Delivery queue** stehen die letzten 100 Aufträge je Warteschlange: Kontomails sowie Test-/Ablaufmails. **Queued**, **Sending**, **Sent**, **Failed** und **Cancelled** unterscheiden die Zustände. Fehler zeigen einen bereinigten Code. Mit dem Matrixrecht **Retry failed emails** lässt sich ein gescheiterter Auftrag erneut einreihen; Tokenablauf, Sperren, Empfängeränderungen und überholte Erinnerungen werden vor einem weiteren Versuch erneut geprüft. Testmails bleiben System-Admins vorbehalten.

## Automatische Ablaufmails einstellen

Unter **Settings → Email → Expiry reminders** die globale Regel aktivieren. Voreinstellung: 30 Tage Vorwarnung, ab 08:00 Uhr, `Europe/Berlin`; Erinnerungen sind zunächst ausgeschaltet. Mehrere unterschiedliche Vorwarnstufen, etwa `30, 7, 1`, sind möglich. Die Zeitzone berücksichtigt Sommer- und Winterzeit. Je Modul lässt sich eine eigene Regel speichern oder mit **Use global rule** wieder die globale Regel übernehmen.

Die globale Regel ist System-Admins vorbehalten. **Manage reminder overrides per training** steuert die Modulabweichungen. Der stündliche Hintergrundlauf berücksichtigt aktive Konten mit tatsächlich bestätigter Mailadresse, aktive Module und anerkannte, noch gültige Nachweise. Eine administrative Kontoanlage ohne Mailbestätigung allein genügt nicht für automatische Erinnerungen.

Pro Person und Einweisung zählt das längste nicht widerrufene Ablaufdatum. Nach längerer Unterbrechung wird nur die dringendste fällige Vorwarnstufe nachgeholt. Bereits abgelaufene Nachweise erzeugen keine rückdatierte Vorwarnung. Vor jedem Versand werden Status, Adresse, Regel und weiterhin bestehender Verlängerungsbedarf geprüft. Eine Verlängerung, Löschung oder ein Widerruf kann eine vorgemerkte Mail überflüssig machen. Ein abgebrochener, noch relevanter Auftrag kann für die inzwischen bestätigte neue Adresse neu geplant werden; bereits versendete Stufen werden nicht erneut geplant.

Die Mail enthält Modul, Frist, verbleibende Tage, Hinweise zu Wiederholung beziehungsweise persönlicher Einweisung und einen Link zum eigenen Trainingskatalog. Bei fehlender Anmeldung führt dieser über den Login zurück zu **My Training**. Eine Mail verlängert keinen Nachweis.

## Externe Zertifikate erlauben

Unter **Settings → Certificates** je Einweisung **Allow external certificates** festlegen. **Require separate personal instruction after acceptance** entscheidet, ob nach Anerkennung noch eine Praxisbestätigung nötig bleibt. Standard: externe PDFs aus, separate Praxis an. Es werden keine fachlichen Freigaberegeln automatisch angelegt.

![Zertifikatsrichtlinien je Einweisung, synthetischer Test](screenshots/zertifikate-mail-richtlinien-desktop.png)

Die Praxisanforderung wird beim Upload festgehalten. Spätere Änderungen der Richtlinie verändern bereits eingereichte Zertifikate nicht. Nur veröffentlichte Versionen aktiver, dafür freigegebener Module stehen für neue Uploads zur Wahl.

## PDF einreichen und prüfen

Teilnehmende öffnen **Certificates**, wählen die Einweisung und laden ihr Zertifikat als unverschlüsseltes PDF hoch. Die Grenze beträgt 20 MiB und 150 Seiten. Beschädigte und verschlüsselte Dateien werden abgewiesen. Das Portal zeigt **Pending review**; daraus entsteht noch kein gültiger Nachweis.

![Zertifikat einreichen, synthetischer Test](screenshots/zertifikate-mail-upload-desktop.png)

Berechtigte Teammitglieder öffnen **Certificate review**. Der Statusfilter unterscheidet offene, anerkannte, abgelehnte und gelöschte Einreichungen. Der private Download bleibt auf die einreichende Person und berechtigte Mitarbeitende beschränkt; die Konto- und System-Admin-Schutzgrenzen gelten auch bei direkten Links.

![Prüfliste externer Zertifikate, synthetischer Test](screenshots/zertifikate-mail-pruefliste-desktop.png)

In der Einreichung PDF-Inhalt, Person und Einweisung prüfen. Bei Anerkennung Abschluss- und Ablaufdatum eintragen und **Accept certificate** wählen. Das Abschlussdatum darf nicht in der Zukunft liegen; das Ablaufdatum nicht vor dem Abschlussdatum. Eine Ablehnung benötigt eine Begründung, die die Person in ihrer Liste sehen kann. Eigene Zertifikate dürfen nicht selbst anerkannt oder praktisch bestätigt werden.

![Zertifikatsprüfung am Desktop, synthetischer Test](screenshots/zertifikate-mail-pruefung-desktop.png)

![Zertifikatsprüfung mobil, synthetischer Test](screenshots/zertifikate-mail-pruefung-mobil.png)

Ist separate Praxis erforderlich, bleibt sie nach Anerkennung offen. Erst ein berechtigtes Teammitglied kann mit bewusster Bestätigung **Confirm personal instruction** ausführen. Erst danach wird der Nachweis erzeugt. Ohne Praxisanforderung entsteht er unmittelbar bei Anerkennung. **My Training** zeigt die Quelle **External certificate**, Gültigkeit und dieselben OK-/Ablauf-/Widerrufsregeln wie bei digitalen und Präsenzabschlüssen.

![Anerkanntes Zertifikat und aktuelle Tätigkeitsfreigabe, synthetischer Test](screenshots/zertifikate-mail-anerkannt-desktop.png)

## Tätigkeitsregeln pflegen

Unter **Settings → Activities** eine Tätigkeit mit optionalem Gerät beziehungsweise einer Gerätegruppe anlegen. Nutzungsmodus **Supervised use** oder **Independent use** und mindestens eine erforderliche Einweisung wählen. Alle gewählten Einweisungstypen müssen durch aktuell gültige, nicht widerrufene Nachweise erfüllt sein. Leere Regeln gewähren keine Freigabe. Tätigkeiten können deaktiviert werden.

![Tätigkeiten und benötigte Einweisungen, synthetischer Test](screenshots/zertifikate-mail-taetigkeiten-desktop.png)

Teilnehmende sehen den neu berechneten **Activity status** unter **Certificates**. Pro Einweisung zählt der am längsten gültige Nachweis, für die Tätigkeit der früheste Ablauf ihrer nötigen Einweisungen. Gesperrte oder nicht freigeschaltete Konten erhalten keine Freigabe. Änderungen an Regeln, Nachweisen, Ablauf oder Widerruf wirken beim nächsten Aufruf. Diese Anzeige steuert keine Türen oder Maschinen. NFC und Stationsauthentifizierung folgen in 0.5.0.

## Zertifikat löschen und Folgen verstehen

**Delete certificate** öffnet zuerst eine Vorschau. Sie nennt Tätigkeiten, deren aktuelle Freigabe ausschließlich von diesem Zertifikat abhängt. Ein anderer gültiger Nachweis kann die Einweisung weiter erfüllen. Erst Haken und **Delete certificate** entfernen das PDF aus dem aktiven Datenbestand und widerrufen den verknüpften Nachweis in derselben Transaktion. Ohne erfolgreichen Audit-Eintrag bleibt beides erhalten. Verlauf und Metadaten bleiben nachvollziehbar; gelöschte PDFs lassen sich auch über alte Links nicht mehr abrufen.

![Löschvorschau mit betroffener Tätigkeit, synthetischer Test](screenshots/zertifikate-mail-loeschfolgen-desktop.png)

SQLite-WAL, freie Datenbankseiten und bestehende Sicherungen können frühere Dateiinhalte enthalten. Diese Anwendungslöschung ist keine forensische Vernichtung aller Kopien. Aufbewahrung, Sicherungsfristen und sichere Bereinigung sind vor Produktivbetrieb festzulegen. Konten mit Zertifikats-/Trainingshistorie werden gesperrt statt über die einfache Kontolöschung entfernt.

## Ablaufübersicht verwenden

**Expiry** zeigt eigene bald auslaufende Einweisungen mit Resttagen und einem Link zu Wiederholung beziehungsweise Praxisinformationen. **Expired** zeigt bereits abgelaufene Nachweise getrennt; **All recognised records** alle maßgeblichen Nachweise. Andere weiterhin gültige Nachweise verhindern eine verfrühte Warnung.

![Eigene Ablaufübersicht, synthetischer Test](screenshots/zertifikate-mail-ablauf-eigen-mobil.png)

Mit **View participants** und dem Matrixrecht **View participant expiry overview** erhält das Team eine nach Ablaufdatum sortierte Übersicht. Einweisung, Fakultät/Organisation und Studiengang sind kombinierbar. Geschützte System-Admin-Konten und Teamkonten folgen den vorhandenen Datensatzrechten. Status und Filter bleiben in der URL erhalten.

![Ablaufübersicht für die Verwaltung, synthetischer Test](screenshots/zertifikate-mail-ablauf-verwaltung-desktop.png)

## Prüfplan und tatsächlicher Stand

| Prüfung | Lokaler Stand 0.4.0 | LXC / echter Mailserver |
|---|---|---|
| Neuinstallation vor dieser Änderung | Nutzer bestätigt am 4. Dezember erfolgreiche Neuinstallation von **0.3.4** in neuem LXC | Version 0.3.4 bestätigt; genaue Revision und Containeradresse nicht neu übermittelt; daraus keine 0.4.0-Abnahme ableiten |
| SMTP-Eingaben, Geheimnis behalten/ersetzen/entfernen, veraltete Formulare, CSRF, Audit-Rollback | Automatisiert; keine Geheimnisse in HTML oder Audit | Zugangsdaten und erlaubten Absender noch lokal einrichten |
| Testmail vor Aktivierung, STARTTLS/TLS und Zertifikatsprüfung | Simulierter SMTP-Transport; Browser speichert, testet und aktiviert | Auf Nutzerwunsch auf später verschoben; echte TLS-Verbindung, Anmeldung, Annahme und Posteingang offen |
| PDF-Upload, private Zugriffe, Anerkennung/Ablehnung und separate Praxis | Automatisiert und Desktop-/Mobilbrowser; Renderer gibt Schreibsperre frei und prüft Policy erneut | Fachliche Prüfung eigener Zertifikate offen |
| Selbstprüfung und unberechtigte Direktaufrufe | Serverseitig abgewiesen; neue konfigurierbare Rechte in vorhandenen Matrizen zunächst aus | Rollenfreigaben und Nutzerabnahme offen |
| Tätigkeiten, Löschvorschau, Widerruf und Ersatznachweis | Automatisiert; Browser zeigt Freigabe nach Praxis und Entzug nach Löschung | Echte Regeln und fachliche Abnahme offen |
| Ablaufmails, Mehrfachplanung, Versandkonkurrenz, Fristen, neue Adresse und überholte Nachweise | Isolierte Datenbanken, stabile Message-ID, höchstens fünf Versuche und bereinigte Fehler geprüft | Stündlicher Timer, Zeitzone und Versandfenster im LXC offen |
| Migration 0006 → 0007 mit vorhandenen Nachweisen, Wiederholung und Fremdschlüssel | Automatisiert geprüft | Update mit Datenerhalt und Rücksicherung im LXC offen |

Die Tests versenden keine echte Mail. Reale Zugangsdaten bleiben im eigenen Backend; sie gehören nicht in Chat, Git, Bildschirmaufnahmen oder Testfixtures. Eine neue Installation, ein Serverupdate oder eine Veröffentlichung von 0.4.0 wurde in diesem Arbeitspaket nicht ausgeführt.
