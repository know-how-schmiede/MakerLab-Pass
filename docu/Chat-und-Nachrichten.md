# Chat und Nachrichten

[README](../README.md) · [Roadmap](Roadmap.md) · [Konten](Konten-und-Anmeldung.md) · [E-Mail](E-Mail-und-Zertifikate.md) · [Betrieb](Betrieb.md)

**Version:** 0.5.1 · **Stand:** 4. Dezember 2026

Der interne Textchat verbindet jeweils ein Teilnehmerkonto mit einer ausgewählten Ansprechperson. Beide können ein Gespräch beginnen und antworten. Er funktioniert ohne E-Mail. Die folgenden Aufnahmen zeigen ausschließlich synthetische Konten einer lokalen Testumgebung.

## Nach dem Update einrichten

Als System-Admin **Settings → Permissions** öffnen. Für die gewünschten Teamrollen **Act as a chat contact for participants** mit dem benötigten Teilnehmer-Lesezugriff erlauben. **Start conversations with participants** erlaubt zusätzlich den Gesprächsbeginn durch diese Teamrolle. Neue konfigurierbare Rechte bleiben in einer bereits gespeicherten Matrix zunächst ausgeschaltet. System-Admins besitzen die geschützten Rechte bereits.

Danach unter **Settings → Chat** die gewünschten Ansprechpersonen markieren und speichern. Es gibt anfangs keine automatisch ausgewählten Kontakte. Nur aktive, vollständig eingerichtete Teamkonten mit dem Kontaktrecht stehen zur Auswahl. Die Auswahl gilt für neue Gespräche in beiden Richtungen. Das Entfernen aus der Liste beendet vorhandene Gespräche nicht. Kontosperren, Rollen-/Rechteentzug und Kontextzugriff werden dagegen auch bei vorhandenen Gesprächen erneut geprüft.

**Unread delay in minutes** ist mit **60 Minuten** vorbelegt und zwischen 1 und 10080 Minuten änderbar. **Enable email hints for unread chat messages** bleibt zunächst aus. Diese Auswahl und der Startwert wurden vom Nutzer bestätigt. Echte Mailtests bleiben auf später verschoben; für den Chat selbst sind keine zusätzlichen LXC-Rechte, offenen Eingangsports oder neuen Dienste nötig.

![Ausgewählter Kontakt, 60 Minuten und deaktivierte Infomails](screenshots/chat-einstellungen-desktop.png)

![Chat-Einstellungen mobil](screenshots/chat-einstellungen-mobil.png)

## Postfach und neues Gespräch

Über **Messages** das eigene Postfach öffnen. Neben dem Navigationspunkt und je Gespräch steht die Anzahl ungelesener Nachrichten. Das Postfach zeigt ausschließlich eigene Gespräche; eine Adminrolle erlaubt keinen allgemeinen Zugriff auf fremde Inhalte. **New conversation** öffnet die Empfängerauswahl.

![Eigenes Postfach mit Betreff, Gegenüber und Ungelesen-Zähler](screenshots/chat-postfach-desktop.png)

![Postfach mobil](screenshots/chat-postfach-mobil.png)

Teilnehmende wählen eine freigegebene Ansprechperson; berechtigte Kontakte wählen ein aktives Teilnehmerkonto. Mit **Choose recipient** die Auswahl übernehmen, dann Betreff und Nachricht eingeben. Optional unter **Regarding** eine für beide Seiten zugängliche Einweisung oder ein eigenes externes Zertifikat zuordnen. Fremde Zertifikate sind nicht auswählbar. Im Gespräch führt ein Kontextlink zum zugehörigen Vorgang. Es gibt keine Dateianhänge im Chat; Zertifikate bleiben im vorhandenen Upload-/Prüfbereich.

Der Betreff erlaubt 160 Zeichen, der Nachrichtentext 4000 Zeichen. **Send and start conversation** legt das Gespräch mit genau diesen zwei Mitgliedern an. Wiederholte Übermittlung desselben Formulars erzeugt keine zweite Nachricht. Eine nachträgliche Übertragung auf andere Gesprächspartner ist nicht vorgesehen.

![Empfängerauswahl und Textformular mit optionalem Kontext](screenshots/chat-neues-gespraech-desktop.png)

![Neues Gespräch mobil](screenshots/chat-neues-gespraech-mobil.png)

## Antworten und Gelesen-Anzeige

Eigene Nachrichten erscheinen gelb, eingehende hellgrau, jeweils mit Datum und Uhrzeit. **Sent** bedeutet gespeichert. **Read** bedeutet, dass der Browser die eingehende Nachrichtenblase in einer sichtbaren, fokussierten Gesprächsansicht als angezeigt bestätigt hat. Es belegt weder Verständnis noch eine fachliche Freigabe. Die Anzeigezeit stammt vom Server; mehrere Geräte verwenden dieselben gespeicherten Bestätigungen.

Das Öffnen des Postfachs, Hintergrundabrufe und der Mail-Link allein setzen nichts auf gelesen. Ein Hintergrund-Tab oder eine außerhalb des sichtbaren Bereichs liegende Nachrichtenblase erhält keine automatische Lesebestätigung. Ein signiertes, sitzungsgebundenes Anzeigeticket und aktuelle Mitgliedschaft werden serverseitig geprüft; tatsächliche menschliche Wahrnehmung kann der Server nicht nachweisen. Ohne JavaScript funktioniert der Formularversand mit Seitenwechsel, aber keine automatische Gelesen-Anzeige.

