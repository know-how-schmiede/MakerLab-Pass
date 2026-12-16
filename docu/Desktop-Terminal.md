# MakerLab Pass Desktop-Terminal

[README](../README.md) · [Roadmap](Roadmap.md) · [NFC](NFC-und-Anwesenheit.md) · [Kiosk-LXC](Kiosk-Testterminal.md)

**Version:** 0.6.18 · **Stand:** 15. Dezember 2026

## Anzeige über HTTPS (0.6.18)

Die Desktop-Anzeige und die Kartenaufnahme unterstützen Produktions-HTTPS. Backend und Desktop-App müssen beide diesen aktualisierten Stand von 0.6.18 verwenden. Unter **Einstellungen → Stationen → Terminalanzeige** für die aktive Station einen Anzeigeschlüssel erzeugen. Der bestehende Aufnahmeschlüssel bleibt erhalten. In der App mit F10 dieselbe HTTPS-Serveradresse und denselben Reader wählen, **Anzeige und Kartenaufnahme** einstellen und beide Schlüssel derselben Station eintragen. Den privaten HTTP-Testbetrieb ausschalten, **Verbindung prüfen** und **Speichern und starten** wählen. Eine zugeordnete, aktive Karte auflegen: Die App zeigt die Person und ihre Einweisungen; bei Erstpasswortwechsel erscheint ein entsprechender Hinweis. Kartenaufnahme pausiert die Anzeige während eines Scanauftrags. Der Anzeigeschlüssel ist 90 Tage gültig und erlaubt keine Kartenverwaltung oder Anwesenheitsbuchung. Das HTTPS-Zertifikat muss auf dem App-Rechner vertrauenswürdig sein. Eine reale HTTPS-/Reader-Abnahme steht noch aus.

Die Python-/Qt-App läuft auf Windows und Linux mit grafischer Sitzung. Der PC/SC-Reader steckt direkt am jeweiligen Rechner. Bestehende Konten und Karten bleiben im MakerPass-Server. Ohne nutzbare Karte erscheint das freigegebene MakerPass-Logo. Bei bekannter Karte stehen links mittig der Name und darunter die aktuelle lokale Uhrzeit im Format **HH:mm**. Rechts folgen die **erfolgten Einweisungen mit grünem Haken**, darunter die **ausstehenden mit rotem Ausrufezeichen**. Abheben, unbekannte/gesperrte Karte und Verbindungsfehler entfernen Name und Einweisungen gemeinsam. Keine Anwesenheitsbuchung und keine dauerhafte UID-Speicherung. Die bisherige Terminal-LXC-Installation kann bestehen bleiben.

Ab **0.6.1** gibt es zusätzlich ein eigenes [Zorin-OS-18.2-Paket mit DEB-Installation](ZorinOS-Terminal.md), gebaut auf Ubuntu 24.04. Das bestehende Ubuntu-26.04-Paket von 0.6.0 nicht für Zorin verwenden. **Für die neue Kartenaufnahme Backend und App auf 0.6.3 aktualisieren**, anschließend den separaten Aufnahmeschlüssel derselben Station ergänzen. Vorhandener Anzeigeschlüssel und Kartenzuordnungen bleiben erhalten.

