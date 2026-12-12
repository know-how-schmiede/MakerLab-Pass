# Chat und Nachrichten

Ab 0.5.18 öffnet **Nachrichten** in der oberen persönlichen Menüzeile auch für berechtigte Teammitglieder den eigenen Chat mit dem MakerLab. **Team-Postfach** steht nach Berechtigung in der unteren Verwaltungszeile. Beide Einträge besitzen eigene Ungelesen-Zähler; Lesen im einen Kontext reduziert nicht den anderen Zähler. Der Rückweg aus einem persönlichen Chat bleibt persönlich, der vorhandene Wechsel ins Team-Postfach bleibt verfügbar. Die bestehende Gesamtzahl wird weiterhin geliefert, ergänzt um unread_own/unread_team. [Aktuelle Menüansichten](Konten-und-Anmeldung.md). Reale Übernahme und Nutzerabnahme offen.

[README](../README.md) · [Roadmap](Roadmap.md) · [Konten](Konten-und-Anmeldung.md) · [E-Mail](E-Mail-und-Zertifikate.md) · [Betrieb](Betrieb.md)

**Version:** 0.6.10 · **Stand:** 12. Dezember 2026

Jedes Nutzerkonto hat einen bis zur ausdrücklichen Löschung gespeicherten Chat mit **MakerLab**. Auf der Systemseite arbeiten berechtigte Admins, Mitarbeitende und gegebenenfalls Hiwis gemeinsam im Team-Postfach. Nutzer wählen keinen einzelnen Ansprechpartner und benötigen keinen Betreff. Diese Umsetzung ersetzt auf Nutzerwunsch das persönliche Zwei-Personen-Modell aus 0.5.1. Die Aufnahmen zeigen ausschließlich synthetische Konten einer lokalen Testumgebung.

## Hiwi-Chat ohne fremde Profildaten ab 0.6.10

Hiwis können weiterhin einen Team-Chat mit einem zugänglichen, eingerichteten aktiven Nutzerkonto öffnen. Die Kontoauswahl, Team-Seitenleiste, Überschrift und fremde Nachrichtenabsender zeigen ausschließlich E-Mail-Adressen statt Namen und ein neutrales Bild. Auch die Live-Antworten enthalten keine fremden Profilnamen oder Avataradressen. Der direkte Abruf eines fremden Profilbilds wird für Hiwis abgewiesen. Eigene Identität, Nachrichteninhalte, Senden und Lesebestätigungen bleiben nutzbar; frei geschriebene Chattexte werden nicht automatisch verändert.

![Hiwi-Teamchat mit E-Mail statt fremdem Profil, synthetischer Desktoptest](screenshots/backup-hiwi-hiwi-chat-desktop.png)