Unter **Your reply** antworten. Neue Nachrichten und Gelesen-Status werden regelmäßig aktualisiert. Längere Gespräche laden zunächst 50 Nachrichten, beginnend beim ersten ungelesenen Eintrag oder beim aktuellen Ende. **Earlier messages** öffnet ältere Einträge. Nach einem Verbindungsfehler bleibt der Text im geöffneten Antwortformular erhalten; erneut senden. Ein Neuladen speichert keinen lokalen Entwurf. Nach abgelaufener Sitzung oder entzogenem Zugriff entfernt der nächste erfolgreiche Berechtigungscheck sichtbare Gesprächsinhalte und fordert eine erneute Anmeldung beziehungsweise Klärung an.

![Gespräch mit eigenen und eingehenden Nachrichten sowie Status](screenshots/chat-gespraech-desktop.png)

![Gespräch und Antwortformular mobil](screenshots/chat-gespraech-mobil.png)

## Später: optionale Infomails

Erst nach dem späteren echten SMTP-Test den gemeinsamen Mailtransport unter **Settings → Email** aktivieren und Chat-Hinweise separat unter **Settings → Chat** einschalten. SMTP-Zugangsdaten werden dort nicht erneut benötigt. Die vorhandenen Versandtimer verarbeiten auch Chat-Hinweise; ein besonderer Chatdienst ist nicht nötig.

Die älteste noch ungelesene Nachricht bestimmt die Frist. Weitere Nachrichten verschieben sie nicht. Je Gespräch, Empfänger und ungelesener Phase wird höchstens ein erfolgreicher Hinweis geplant. Erst wenn sämtliche Nachrichten gelesen wurden, beginnt mit der nächsten Nachricht eine neue Phase. Beide Kommunikationsrichtungen sind gleich behandelt. Wird zunächst nur die älteste Nachricht gelesen, gilt die Frist der nächsten noch ungelesenen Nachricht.

Die Mail enthält ausschließlich einen allgemeinen Hinweis und einen direkten Link zur ersten noch ungelesenen Nachricht. Betreff und Text des Gesprächs werden nicht versendet. Der Login erhält den internen Zielpfad; ein fremdes Konto erhält dadurch keinen Zugriff. Vor jedem Versandversuch werden Lesestatus, aktive Konten, Mitgliedschaft, Rechte, Kontext, bestätigte Empfängeradresse und Aktivierung erneut geprüft. Gelesene oder unzulässige Hinweise werden verworfen. Ein bereits an SMTP übergebener Versand lässt sich nicht zurückrufen; wie bei der übrigen Outbox kann ein Absturz nach SMTP-Annahme vor der lokalen Bestätigung eine Wiederholung verursachen.

Die Versandübersicht unter **Settings → Email** enthält auch Chat-Aufträge. Fehler werden über die gemeinsame Outbox mit begrenzten Wiederholungen behandelt; eine manuelle Wiederholung prüft die Voraussetzungen erneut. Wartezeit, Timer, Queue und SMTP bestimmen gemeinsam den tatsächlichen Zustellzeitpunkt.

## Prüfplan und tatsächlicher Stand

| Prüfung | Stand |
|---|---|
| Update auf 0.5.0 | Vom Nutzer als erfolgreich bestätigt; genaue Revision und Schemaausgabe nicht neu übermittelt |
| Lokale Chat-Fachprüfung | 22 neue Pythonprüfungen: Mitgliedschaft, Rollen/Rechte, Kontext, Formularwiederholung, Parallelversand, CSRF, sitzungsgebundene Lesequittungen, atomarer Audit-Rollback, Mailphasen und Migration mit befüllter Outbox |
| Desktop/Mobil | Chrome mit zwei isolierten Konten bei 1440/390 px; Auswahl, Postfach, Antwort, tatsächlich ungelesene Ankunft im Hintergrund-Tab, Vordergrundbestätigung, Status beim Absender und Offline-Wiederholung geprüft; acht Bedienungsbilder, Gespräch mobil und Einstellungen am Desktop visuell kontrolliert |
| Migration 0008 → 0009 | Lokal mit bestehenden Mailaufträgen und Erinnerungsreferenz, Wiederholung und Fremdschlüsselprüfung erfolgreich |
| Echte Mailverbindung und Zustellung | Ausdrücklich auf später verschoben; sämtliche lokalen Chat-Mailtests verwenden Ersatzversand |
| LXC-Update auf 0.5.1 | Noch offen; nach Veröffentlichung regulär aktualisieren und Chat mit zwei Testkonten prüfen |
| Aufbewahrung, Archivierung, Löschung | Organisatorisch vor dem Pilot festlegen; keine automatische Löschung, einfache Kontolöschung bei Chat-Historie blockiert |

Terminal und Arbeitsplatz bleiben getrennt: Am NFC-Terminal gibt es keine Chat-Routen, auch nicht für System-Admins. Datenbank und lokale Konfiguration gemeinsam sichern. Chattexte liegen im geschützten Anwendungsdatenbestand; Audit und Mailhinweise enthalten ausschließlich freigegebene Metadaten, keine Gesprächsinhalte.
