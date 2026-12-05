# Chat und Nachrichten

[README](../README.md) · [Roadmap](Roadmap.md) · [Konten](Konten-und-Anmeldung.md) · [E-Mail](E-Mail-und-Zertifikate.md) · [Betrieb](Betrieb.md)

**Version:** 0.5.4 · **Stand:** 5. Dezember 2026

Jedes Nutzerkonto hat einen dauerhaften Chat mit **MakerLab**. Auf der Systemseite arbeiten berechtigte Admins, Mitarbeitende und gegebenenfalls Hiwis gemeinsam im Team-Postfach. Nutzer wählen keinen einzelnen Ansprechpartner und benötigen keinen Betreff. Diese Umsetzung ersetzt auf Nutzerwunsch das persönliche Zwei-Personen-Modell aus 0.5.1. Die Aufnahmen zeigen ausschließlich synthetische Konten einer lokalen Testumgebung.

## Nachrichtenhinweis im Hauptmenü ab 0.5.3

Bei ungelesenen Nachrichten zeigt **Messages** neben dem Zähler ein kleines gelbes Sprechblasensymbol. Eine Textbeschreibung nennt die ungelesene Anzahl für Screenreader. Das Symbol wird serverseitig beim Seitenaufruf gesetzt und über das vorhandene Polling aktualisiert: außerhalb des Chatverlaufs spätestens beim nächsten erfolgreichen 15-Sekunden-Abruf, im geöffneten Verlauf mit dem 4-Sekunden-Abruf beziehungsweise der Lesebestätigung. Ist alles gelesen, verschwindet es. Eine neue Nachricht oder ein Hintergrundabruf markiert weiterhin nichts gelesen. Bestehende Konto- und Matrixrechte begrenzen Anzeige und Anzahl.

## Als Nutzer an MakerLab schreiben

**Messages** öffnen, Nachricht eingeben und **Send** wählen. Die Nachricht geht an das MakerLab-Team. Bestehende Nachrichten erscheinen beim nächsten Öffnen wieder, auch nach Abmeldung oder Neustart. Das Team kann auf die gleiche Weise zuerst an dich schreiben. Für diesen Chat ist kein E-Mail-Versand erforderlich.

Teamnachrichten stehen immer **links mit blauem Text**, Nutzernachrichten **rechts mit grünem Text**. Die farbigen Sprechblasen unterstützen die Zuordnung. Das gilt in beiden Ansichten, auch wenn ein Mitarbeiter selbst geantwortet hat. Bei einer Teamnachricht ist zusätzlich die tatsächlich schreibende Person angegeben.

![Nutzeransicht mit dauerhaftem MakerLab-Chat und zwei Team-Absendern](screenshots/chat-team-nutzer-desktop.png)

![Nutzeransicht mobil, Team links und Nutzer rechts](screenshots/chat-team-nutzer-mobil.png)

## Gemeinsam im Team antworten

Berechtigte Teammitglieder öffnen über **Messages** das gemeinsame Postfach. Links stehen Nutzer und Ungelesen-Zähler, rechts nach Auswahl der vollständige Verlauf des Nutzers. **Find a chat** sucht bestehende Chats nach Namen. Jede berechtigte Person sieht denselben Verlauf und kann übernehmen oder antworten; es gibt keine Bindung an den ursprünglichen Mitarbeiter.

![Gemeinsames Postfach mit Nutzerliste](screenshots/chat-team-postfach-desktop.png)

![Postfach mobil](screenshots/chat-team-postfach-mobil.png)

Mit **New message** einen berechtigten Nutzer auswählen und schreiben. Besteht schon ein Verlauf, wird dieser geöffnet. Eine zweite Unterhaltung mit demselben Konto wird nicht angelegt. Mobil führt der Zurück-Pfeil wieder zur Nutzerliste. Über **My chat with MakerLab** können Teammitglieder bei Bedarf ihren eigenen persönlichen Chat öffnen; **Team inbox** wechselt zurück. Die vorhandenen Konto-Leserechte begrenzen weiterhin die Zielkonten, insbesondere geschützte System-Admins.