Nach einem erfolgreichen Release-Build stehen Windows- und Zorin/Linux-Pakete bei den GitHub-Releases bereit. Der Workflow baut sie beim Push eines zur Projektversion passenden Tags `v<Version>` und veröffentlicht sie zusammen mit SHA-256-Prüfsummen. Manuelle Workflowläufe liefern zunächst Actions-Artefakte; Einzelheiten stehen in der [Zorin-Anleitung](ZorinOS-Terminal.md#paket-reproduzieren). Das Linux-Archiv basiert auf Ubuntu 24.04; Kompatibilität mit anderen Distributionen hängt von deren Systembibliotheken ab.

## Terminalhinweis zum Erstpasswortwechsel (0.6.4)

Der Nutzer hat am 10. Dezember 2026 die Ursache der zuvor nicht angezeigten Karte gefunden: **erste Anmeldung und Änderung des Startpassworts waren noch nicht erfolgt**. Dafür ist kein Löschen oder erneutes Zuordnen der Karte erforderlich. Die separate Löschfunktion bleibt verfügbar.

Bei einer bekannten aktiven Karte eines aktiven, eingerichteten Kontos mit ausstehendem Erstpasswortwechsel zeigt das Terminal jetzt:

> Bitte zuerst im MakerLab-Pass-Portal anmelden und das Startpasswort ändern.

Der Hinweis erscheint ohne Namen, E-Mail, Einweisungen oder sonstige Kontodaten. Unbekannte/gesperrte Karten sowie gesperrte oder unvollständig eingerichtete Konten erhalten weiterhin die bisherige neutrale Anzeige. Während eines Aufnahmeauftrags bleibt die normale Personen-/Hinweisanzeige pausiert. In der reinen Kartenaufnahme wird kein Personenstatus abgefragt.

Nach dem Passwortwechsel erscheint bei weiter aufliegender Karte mit der nächsten gültigen Abfrage die normale Personenanzeige. Abheben, Kartenwechsel, Reader-/Netzfehler, Ablauf der kurzen Anzeigefrist oder Stationssperre entfernen auch den Hinweis. Die Meldung ersetzt keine Anmeldung und erlaubt keine Anwesenheitsbuchung oder Terminal-Sitzung vor dem vorgeschriebenen Passwortwechsel.

**Aktuelles Backend und Desktop-App 0.6.4 gemeinsam aktualisieren**, damit der neue Hinweis angezeigt wird. Eine ältere App bleibt bei dieser Antwort beim Logo; normale freigegebene Karten funktionieren weiterhin. Für den lokalen Kiosk auch dessen Anzeige-/Readerdateien aktualisieren. Der getrennte mTLS-Terminalweg zeigt dieselbe verständliche Meldung, ohne seine Anmelderegeln zu ändern. Schema bleibt **0022**, vorhandene Karten und Schlüssel bleiben nutzbar.

![Native Desktop-Anzeige bei ausstehendem Erstpasswortwechsel](screenshots/desktop-terminal-erstpasswort.png)

Prüfplan: Hinweis nur für passende aktive Karte/Konto, keine Identitäts-/Nachweisdaten, unbekannte/gesperrte Fälle neutral, Passwortwechsel → normale Anzeige, Abheben/Wechsel/Frist/Netzfehler → Hinweis weg; mTLS-Buchung/Anmeldung weiterhin gesperrt. Desktop-/Mobilbrowser und native GUI mit synthetischen Daten prüfen. Nutzerursache bestätigt; konkrete neue Meldung auf dem Zielterminal nach Aktualisierung noch offen.

## Neuer Webzugang ab 0.6.4

Im Portal NFC-Karten verwalten → Erfassungsstationen öffnen, Konto und verfügbare Station wählen und im Konto den Scan bestätigen. Alte Readerkopplung und CLI-Aufnahmemodus sind entfernt. Backend 0.6.4 migriert auf Schema 0021; vorhandene App 0.6.3 und Stationsschlüssel bleiben kompatibel. [Bedienung und Prüfplan](NFC-und-Anwesenheit.md#erfassungsstationen-statt-readerkopplung-ab-064).

## Dauerhaft registrierte Erfassungsstation ab 0.6.3

Die Desktop-App bietet unter **F10 → Betriebsmodus** drei auswählbare Betriebsarten. Die ursprünglich gewählte Kombination bleibt verfügbar; pro Terminal lässt sich der gewünschte Modus speichern:

| Betriebsmodus | Benötigte Schlüssel | Verhalten |
|---|---|---|
| Nur Anzeige | Anzeigeschlüssel | Name, Uhrzeit und Einweisungen bei bekannter Karte; keine Aufträge zur Kartenaufnahme |
| Nur Kartenaufnahme | Aufnahmeschlüssel | Aufträge aus dem Portal, Logo und Aufnahmehinweise; keine Abfrage oder Anzeige persönlicher Daten |
| Anzeige und Kartenaufnahme | Beide Schlüssel derselben Station | Normalerweise Personenanzeige, während eines Auftrags Kartenaufnahme |

Nur die zum Modus gehörenden Schlüsselfelder sind aktiv und erforderlich. **Verbindung prüfen** verwendet die zugehörigen Dienste; im kombinierten Modus müssen beide Schlüssel dieselbe Station identifizieren. Die Auswahl wird ohne Schlüssel im Einstellungs-JSON gespeichert. Alte Konfigurationen ohne Modus bleiben reine Anzeige, bisheriges `enrollment_enabled=true` wird beim Laden zu kombiniertem Betrieb übernommen. Speichern schreibt anschließend den ausgewählten Modus. Kein neuer Backendstand oder weiteres Schema über 0.6.4/0021 hinaus erforderlich.

Ein PC, eine Station und ein ausdrücklich gewählter Reader gehören zusammen. Keine zusätzliche Stations-Weboberfläche oder eingehende Verbindung erforderlich.

1. Backend auf **0.6.4** aktualisieren; das reguläre Backendupdate migriert auf **Schema 0021**. Vorhandene Konten, Karten, Besuche und Stationsschlüssel bleiben erhalten. Alte kurzlebige Readerkopplungen werden entfernt. Desktop-App ab 0.6.3 bleibt kompatibel; aktuelle Pakete tragen 0.6.4.
2. Als System-Admin **Einstellungen → Stationen → Dauerhafte Kartenaufnahme** öffnen. Für die bestehende aktive Station einen **Aufnahmeschlüssel** erzeugen. Er wird einmal angezeigt, ist 90 Tage gültig und serverseitig nur als Hash gespeichert. Erneutes Erzeugen ersetzt diesen Aufnahmeschlüssel und beendet offene Aufträge; der bestehende Anzeigeschlüssel bleibt erhalten.
3. In der Desktop-App F10 öffnen und unter **Betriebsmodus** entweder **Nur Kartenaufnahme** oder **Anzeige und Kartenaufnahme** wählen. Den Aufnahmeschlüssel einfügen; für den kombinierten Modus zusätzlich den Anzeigeschlüssel derselben Station verwenden. **Verbindung prüfen**, danach **Speichern und starten**. Beide Schlüssel ausschließlich im Betriebssystem-Schlüsselbund oder nur für diese Sitzung; keine Klartextablage. Der bisher bestätigte private HTTP-Testbetrieb bleibt verwendbar.
4. Im Portal ein Benutzerkonto öffnen und **NFC-Karten → Registrierte Erfassungsstation** wählen. Nur erreichbare, bereite und freie Stationen sind auswählbar. Bei bestehenden Karten Ergänzen/Ersetzen und die vorhandene Sicherheitsbestätigung verwenden. **Stationsscan starten** reserviert genau diese Station exklusiv für diese Portalsitzung und höchstens **60 Sekunden einschließlich Prüfen/Speichern**.
5. Eine bereits aufliegende Karte erst **abheben und erneut auflegen**. Während des Auftrags pausiert die Personen-/Einweisungsanzeige; die App zeigt nur Logo und Aufnahmehinweis. Die Station holt den Auftrag ausgehend ab und übermittelt ausschließlich die neu gelesene Karte. Es gibt keine Offline-Warteschlange und keine automatische Zuordnung oder Anwesenheitsbuchung.
6. Im Portal Person, gelesene UID und gegebenenfalls zu ersetzende Karte prüfen. **Zuordnung bestätigen** und **Kartenzuordnung speichern** wählen. Erst dieser Schritt speichert die neue Karte und sperrt gegebenenfalls die alte. Mitarbeitende behalten bis zu drei aktive Karten, Studierende/Externe eine; Kontorolle bleibt davon unabhängig.

**Abbruch und Fehler:** Abbrechen, Zeitablauf, beendete/abgelaufene Portalsitzung, Rechteentzug, Stationsdeaktivierung oder Widerruf/Ersetzen des Aufnahmeschlüssels geben die Reservierung frei, ohne Karten zu ändern. Meldet die App einen Readerfehler, wird der Auftrag beendet; nach mehr als **10 Sekunden ohne Readerbereitschaftsmeldung** wird er beim nächsten Backendzugriff verworfen. Die App pollt ungefähr einmal pro Sekunde. Eine verlorene Speicherantwort ist kein Nachweis eines Abbruchs: aktuelle Kartenliste prüfen; wiederholtes Speichern desselben erfolgreich abgeschlossenen Auftrags bleibt idempotent. Veraltete oder fremde Aufträge werden abgewiesen. Die Anzeige kehrt nach dem Ende des Auftrags zurück.

Die kurzzeitig verschlüsselte UID wird bei Speichern, Abbruch oder Bereinigung entfernt; Browser löscht die Vorschau bei Ablauf/Verbindungsfehler. Geräte-Polling verlängert keine Portalanmeldung. Alle Kontoaktionen prüfen weiterhin **nfc.manage**, Kontensichtbereich und CSRF; Schlüsselverwaltung verwendet **stations.manage**. Der Anzeigeschlüssel kann keine Aufnahme auslösen, der Aufnahmeschlüssel keine Kartenzuordnung speichern. Vorübergehende sitzungsbezogene Readerkopplung ist seit 0.6.4 entfernt.

### Prüfplan 0.6.3

![Betriebsmodus Anzeige und Kartenaufnahme, ohne Schlüssel](screenshots/desktop-terminal-enrollment-settings.png)

![Betriebsmodus Nur Kartenaufnahme, Anzeigeschlüssel deaktiviert](screenshots/desktop-terminal-settings-enrollment.png)

![Betriebsmodus Nur Anzeige, Aufnahmeschlüssel deaktiviert](screenshots/desktop-terminal-settings-display.png)

![Logo und Aufnahmehinweis während eines Auftrags, synthetische Darstellung](screenshots/desktop-terminal-enrollment.png)

- Lokal: vollständiger Auftrag bis ausdrückliches Speichern, Ergänzen/Ersetzen/Kartenlimit, identische Wiederholung, parallele Reservierung, zwei unabhängige Stationen, fremde Sitzung/Station, Rechteentzug und Audit-Rollback.
- Lokal: Kartenauflage vor Auftrag ignorieren, Abheben/Wechsel und verspätete Antwort, Reader-/Netzfehler, Abbruch, Fristablauf, Offlinefreigabe, Schlüsselwiderruf und Stationsdeaktivierung; Anzeige nach Ende fortsetzen.
- Lokal: befülltes Upgrade 0019 → 0020 erhält alle alten Spaltenwerte einschließlich Sitzung, Karte, Anzeigeschlüssel und altem verschlüsseltem Scan; erneute Migration und Fremdschlüssel prüfen.
- Im echten Betrieb noch offen: Backend/App 0.6.3 installieren, separaten Aufnahmeschlüssel eintragen, vollständige Aufnahme mit echter Karte, gleichzeitiger Betrieb mehrerer PCs, Wiederanlauf/Schlüsselbund und Anmelde-Autostart. Frühere Nutzerabnahmen 0.6.0/0.6.2 bleiben erhalten. Keine Installation oder Veröffentlichung aus lokalen Prüfungen ableiten.

## Einweisungsanzeige ab 0.6.2

Aufgelistet werden aktive Einweisungsmodule mit mindestens einer veröffentlichten Version, alphabetisch innerhalb beider Gruppen und genau einmal pro Modul. Für den Titel gilt Deutsch vor Englisch vor anderen Sprachen, jeweils die neueste veröffentlichte Version. Ein grüner Haken benötigt einen tatsächlich anerkannten Nachweis der Person: Abschlussdatum erreicht, noch nicht abgelaufen, nicht widerrufen. Ein gültiger Nachweis einer älteren Sprach-/Inhaltsversion bleibt anerkannt; ein neuer Versuch oder widerrufener Zweitnachweis hebt ihn nicht auf. Reine Online-Teilfortschritte reichen nicht. Ohne gültigen Nachweis erscheint das Modul rot als ausstehend, auch wenn noch nicht persönlich zugewiesen. Archivierte Module und reine Entwürfe erscheinen nicht im aktuellen Terminalkatalog.

Leere Gruppen sind ausdrücklich beschriftet. Lange Titel umbrechen und lange Listen sind rechts scrollbar, ohne dass die laufende Uhr die Scrollposition zurücksetzt. Die Uhr verwendet die Zeitzone des App-Rechners. Serverantwort, Personenname und Einweisungen haben gemeinsam die vorhandene kurze Anzeigefrist; ein später Kartenwechsel, Abheben oder Server-/Readerfehler lässt keine alte Liste stehen. Keine Zertifikatsbilder, persönlichen Nachweisdetails oder neuen Stationsrechte erforderlich.

**Nutzerbestätigungen vom 8. Dezember 2026:** Allgemeine Desktop-App-Funktion 0.6.0 und nach erfolgreichem Backendupdate auch die neue Einweisungs-/Uhrzeitanzeige 0.6.2 mit „ok das funktioniert“ im Nutzerbetrieb bestätigt. Konkrete Plattform und einzelne Grenz-/Schlüsselbund-/Autostartfälle nicht separat angegeben; diese Detailprüfungen bleiben gesonderte Nachweise.

![Native Einstellungen mit synthetischem Reader und ohne Schlüssel](screenshots/desktop-terminal-settings.png)

![Personenanzeige mit synthetischer Person](screenshots/desktop-terminal-person.png)

## Server vorbereiten

Backend regulär auf **0.6.4** aktualisieren. Schema **0020** ergänzt dauerhafte Erfassungsstationen; keine neue Serverabhängigkeit. Der vorhandene Stations-Anzeigeschlüssel aus 0.5.22 ist weiter verwendbar; bei vorhandenem Schlüssel nicht erneut erzeugen. Falls erforderlich als System-Admin unter Einstellungen → Allgemein den NFC-HTTP-Test freigeben, unter Einstellungen → Stationen eine aktive Station speichern und im Abschnitt Terminalanzeige im HTTP-Testbetrieb einen Anzeigeschlüssel erzeugen. Dieser Schlüssel erlaubt Anzeige-/Statusabfragen einschließlich Einweisungstiteln und ihrer Gültigkeitsgruppe, keine Kontoänderung oder Anwesenheitsbuchung.

Die Statusabfrage prüft Schlüssel und aktive Station ohne Karte. Sie verwendet denselben HTTPS- oder privaten HTTP-Testzugang wie die Anzeige; Browser-Cookies und Origin-Header sind abgewiesen. Der separate mTLS-Terminalweg für Anwesenheitsbuchungen bleibt davon unabhängig.

## Windows starten

Das komplette Windows-Anwendungspaket in einen festen Ordner entpacken und **MakerLabPassTerminal.exe** starten. Den Unterordner `_internal` daneben belassen. Keine manuelle Python-Installation nötig. Windows-Smartcard-Unterstützung und ein kompatibler Reader müssen vorhanden sein; der CR393 wurde im bisherigen Projekt unter Windows 11 erfolgreich gelesen.

Beim ersten Start erscheinen die Einstellungen:

1. Serveradresse ohne Pfad eingeben, im bestätigten Testnetz beispielsweise **http://192.168.1.167:8080**.
2. **Reader suchen** und die vollständige kontaktlose Schnittstelle ausdrücklich auswählen. Nicht einfach den ersten Eintrag verwenden; keine automatische Vorauswahl.
3. Den **43 Zeichen langen Stations-Anzeigeschlüssel** einfügen. Zeichenzähler und optionales Einblenden helfen; normalerweise bleibt die Eingabe verdeckt.
4. Privaten HTTP-Testbetrieb aktivieren; dieselbe Freigabe muss im Backend gelten.
5. **Verbindung prüfen** kontrolliert Reader, Server und Schlüssel. Danach **Speichern und starten**.

Optional Vollbild und Autostart bei Anmeldung aktivieren. F11 wechselt Fenster/Vollbild, Escape verlässt Vollbild, F10 öffnet Einstellungen. Das ist eine Test-/Desktop-App, keine Sperre des Betriebssystem-Desktops. Für Autostart das Anwendungspaket an einem festen Pfad belassen; nach Verschieben Einstellungen erneut speichern.

## Mehrere Stationen

Mehrere eigenständige Terminal-PCs können dasselbe Backend verwenden. Jeder PC erhält seine eigene App-Installation und einen direkt angeschlossenen Reader. Im Backend unter Einstellungen → Stationen pro Terminal eine eigene aktive Station mit eindeutigem Code/Namen anlegen, beispielsweise Eingang, Werkstatt und Schulungsraum, und für jede Station ihren eigenen Anzeigeschlüssel erzeugen. In jeder App dieselbe Serveradresse, aber den Schlüssel der zugehörigen Station sowie ihren lokalen kontaktlosen Reader wählen.

Die Karten-/Personenzuordnung bleibt zentral: Eine bereits zugewiesene aktive Karte kann an jeder dieser Stationen verwendet werden. Alle Stationen zeigen derzeit dieselben persönlichen Einweisungsgruppen; stationsbezogene Maschinenfilter oder Zutrittsfreigaben sind damit nicht implementiert. Pro Station besteht ein aktueller Anzeigeschlüssel; erneutes Erzeugen ersetzt ihren vorherigen Schlüssel. Für weitere Terminals deshalb jeweils eine weitere Station verwenden.

Eine App-Instanz bedient aktuell genau einen Reader. Mehrere gleichzeitig aktive Reader innerhalb derselben App sowie getrennte App-Profile unter demselben Betriebssystemkonto sind noch keine angebotene Funktion. Der reale gleichzeitige Betrieb mehrerer Terminal-PCs wurde vom Nutzer noch nicht bestätigt.

## Linux einmalig vorbereiten

Der Nutzer hat **Ubuntu 26.04 LTS** ausdrücklich als Linux-Ziel bestätigt. Das native Paket wurde dort als **x86_64-Build mit glibc 2.43** erstellt und geprüft. Es ist kein universelles Binary für ältere Distributionen. Dafür Quellstart mit isolierter Umgebung oder einen nativen Build auf der gewünschten Zielversion verwenden. Im entpackten nativen Paket liegt das Setup unter **_internal/setup/setupMakerLabPassDesktopLinux**; anschließend **./MakerLabPassTerminal** starten. Die folgenden Projektpfade gelten für den Quellcheckout.

Grafischen Desktop verwenden und den Reader direkt anschließen. Ein Debian-/Ubuntu-Vorbereitungsskript ist enthalten, Ziel für diese Auslieferung ist Ubuntu 26.04 LTS. Im Projektcheckout als normaler Desktop-Benutzer zuerst Vorschau, dann bestätigte Einrichtung:

```bash
bash script/setupMakerLabPassDesktopLinux --plan --user "$USER"
sudo bash script/setupMakerLabPassDesktopLinux --apply --user "$USER"
```

Der schreibende Lauf verlangt JA, installiert PC/SC/CCID, Polkit, einen Secret-Service-Schlüsselbund und benötigte Bibliotheken. Er gibt ausschließlich diesem Benutzer die beiden PC/SC-Aktionen frei und setzt die öffentliche Regel ausdrücklich auf 0644. Keine breite USB-Freigabe oder Rootgruppenmitgliedschaft. Vorhandene Regel wird gesichert. Andere Distributionen benötigen die entsprechenden Pakete ihres Paketmanagers; das Skript führt dort keine Paketänderung aus.

Die App als **normaler Benutzer in der grafischen Sitzung** starten, nicht mit sudo. Einen Desktop-Schlüsselbund bei Bedarf entsperren; die App legt keine Schlüsseldatei als unsicheren Ersatz an. Bei Quellstart wird eine eigene Python-Umgebung angelegt:

```bash
bash script/startMakerLabPassDesktop
```

Einstellungen und Bedienung entsprechen Windows. Autostart gilt für die grafische Benutzeranmeldung. Die App braucht einen lokalen grafischen Arbeitsplatz; ein bloßer headless LXC stellt keinen Bildschirm bereit.

## Schlüssel und Einstellungen

Windows speichert den Anzeigeschlüssel in der Windows-Anmeldeinformationsverwaltung, Linux über Secret Service im Desktop-Schlüsselbund. Kein Klartext-Fallback. Ist kein sicherer Schlüsselbund verfügbar, Schlüssel speichern und Autostart abwählen und nur für diese Sitzung starten; nach App-Ende erneut eingeben. Keine Schlüssel im Chat, in Screenshots oder Logs weitergeben.

Die JSON-Konfiguration enthält nur Serveradresse, Reader und Betriebsoptionen. Der Pfad wird über Qt AppConfigLocation für den aktuellen Benutzer bestimmt. Autostart verwendet unter Windows ausschließlich den eigenen Run-Eintrag **MakerLabPassTerminal**, unter Linux die eigene Datei **makerlab-pass-terminal.desktop** im XDG-Autostartordner. Starten der App allein richtet keinen Autostart ein. Ausschalten und Speichern entfernt nur diesen eigenen Eintrag. Neue Serveradresse erfordert erneute Schlüsseleingabe.

## App-Paket bauen

Quellstart für Entwickler mit Python 3.13 oder 3.14 in einer aktivierten eigenen Desktop-Python-Umgebung; nicht in die verwaltete System-/Serverumgebung installieren:

```bash
python -m pip install -r tools/requirements-desktop.txt
python -m makerlab_terminal
```

Windows- und Linux-Pakete **jeweils auf dem Zielbetriebssystem** bauen. [PyInstaller ist kein Cross-Compiler](https://pyinstaller.org/en/stable/). Im Projektverzeichnis:

```bash
python -m pip install -r tools/requirements-desktop-build.txt
python -m PyInstaller --noconfirm deployment/MakerLabPassTerminal.spec
```

Ausgabe: Ordner **dist/MakerLabPassTerminal-0.6.4**, auf Windows mit EXE, auf Linux mit ausführbarer Datei **MakerLabPassTerminal**. Gesamten Ordner ausliefern, einschließlich Qt-/Python-Bibliotheken und Lizenzdateien. Die mitgelieferte Noto-Sans-Schrift wird lokal geladen und samt SIL-Open-Font-Lizenz ausgeliefert; kein Online-Fontdienst. Linux benötigt weiterhin die genannten Systembibliotheken und Reader-Unterstützung. Native Linux-Build- und Hardwareabnahme separat ausführen; Windows-Build ersetzt diese Prüfung nicht.

## Prüfung am Zielrechner

- Erststart, Readerliste ohne automatische Auswahl, falscher/fehlender Schlüssel und gesperrte Station prüfen.
- Ohne Karte Logo, bekannte Karte richtiger Name, mindestens zehn Sekunden Dauerauflage, abheben Logo; unbekannte/gesperrte Karte ebenfalls Logo.
- Links Name und aktuelle Uhrzeit, rechts richtige Einweisungen mit grünen Haken und darunter ausstehende mit roten Ausrufezeichen prüfen. Karten zweier Personen wechseln; keine Liste der vorherigen Person darf stehen bleiben. Abgelaufene/widerrufene Nachweise und leere Gruppen prüfen, lange Listen scrollen und Minutenwechsel ohne Scrollsprung beobachten.
- Reader abziehen und wieder anstecken, Server unterbrechen und wieder starten: Namen entfernen, anschließend ohne gespeicherte Scans wieder aufnehmen.
- Einstellungen ändern/abbrechen, Vollbild/Fenster, normales Beenden und Neustart prüfen.
- Schlüssel speichern, App neu starten und anschließend Autostart durch echte Benutzeranmeldung prüfen. Kein echter Autostarteintrag wird allein zum Entwicklungstest angelegt.
- Linux zusätzlich Secret-Service-Verfügbarkeit, Readerrechte und natives Anwendungspaket auf dem gewählten Desktop prüfen.

Lokale synthetische Prüfungen sind von realer Reader-/Linux-/Autostartabnahme zu unterscheiden. Die früheren Hardwaretests von CR393/CR392AC-EU sind kein automatischer Nachweis für das neue App-Paket.

## Lokaler Nachweis 0.6.0

Vollständige Python-Suite mit 372 erfolgreichen Fällen; anschließend zwei zusätzliche Threadfälle und final 51 gezielte Windows-Desktop-/Reader-/Serverfälle sowie 37 native Ubuntu-GUI-/Readerfälle erfolgreich. 34 Betriebs-/Kioskprüfungen erfolgreich. Qt-Prüfungen laufen ohne echten Bildschirm mit synthetischen Kartenantworten, prüfen jedoch echte Widgets, Threads, Kartenentnahme, Fehler/Wiederaufnahme, späte Antwort beim Beenden und Vollbild/Fenster. Drei Qt-Aufnahmen, Einstellungen und Personenansicht visuell kontrolliert.

Windows- und Ubuntu-26.04-Anwendungspakete gebaut und ohne Projekt-Pythonpfade geprüft. Windows-Schlüsselablage zusätzlich mit einem zufällig benannten synthetischen Eintrag real geschrieben, gelesen und wieder gelöscht; kein echter Stationsschlüssel verwendet. Linux-Setup-Vorschau und Ablehnung mit nein im bestehenden Ubuntu geprüft, keine globalen Systempakete installiert. Kein echter Autostarteintrag angelegt. Hardware-/Serveranzeige mit neuer App, Linux-Desktop-Schlüsselbund und echter Anmelde-Autostart bleiben offen. Backendstand 0.6.0 wurde noch nicht veröffentlicht oder auf den Server ausgerollt.
