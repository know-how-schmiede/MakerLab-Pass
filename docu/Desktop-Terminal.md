# MakerLab Pass Desktop-Terminal

[README](../README.md) · [Roadmap](Roadmap.md) · [NFC](NFC-und-Anwesenheit.md) · [Kiosk-LXC](Kiosk-Testterminal.md)

**Version:** 0.6.2 · **Stand:** 8. Dezember 2026

Die Python-/Qt-App läuft auf Windows und Linux mit grafischer Sitzung. Der PC/SC-Reader steckt direkt am jeweiligen Rechner. Bestehende Konten und Karten bleiben im MakerPass-Server. Ohne nutzbare Karte erscheint das freigegebene MakerPass-Logo. Bei bekannter Karte stehen links mittig der Name und darunter die aktuelle lokale Uhrzeit im Format **HH:mm**. Rechts folgen die **erfolgten Einweisungen mit grünem Haken**, darunter die **ausstehenden mit rotem Ausrufezeichen**. Abheben, unbekannte/gesperrte Karte und Verbindungsfehler entfernen Name und Einweisungen gemeinsam. Keine Anwesenheitsbuchung und keine dauerhafte UID-Speicherung. Die bisherige Terminal-LXC-Installation kann bestehen bleiben.

Ab **0.6.1** gibt es zusätzlich ein eigenes [Zorin-OS-18.2-Paket mit DEB-Installation](ZorinOS-Terminal.md), gebaut auf Ubuntu 24.04. Das bestehende Ubuntu-26.04-Paket von 0.6.0 nicht für Zorin verwenden. **Für die Einweisungsanzeige 0.6.2 zuerst das Backend und anschließend die App aktualisieren.** Kein neuer Schlüssel und keine Migration nötig. Ein älteres Backend kann weiter den Namen liefern; die App zeigt dann ausdrücklich den Updatehinweis statt einer vermeintlich leeren Einweisungsliste.

## Einweisungsanzeige ab 0.6.2

Aufgelistet werden aktive Einweisungsmodule mit mindestens einer veröffentlichten Version, alphabetisch innerhalb beider Gruppen und genau einmal pro Modul. Für den Titel gilt Deutsch vor Englisch vor anderen Sprachen, jeweils die neueste veröffentlichte Version. Ein grüner Haken benötigt einen tatsächlich anerkannten Nachweis der Person: Abschlussdatum erreicht, noch nicht abgelaufen, nicht widerrufen. Ein gültiger Nachweis einer älteren Sprach-/Inhaltsversion bleibt anerkannt; ein neuer Versuch oder widerrufener Zweitnachweis hebt ihn nicht auf. Reine Online-Teilfortschritte reichen nicht. Ohne gültigen Nachweis erscheint das Modul rot als ausstehend, auch wenn noch nicht persönlich zugewiesen. Archivierte Module und reine Entwürfe erscheinen nicht im aktuellen Terminalkatalog.

Leere Gruppen sind ausdrücklich beschriftet. Lange Titel umbrechen und lange Listen sind rechts scrollbar, ohne dass die laufende Uhr die Scrollposition zurücksetzt. Die Uhr verwendet die Zeitzone des App-Rechners. Serverantwort, Personenname und Einweisungen haben gemeinsam die vorhandene kurze Anzeigefrist; ein später Kartenwechsel, Abheben oder Server-/Readerfehler lässt keine alte Liste stehen. Keine Zertifikatsbilder, persönlichen Nachweisdetails oder neuen Stationsrechte erforderlich.

**Nutzerbestätigungen vom 8. Dezember 2026:** Allgemeine Desktop-App-Funktion 0.6.0 und nach erfolgreichem Backendupdate auch die neue Einweisungs-/Uhrzeitanzeige 0.6.2 mit „ok das funktioniert“ im Nutzerbetrieb bestätigt. Konkrete Plattform und einzelne Grenz-/Schlüsselbund-/Autostartfälle nicht separat angegeben; diese Detailprüfungen bleiben gesonderte Nachweise.

![Native Einstellungen mit synthetischem Reader und ohne Schlüssel](screenshots/desktop-terminal-settings.png)

![Personenanzeige mit synthetischer Person](screenshots/desktop-terminal-person.png)

## Server vorbereiten

Backend regulär auf **0.6.2** aktualisieren. Schema bleibt **0019**, keine neue Migration oder Serverabhängigkeit. Der vorhandene Stations-Anzeigeschlüssel aus 0.5.22 ist weiter verwendbar; bei vorhandenem Schlüssel nicht erneut erzeugen. Falls erforderlich als System-Admin unter Einstellungen → Allgemein den NFC-HTTP-Test freigeben, unter Einstellungen → Stationen eine aktive Station speichern und im Abschnitt Terminalanzeige im HTTP-Testbetrieb einen Anzeigeschlüssel erzeugen. Dieser Schlüssel erlaubt Anzeige-/Statusabfragen einschließlich Einweisungstiteln und ihrer Gültigkeitsgruppe, keine Kontoänderung oder Anwesenheitsbuchung.

Die neue schmale Statusabfrage prüft Schlüssel und aktive Station ohne Karte. Sie benötigt denselben privaten HTTP-Testzugang wie die Anzeige; Browser-Cookies und Origin-Header sind abgewiesen. Die erste App-Version ist für diesen ausdrücklich freigegebenen HTTP-Testbetrieb vorgesehen; spätere produktive Stationsaktionen bleiben ein eigener Ausbau.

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

Ausgabe: Ordner **dist/MakerLabPassTerminal-0.6.2**, auf Windows mit EXE, auf Linux mit ausführbarer Datei **MakerLabPassTerminal**. Gesamten Ordner ausliefern, einschließlich Qt-/Python-Bibliotheken und Lizenzdateien. Die mitgelieferte Noto-Sans-Schrift wird lokal geladen und samt SIL-Open-Font-Lizenz ausgeliefert; kein Online-Fontdienst. Linux benötigt weiterhin die genannten Systembibliotheken und Reader-Unterstützung. Native Linux-Build- und Hardwareabnahme separat ausführen; Windows-Build ersetzt diese Prüfung nicht.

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