![Teamansicht: Admin und Mitarbeiter schreiben auf derselben linken Systemseite](screenshots/chat-team-team-desktop.png)

![Gemeinsamer Verlauf mobil](screenshots/chat-team-team-mobil.png)

![Nutzer für eine neue Teamnachricht auswählen](screenshots/chat-team-neue-nachricht-desktop.png)

![Nutzerauswahl mobil](screenshots/chat-team-neue-nachricht-mobil.png)

## Rechte einrichten

Als System-Admin **Settings → Permissions** öffnen. **Read and reply in the shared MakerLab team inbox** erlaubt den gemeinsamen Zugriff und Antworten. **Start team chats with users** erlaubt zusätzlich den Gesprächsbeginn durch das Team. Der benötigte Konto-Lesezugriff muss ebenfalls bestehen.

Ohne gespeicherte Rollenmatrix sind Admins, Mitarbeitende und System-Admins zunächst berechtigt. In bereits gespeicherten Matrizen gelten die vorhandenen Chatrechte; fehlende konfigurierbare Rechte bleiben aus. Hiwis können ausdrücklich freigeschaltet werden. Normale Nutzer sehen ausschließlich ihren eigenen Chat. Rechteentzug und Kontosperren wirken ab der nächsten Anfrage. Am NFC-Terminal gibt es weiterhin keinen Chat.

## Lesestatus und längere Verläufe

**Sent** bedeutet serverseitig gespeichert. **Read by team** bedeutet, dass mindestens eine berechtigte Person die Nutzernachricht in einer aktiven, sichtbaren Ansicht angezeigt hat. Der Ungelesen-Status ist auf der Teamseite gemeinsam: Das Team muss dieselbe Nachricht nicht mehrfach abarbeiten. Die erste lesende Person und der Zeitpunkt werden gespeichert. Teamnachrichten erhalten **Read**, sobald der Nutzer sie sichtbar angezeigt hat.

Postfach, Mail-Link und Hintergrundabrufe allein setzen nichts gelesen. Auch innerhalb des scrollbaren Verlaufs verdeckte Nachrichten bleiben ungelesen. Signierte sitzungsgebundene Tickets und CSRF schützen die expliziten Bestätigungen. Der Server prüft aktuelle Zugriffsrechte; die Browsermeldung belegt weder tatsächliches menschliches Lesen noch Verständnis oder eine fachliche Freigabe. Ohne JavaScript funktioniert der Formularversand, aber keine automatische Gelesen-Anzeige.

Der Verlauf lädt zunächst bis zu 50 Nachrichten. Über **Earlier messages** ältere Einträge aufrufen; **Latest / unread** führt zum aktuellen Abschnitt. Antworten sind Text bis 4000 Zeichen; Anhänge werden weiterhin im Zertifikatsbereich hochgeladen. Bei einem Verbindungsfehler bleibt der Text im geöffneten Antwortformular erhalten. Erneut senden ist gegen doppelte Speicherung abgesichert. Ein Neuladen speichert keinen lokalen Entwurf.

## Einstellungen und spätere Infomails

**Settings → Chat** steuert ausschließlich die optionalen Mailhinweise. Die Auswahl **Team email recipients** bestimmt deren Empfänger und begrenzt keinen Chat-Zugriff. Ohne Auswahl werden alle aktuell berechtigten Teammitglieder berücksichtigt. Nutzer erhalten Hinweise an ihre bestätigte eigene Adresse. Der Startwert bleibt **60 Minuten**, änderbar zwischen 1 und 10080 Minuten; Mail bleibt zunächst ausgeschaltet und der echte Mailtest auf später verschoben.

![Mailhinweise ausgeschaltet, Frist 60 Minuten, Empfängerauswahl nur für E-Mail](screenshots/chat-team-einstellungen-desktop.png)

![Mail-Einstellungen mobil](screenshots/chat-team-einstellungen-mobil.png)