[Hiwi-Chat mobil](screenshots/backup-hiwi-hiwi-chat-mobil.png). Bisherige kontobezogene Zugriffsgrenzen, Kontosperren und Erstpasswortbedingungen gelten weiter. Die Hiwi-Chat-/Einweisungseinsicht ist ab 0.6.10 fest freigegeben; sensible Profilverwaltung bleibt auch bei älteren großzügigen Matrizen gesperrt. [Hiwi-Konten und Einweisungen](Konten-und-Anmeldung.md#hiwi-datenschutz-ab-0610).

## Nachrichtenhinweise auf der Übersicht ab 0.6.9

**Deine Hinweise** steht auf der persönlichen Übersicht vor den Kontokarten. Bei ungelesenen eigenen Nachrichten erscheint **Nachrichten öffnen** mit Anzahl. Berechtigte Teammitglieder erhalten getrennt davon einen Hinweis mit Link zum **Team-Postfach**, wenn dort sichtbare ungelesene Nachrichten vorliegen. Ohne ungelesene Nachricht steht ein kurzer Leerhinweis. Die Angaben verwenden dieselben berechtigungsabhängigen Zähler wie das Menü und werden bei sichtbarer Seite über die bestehende 15-Sekunden-Abfrage aktualisiert.

Der Besuch der Übersicht setzt **keine Lesebestätigung**. Erst die bestehende sichtbare Nachrichtenansicht führt den normalen Leseablauf aus. Personen ohne Teamzugriff sehen keinen Teamhinweis. Der neue Bereich ist für aktive, vollständig eingerichtete Konten nach dem erforderlichen Erstpasswortwechsel sichtbar.

![Persönliche Übersicht mit eigenem Nachrichtenhinweis, synthetischer Mobiltest](screenshots/ui-cleanup-nutzer-uebersicht-mobil.png)

[Übersicht am Desktop](screenshots/ui-cleanup-nutzer-uebersicht-desktop.png). Der daneben vorbereitete Klapphinweis auf persönliche Einweisungstermine bezeichnet eine künftige Funktion; in 0.6.9 erfolgen noch keine Termineinladungen oder Erinnerungen.

## Individuelle Lesebestätigung bei Admin-Absendern ab 0.5.19

Schreibt ein **Admin oder Super-Admin** eine persönliche Nachricht an MakerLab, bestätigt jede zugriffsberechtigte Person im Team-Postfach das Lesen für ihr eigenes Konto. Liest Person A die Nachricht, bleibt sie für Person B ungelesen, bis B sie selbst in einer sichtbaren, fokussierten Ansicht angezeigt hat. Das gilt auch für Listen, Ungelesen-Zähler und bereits geöffnete Browseransichten.

| Absenderrolle beim Senden an MakerLab | Lesestatus im Team-Postfach |
| --- | --- |
| Admin oder Super-Admin | Individuell je lesendem Teamkonto |
| Teilnehmer, Hiwi oder Mitarbeiter | Bisheriger gemeinsamer Team-Lesestatus |

Für selbst gelesene Admin-Nachrichten steht **Von dir gelesen**. Beim Absender bedeutet **Von einem Teammitglied gelesen**, dass mindestens eine andere berechtigte Person gelesen hat; daraus folgt keine Bestätigung aller Teamkonten. Die bestehenden Zugriffsrechte auf Konten und Verläufe gelten weiter. Teamantworten an einen Nutzer haben weiterhin genau diesen persönlichen Empfänger.

![Admin-Nachricht bleibt für den zweiten Leser ungelesen, obwohl der erste bereits gelesen hat; synthetischer Desktoptest](screenshots/admin-reads-zweiter-ungelesen-desktop.png)

![Erster Leser sieht seine eigene Bestätigung, synthetischer Mobiltest](screenshots/admin-reads-erster-gelesen-mobil.png)

Die Absenderrolle wird bei jeder neuen Nachricht gespeichert. Ein späterer Rollenwechsel ändert diese Zuordnung nicht rückwirkend. Beim Update verwendet der Altbestand den Rollenstand der Migration; eine bekannte frühere lesende Person behält ihre eigene Bestätigung. Alte gemeinsame Lesebestätigungen ohne zugeordnetes Konto werden keinem Teamkonto pauschal gutgeschrieben. Deshalb können alte Admin-Nachrichten für weitere Personen erneut als ungelesen erscheinen.

Optionale Mailhinweise berücksichtigen bei Admin-Nachrichten ebenfalls den jeweiligen Empfänger. Das Lesen durch A beendet keinen offenen Hinweis für B. Für Nachrichten anderer Absender bleibt die bisherige gemeinsame Bestätigung erhalten. Bereits geöffnete Chatseiten nach dem Update neu laden, damit sie neue, konto- und sitzungsgebundene Lesetickets erhalten.

Weitere lokale Bilder: [Erster Leser Desktop](screenshots/admin-reads-erster-gelesen-desktop.png), [Zweiter ungelesen mobil](screenshots/admin-reads-zweiter-ungelesen-mobil.png), [Absender Desktop](screenshots/admin-reads-absender-desktop.png), [Absender mobil](screenshots/admin-reads-absender-mobil.png), [Normaler Absender gemeinsam gelesen Desktop](screenshots/admin-reads-normal-gemeinsam-desktop.png), [Normaler Absender gemeinsam gelesen mobil](screenshots/admin-reads-normal-gemeinsam-mobil.png). Synthetische Konten und Testinhalte, keine reale Installation oder Mailzustellung verändert. Migration 0017; reale Übernahme und Nutzerabnahme offen.

## Profilbilder und Initialen (Erweiterung 0.5.9)

Im eigenen Profil gespeicherte Bilder ersetzen die bisherigen Buchstabenkreise. Ohne Bild werden die Initialen aus Vor- und Nachname angezeigt, beispielsweise **AE**. Team-Chatliste, Gesprächskopf und Nutzerauswahl verwenden die jeweilige Person; Nachrichten zeigen das Bild oder die Initialen ihres tatsächlichen Autors. Für Nutzer bleibt der gemeinsame Gesprächspartner **MakerLab mit ML**. Avataränderungen anderer bereits geöffneter Ansichten beim Neuladen übernehmen.

Bildabrufe prüfen die aktuelle Sitzung und die bestehenden Kontoleserechte oder einen tatsächlich zugänglichen Verlauf mit diesem Nachrichtenautor. Bilder sind nicht öffentlich und ändern keine Chatberechtigungen oder Lesebestätigungen. Die neue Postanschrift bleibt außerhalb des Chats. [Profilbild, Anschrift und lokale Bilder](Konten-und-Anmeldung.md). Schema 0013, keine neue Chat-Migration oder Mailfreigabe.

## Direkt aus der Kontenliste schreiben

Ab **0.5.6** erklärt die Aktionsspalte, warum Chat öffnen gegebenenfalls fehlt. Ein Konto kann schon aktiv sein, während der verpflichtende Wechsel des Startpassworts noch aussteht. Diese Person muss sich zuerst mit ihrem Startpasswort anmelden und ein eigenes Passwort setzen. Danach erscheint Chat öffnen bei sonst erfüllten Bedingungen. Bei manuell vom Team angelegten Konten ist eine unbestätigte E-Mail allein kein Hindernis. Für das eigene Konto steht statt des Team-Buttons ein entsprechender Hinweis auf Nachrichten.

Weitere Hinweise unterscheiden fehlende Chatrechte, Kontosperre, ausstehende Teamfreigabe und eine noch nötige E-Mail-Bestätigung bei nicht vom Team eingerichteten Konten. Die bestehenden Regeln werden dadurch erläutert und nicht gelockert. Die Useraufnahme zeigt die Startpasswortpflicht bisher nicht; der konkrete Zustand einzelner echter Konten wurde nicht abgefragt.

| Synthetische Kontoansicht 0.5.6 | Desktop | Mobil |
|---|---|---|
| Aktive Konten mit und ohne offenen Startpasswortwechsel | [Aufnahme](screenshots/chat-eligibility-vorher-desktop.png) | [Aufnahme](screenshots/chat-eligibility-vorher-mobil.png) |
| Chat nach tatsächlichem Erstpasswortwechsel verfügbar | [Aufnahme](screenshots/chat-eligibility-nachher-desktop.png) | [Aufnahme](screenshots/chat-eligibility-nachher-mobil.png) |

Für diese Aufnahmen ist die breite Tabelle bis zur Aktionsspalte gescrollt. Konto-E-Mail und Inhalte bleiben Testdaten.

Unter **Teambereich → Konten** enthält die Spalte **Aktion** zusätzlich **Chat öffnen**. Ein vorhandener Verlauf wird direkt geöffnet. Ohne bisherigen Verlauf erscheint das vorbereitete Nachrichtenformular für genau diese Person; erst die erste gesendete Nachricht legt den Chat an. Konto-Lesescope, aktive und vollständig eingerichtete Konten sowie die bestehenden Rechte für Teamzugriff und Gesprächsbeginn begrenzen den Button und den direkten Serverzugriff gleichermaßen. Für das eigene Konto steht weiterhin Mein Chat mit dem MakerLab zur Verfügung.

![Chat direkt aus den Kontoaktionen öffnen](screenshots/chat-management-konten-desktop.png)

[Mobile Kontenansicht](screenshots/chat-management-konten-mobil.png): Die breite Tabelle lässt sich innerhalb ihres Bereichs seitlich verschieben; die Seite selbst läuft nicht über.

## Einen Verlauf dauerhaft für beide Seiten löschen

Nutzerentscheidung: **Dauerhaft für Nutzer und gesamtes Team löschen, nach einer Bestätigung**. Die Umsetzung blendet den Verlauf nicht nur für eine Seite aus.

1. Eigenen Chat beziehungsweise zugänglichen Teamverlauf öffnen und **Chatverlauf löschen** wählen.
2. Die Bestätigungsseite nennt das betroffene Konto mit Name/E-Mail, die Wirkung für beide Seiten und die Zahl der zu löschenden Nachrichten. Mit **Abbrechen** zum Verlauf zurückkehren.
3. Den ausdrücklichen Bestätigungshaken setzen und **Verlauf dauerhaft löschen** drücken.

Gelöscht werden sämtliche Nachrichten, Lesebestätigungen, frühere zusammengeführte Gesprächsbetreffe/-kontexte und zugehörige Chat-Mailaufträge samt verschlüsselter Outbox. Konten, Profile, Einweisungen und Nachweise bleiben erhalten. Ein minimaler Auditnachweis enthält Akteur, Zeitpunkt, technische Gesprächs-ID und Anzahl; keine Nachrichten oder Betreffe. Es gibt keinen Papierkorb und keine Rückgängig-Funktion im Portal. Anschließend kann jede Seite einen neuen Chat beginnen.

Der Nutzer kann seinen eigenen zugänglichen Verlauf löschen. Für fremde Verläufe benötigt das Team zusätzlich das neue Recht **Gemeinsame Chatverläufe dauerhaft löschen** (`chat.delete_team`) sowie den bestehenden Team- und Konto-Lesezugriff. Ohne gespeicherte Matrix ist das Löschrecht für Admins und System-Admins vorgesehen. Bei bereits gespeicherter Matrix bleibt ein fehlendes neues Recht für andere Rollen aus: Als System-Admin unter **Einstellungen → Berechtigungen** ausdrücklich freischalten. Mitarbeitende/Hiwis erhalten es nur bei entsprechender Freigabe. Leserechte allein erlauben keine Teamlöschung.

Trifft während der Bestätigung eine neue Nachricht ein, bricht der Server mit einem Hinweis ab und verlangt eine erneute bewusste Entscheidung. Alte Formularwiederholungen, Gesprächs-URLs und Lesequittungen können keinen gelöschten Verlauf wiederherstellen oder einen neuen Verlauf unter derselben ID ansprechen. Andere geöffnete Ansichten leeren gelöschte Nachrichten beim nächsten erfolgreichen Abgleich; offline gespeicherte Ansichten oder Screenshots können nicht aus der Ferne entfernt werden.

| Lokale Testansicht | Desktop | Mobil |
|---|---|---|
| Nutzer bestätigt Löschung für beide Seiten | [Aufnahme](screenshots/chat-management-loeschen-nutzer-desktop.png) | [Aufnahme](screenshots/chat-management-loeschen-nutzer-mobil.png) |
| Neues Gespräch nach Löschung | [Aufnahme](screenshots/chat-management-neuer-chat-desktop.png) | [Aufnahme](screenshots/chat-management-neuer-chat-mobil.png) |
| Team bestätigt Löschung | [Aufnahme](screenshots/chat-management-loeschen-team-desktop.png) | [Aufnahme](screenshots/chat-management-loeschen-team-mobil.png) |
| Neue Nachricht während Bestätigung | [Aufnahme](screenshots/chat-management-konflikt-desktop.png) | [Aufnahme](screenshots/chat-management-konflikt-mobil.png) |

Die Löschung betrifft den aktiven Anwendungsdatenbestand. Bereits versandte oder an den Versand übergebene allgemeine Hinweis-Mails werden nicht zurückgerufen. Bestehende Sicherungen und Kopien auf Geräten bleiben getrennt zu behandeln. Aufbewahrungsfristen für Backups, Auditmetadaten und das Verfahren nach einer Rücksicherung vor dem Pilotbetrieb organisatorisch festlegen; diese Funktion ersetzt keine Datenträgerbereinigung oder vollständige Datenschutzabnahme.

Migration **0012** ergänzt `user_accounts.chat_revision` zum Abweisen alter Erstnachrichtenformulare und einen nicht personenbezogenen Gesprächs-ID-Zähler `chat_id_sequence`. Bestehende Chats bleiben beim Update erhalten. Keine Löschung während Migration oder Start. Beim bewussten Löschen werden die eigentlichen Datensätze in einer gemeinsamen Transaktion entfernt; ein Fehler rollt alle Änderungen zurück.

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

**Sent** bedeutet serverseitig gespeichert. **Read by team** bedeutet bei Nachrichten anderer Absender als Admin/Super-Admin, dass mindestens eine berechtigte Person die Nachricht in einer aktiven, sichtbaren Ansicht angezeigt hat. Deren Ungelesen-Status bleibt auf der Teamseite gemeinsam. Für Admin-/Super-Admin-Nachrichten an MakerLab gilt ab 0.5.19 die oben beschriebene individuelle Bestätigung. Die erste Team-Lieferbestätigung und die persönlichen Bestätigungen werden getrennt geführt. Teamantworten erhalten **Read**, sobald ihr persönlicher Empfänger sie sichtbar angezeigt hat.

Postfach, Mail-Link und Hintergrundabrufe allein setzen nichts gelesen. Auch innerhalb des scrollbaren Verlaufs verdeckte Nachrichten bleiben ungelesen. Signierte sitzungsgebundene Tickets und CSRF schützen die expliziten Bestätigungen. Der Server prüft aktuelle Zugriffsrechte; die Browsermeldung belegt weder tatsächliches menschliches Lesen noch Verständnis oder eine fachliche Freigabe. Ohne JavaScript funktioniert der Formularversand, aber keine automatische Gelesen-Anzeige.

Der Verlauf lädt zunächst bis zu 50 Nachrichten. Über **Earlier messages** ältere Einträge aufrufen; **Latest / unread** führt zum aktuellen Abschnitt. Antworten sind Text bis 4000 Zeichen; Anhänge werden weiterhin im Zertifikatsbereich hochgeladen. Bei einem Verbindungsfehler bleibt der Text im geöffneten Antwortformular erhalten. Erneut senden ist gegen doppelte Speicherung abgesichert. Ein Neuladen speichert keinen lokalen Entwurf.

## Einstellungen und spätere Infomails

**Settings → Chat** steuert ausschließlich die optionalen Mailhinweise. Die Auswahl **Team email recipients** bestimmt deren Empfänger und begrenzt keinen Chat-Zugriff. Ohne Auswahl werden alle aktuell berechtigten Teammitglieder berücksichtigt. Nutzer erhalten Hinweise an ihre bestätigte eigene Adresse. Der Startwert bleibt **60 Minuten**, änderbar zwischen 1 und 10080 Minuten; Mail bleibt zunächst ausgeschaltet und der echte Mailtest auf später verschoben.

![Mailhinweise ausgeschaltet, Frist 60 Minuten, Empfängerauswahl nur für E-Mail](screenshots/chat-team-einstellungen-desktop.png)

![Mail-Einstellungen mobil](screenshots/chat-team-einstellungen-mobil.png)

Hinweise verwenden die bestehende SMTP-Konfiguration, verschlüsselte Outbox und Versandtimer. Ein Hinweis je Empfänger und ungelesener Phase; weitere Nachrichten verschieben die Frist der ältesten noch ungelesenen Nachricht nicht. Nachrichten anderer Absender als Admin/Super-Admin bleiben gemeinsam bestätigt; Admin-Nachrichten werden für jeden Mail-Empfänger persönlich geprüft. Ein Hinweis wird erst beendet, wenn für diesen Empfänger keine ungelesenen Nachrichten mehr verbleiben. Vor jedem Versuch werden Rechte, Kontostatus, Empfängeradresse, Aktivierung und aktueller Lesestand erneut geprüft. Die Mail enthält nur einen allgemeinen Hinweis und den Login-Link zur Nachricht, keine Texte oder Betreffe aus dem Verlauf. Bereits an SMTP übergebene Mails lassen sich nicht zurückrufen; ein Absturz nach SMTP-Annahme kann wie bei der übrigen Outbox eine Wiederholung verursachen.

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
| Direkte Kontoaktion und bewusste Verlaufslöschung | Zehn neue Backendprüfungen und Browser bei 1440/390 px erfolgreich; insgesamt 204 Pythonprüfungen. Beide Seiten, Teamrecht, CSRF, Parallelzugriff, Altformulare/Altlinks, Aliasse, Mailaufträge und Audit-Rollback geprüft |
| Aufbewahrung/Löschung | Manuelle Löschung für beide Seiten implementiert; keine automatische Löschfrist. Backup-/Auditfristen und Rücksicherungsverfahren vor Pilot festlegen. Andere verbleibende Fachhistorie kann eine Kontolöschung weiterhin blockieren |

Datenbank und lokale Konfiguration gemeinsam sichern. Chattexte liegen im geschützten Anwendungsdatenbestand. Audit und Infomails enthalten keine Gesprächsinhalte.
