# Desktop-Terminal für Zorin OS 18.2

[README](../README.md) · [Desktop-App](Desktop-Terminal.md) · [Roadmap](Roadmap.md) · [Timeline](Timeline.md)

**Version:** 0.6.18 · **Stand:** 15. Dezember 2026

Eigenes x86_64-Paket für das vom Nutzer gewünschte **Zorin OS 18.2**. Die offizielle [Zorin-Anleitung](https://help.zorin.com/docs/apps-games/install-apps/) nennt Ubuntu 24.04 als Basis von Zorin OS 18 und empfiehlt dafür gebaute DEB-Pakete. Dieser Build verwendet deshalb Ubuntu 24.04 mit glibc 2.39 und Python 3.12, nicht die neuere Ubuntu-26.04-Basis des bisherigen Pakets.

## Installation mit Software

Nach einem erfolgreichen Release-Build stehen die Pakete bei den GitHub-Releases des Projekts. Dort das zur gewünschten Version gehörende `makerlab-pass-terminal_<Version>_zorinos18.2_amd64.deb` und die zugehörige `SHA256SUMS-<Version>-zorin.txt` herunterladen. Der unten genannte Dateiname 0.6.4 ist ein Beispiel; die Release-Version steht im Dateinamen.

1. **makerlab-pass-terminal_0.6.4_zorinos18.2_amd64.deb** auf den Zorin-Rechner kopieren. Für die neue Stationsaufnahme zuerst das MakerPass-Backend regulär auf **0.6.4** aktualisieren (Schema 0021).
2. Datei doppelt anklicken und über Software installieren. Das normale Zorin-Benutzerpasswort wird für die Installation benötigt.
3. Im Zorin-Menü **MakerLab Pass Terminal** öffnen, als normaler Benutzer.
4. Reader direkt an diesem Rechner anschließen. Unter Einstellungen den Server, die kontaktlose Schnittstelle und den Stations-Anzeigeschlüssel wählen und Verbindung prüfen.

Alternativ im Ordner der heruntergeladenen Datei:

```bash
sudo apt install ./makerlab-pass-terminal_0.6.4_zorinos18.2_amd64.deb
```

APT installiert die benötigten PC/SC-/CCID-, Schlüsselbund- und Grafikbibliotheken. Python und Qt sind im App-Paket enthalten. Das Paket startet die App nicht als root und legt keine Benutzer-Schlüssel oder Autostarteinträge während der Installation an.

## Entpackbares Paket

Das zugehörige **MakerLabPassTerminal-0.6.4-zorinos18.2-x64.tar.gz** vollständig entpacken und im App-Ordner starten:

```bash
./MakerLabPassTerminal
```

Bei fehlender Reader-Unterstützung oder Berechtigungsfehlern einmalig die enthaltene Vorbereitung verwenden. Im DEB-Paket liegt dasselbe Setup unter **/opt/makerlab-pass-terminal/_internal/setup/**:

```bash
bash _internal/setup/setupMakerLabPassDesktopLinux --plan --user "$USER"
sudo bash _internal/setup/setupMakerLabPassDesktopLinux --apply --user "$USER"
```

Den schreibenden Lauf bewusst mit JA bestätigen. Die Polkit-Regel gilt nur für das gewählte Desktop-Konto und ist ausdrücklich lesbar. Keine pauschale USB-Freigabe oder Rootgruppenmitgliedschaft erforderlich. Unter einem bereits vollständig eingerichteten Zorin-Desktop ist diese zusätzliche Vorbereitung möglicherweise nicht nötig; zuerst Reader suchen.

Für eine DEB-Installation bei Bedarf den absoluten Pfad verwenden:

```bash
sudo bash /opt/makerlab-pass-terminal/_internal/setup/setupMakerLabPassDesktopLinux --apply --user "$USER"
```

## Erstpasswort-Hinweis

Der aktuelle App-/Backendstand 0.6.4 erklärt bei passender Karte: „Bitte zuerst im MakerLab-Pass-Portal anmelden und das Startpasswort ändern.“ Beide aktualisieren, um den Hinweis zu erhalten; keine neuen Schlüssel oder Migration über Schema 0022 erforderlich. Bis zum Passwortwechsel werden keine Person oder Einweisungen angezeigt.

## Einstellungen und Kompatibilität

Bedienung entspricht der allgemein vom Nutzer bestätigten Desktop-App 0.6.0: F10 Einstellungen, F11 Fenster/Vollbild, Escape verlässt Vollbild. Anzeigeschlüssel im Desktop-Schlüsselbund speichern oder ohne Speicherung nur für diese Sitzung starten. Autostart ausdrücklich in der App aktivieren; er gilt bei Benutzeranmeldung. Kein Klartext-Fallback.

Vorhandene Karten, Benutzer, Einstellungen und Anzeigeschlüssel bleiben nutzbar. Für **0.6.4 Backend und App aktualisieren**: Die App kombiniert die vorhandene Einweisungsanzeige mit portalgesteuerter Kartenaufnahme. Schema 0021 ergänzt dauerhafte Erfassungsstationen; keine neue Serverbibliothek. Unter F10 → Betriebsmodus Nur Anzeige, Nur Kartenaufnahme oder Anzeige und Kartenaufnahme wählen. Reine Aufnahme benötigt nur den Aufnahmeschlüssel; kombiniert beide Schlüssel derselben Station. Die App zeigt links Name und aktuelle Ortszeit, rechts gültige Einweisungen mit grünem Haken und ausstehende darunter mit rotem Ausrufezeichen. Ohne Karte erscheint das Logo, keine Anwesenheitsbuchung. Bei einem älteren Backend steht statt einer leeren Liste ein Hinweis auf das erforderliche Serverupdate. Die [Desktop-Anleitung](Desktop-Terminal.md) beschreibt Gültigkeit und Katalogumfang.

Die DEB-Installation liegt unter **/opt/makerlab-pass-terminal** und stellt einen Zorin-Menüeintrag bereit. Konfiguration und Schlüssel liegen weiterhin im Benutzerprofil. Beim Wechsel von einer entpackten App auf DEB-Installation Autostart in den Einstellungen erneut speichern, damit der Pfad zur installierten App aktualisiert wird. Windows-/Ubuntu-26.04-Pakete von 0.6.0 werden nicht umbenannt oder überschrieben.

## Paket reproduzieren

Der GitHub-Actions-Workflow `Desktop packages` baut die Pakete für Zorin/Linux und Windows. Ein gepushter Git-Tag `v<Version>` veröffentlicht sie als Assets des entsprechenden GitHub-Releases, sofern er zur Version in `version.py` passt und beide Builds erfolgreich sind. Ein manueller Workflowlauf stellt sie zunächst als Actions-Artefakte bereit. GitHub Actions und Schreibrechte für Releases müssen im Repository aktiviert sein. Der Ordner `dist/` bleibt für lokale Buildausgaben ignoriert; er wird nicht automatisch eingecheckt.

Der Paketbau erfolgt isoliert mit Docker. Die Buildumgebung installiert ihre Abhängigkeiten ausschließlich im Ubuntu-24.04-Image. Projektgeheimnisse, virtuelle Umgebungen und bestehende Pakete sind vom Buildkontext ausgeschlossen.

```bash
docker build --file deployment/Dockerfile.desktop-zorin --target export --output type=local,dest=dist/zorin-0.6.4 .
```

Der Export enthält DEB, TAR.GZ und SHA256-Prüfsummen. Der Build führt GUI-/Readerprüfungen, Paketstart ohne Readerzugriff, Desktop-Dateivalidierung und eine Probeinstallation ausschließlich im Buildcontainer aus. Änderungen am echten Zorin-Rechner erfolgen erst bei dessen Installation.

## Abnahme auf Zorin

Installation und Menüstart, Readerliste, Schlüsselbund, Anzeige mit/ohne Karte, richtige Person mit ihren Einweisungen, grüne/rote Symbole, laufende Uhr, Abheben, USB-/Serverausfall und Anmeldung mit aktiviertem Autostart prüfen. Build-/Containerprüfungen auf der identischen Ubuntu-Basis sind keine reale Hardware- oder Desktop-Abnahme von Zorin OS 18.2. Die bestehende allgemeine Nutzerbestätigung von 0.6.0 bleibt erhalten.

Vorgängernachweis 0.6.1: 37 GUI-/Readerprüfungen auf Ubuntu 24.04 und 51 gezielte Prüfungen unter Windows erfolgreich. DEB-Probeinstallation im Buildcontainer und Paketstart auch als unprivilegierter Benutzer ohne Netzwerk erfolgreich. ELF-Abhängigkeiten maximal GLIBC_2.38, XCB-Bibliotheken aufgelöst, bestätigte Reader-ID 2ce3:9567 im Basistreiber enthalten. Keine gespeicherten App-Zugangsdaten im Archiv. Keine Installation oder Hardwareabnahme auf dem echten Zorin-Rechner ausgeführt. Neue Fach-/GUI-Prüfungen von 0.6.4 stehen in der Projekt-Timeline.