Hinweise verwenden die bestehende SMTP-Konfiguration, verschlüsselte Outbox und Versandtimer. Ein Hinweis je Empfänger und ungelesener Phase; weitere Nachrichten verschieben die Frist der ältesten noch ungelesenen Nachricht nicht. Sobald ein berechtigtes Teammitglied alle Nutzernachrichten gelesen hat, werden ausstehende Teamhinweise für diese Phase verworfen. Vor jedem Versuch werden Rechte, Kontostatus, Empfängeradresse, Aktivierung und aktueller Lesestand erneut geprüft. Die Mail enthält nur einen allgemeinen Hinweis und den Login-Link zur Nachricht, keine Texte oder Betreffe aus dem Verlauf. Bereits an SMTP übergebene Mails lassen sich nicht zurückrufen; ein Absturz nach SMTP-Annahme kann wie bei der übrigen Outbox eine Wiederholung verursachen.

## Update und Übernahme vorhandener Chats

Das reguläre Update auf **0.5.2** führt Migration **0010** aus. Vorhandene Einzelgespräche aus 0.5.1 werden je Nutzer zu einem Verlauf zusammengeführt. Nachrichtentexte, IDs, tatsächliche Absender und Lesestatus bleiben erhalten; alte Gesprächslinks zeigen den zusammengeführten Verlauf. Frühere Betreffe werden als Herkunft an den alten Nachrichten angezeigt. Die damaligen Kontextdaten bleiben gespeichert; neue Nachrichten benötigen keine Vorgangszuordnung.

Diese Verläufe sind anschließend für das berechtigte Team gemeinsam zugänglich. Alte Chat-Mailaufträge werden beendet und Chat-Infomails beim Modellwechsel ausgeschaltet. Falls sie zuvor aktiv waren, später nach Prüfung der neuen Teamempfänger bewusst erneut aktivieren. Vorhandene Timer reichen aus; es sind keine zusätzlichen LXC-Rechte, Eingangsports oder neuen Dienste nötig.

## Prüfplan und tatsächlicher Stand

| Prüfung | Stand |
|---|---|
| Bekannter Nutzerbetrieb | Erfolgreiches Update auf 0.5.0 bestätigt; genaue Revision/Schemaausgabe nicht neu übermittelt |
| Gemeinsamer Chat | 24 Chatprüfungen, insgesamt 185 Pythonprüfungen und 27 Betriebs-/Kiosktests erfolgreich: Teamzugriff, Hiwi-Freigabe/Entzug, Nutzerisolation, Autoren, gemeinsamer Lesestatus, Persistenz nach neuem Appstart, Parallelversand, Mailhinweise und Migration |
| Browser | Nutzer, Admin und Mitarbeiter in getrennten Chrome-Sitzungen, 1440/390 px; feste Seiten/Textfarben, Hintergrund-Tab bleibt ungelesen, Vordergrundbestätigung, Statusabgleich und Offline-Wiederholung erfolgreich; zehn synthetische Bilder |
| Migration 0009 → 0010 | Mit zwei befüllten Einzelgesprächen, verschiedenen Absendern, Lesequittungen, Mailauftrag und alten Links/FKs lokal geprüft; wiederholter Migrationslauf erfolgreich |
| LXC-Update auf 0.5.2 | Offen; regulär aktualisieren und gemeinsamen Verlauf mit zwei Team-Testkonten und einem Nutzer prüfen |
| Echte Mailzustellung | Ausdrücklich auf später verschoben; lokale Tests verwenden ausschließlich Ersatzversand |
| Aufbewahrung/Löschung | Vor Pilot organisatorisch festlegen; keine automatische Löschung. Einfache Kontolöschung bei Chat-/Autoren-/Leserhistorie blockiert |

Datenbank und lokale Konfiguration gemeinsam sichern. Chattexte liegen im geschützten Anwendungsdatenbestand. Audit und Infomails enthalten keine Gesprächsinhalte.
