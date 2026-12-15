# Installation und Updates für Linux Einsteiger

[README](../README.md) · [Betriebsleitfaden](Betrieb.md) · [Roadmap](Roadmap.md) · [Timeline](Timeline.md)

**Version:** 0.6.18 · **Stand:** 15. Dezember 2026

Diese Anleitung führt von einem bereits erstellten Debian-13-LXC in Proxmox zur ersten MakerLab-Pass-Webseite. Sie unterscheidet den Produktionsbetrieb mit HTTPS vom privaten Homeoffice-Testbetrieb mit HTTP. Für die Produktion gilt die Reihenfolge: **Zertifikat beantragen → HTTPS-Reverse-Proxy einrichten → MakerLab Pass mit der endgültigen HTTPS-Adresse installieren → Zugriff und Anmeldung prüfen.** Danach erklärt sie, wie du die Anwendung aktualisierst, den Zustand prüfst und Fehler einordnest. Du arbeitest in der Proxmox-Konsole des Containers als `root`. Die Webseite öffnest du später im Browser deines normalen PCs.

Ab **0.6.0** kann der NFC-Test mit der [Desktop-App für Windows und Linux](Desktop-Terminal.md) erfolgen, seit 0.6.1 auch mit eigenem Zorin-Paket. Reader direkt am App-PC anschließen, Server und bestehenden Stations-Anzeigeschlüssel im GUI einstellen. Für die **Einweisungsanzeige 0.6.2 zuerst den Server regulär auf den bereitgestellten 0.6.2-Stand und dann die Desktop-App aktualisieren**; Schema bleibt 0019, keine neue Migration oder Serverbibliothek. Desktop-Abhängigkeiten ausschließlich im App-Paket beziehungsweise eigener Desktop-Umgebung verwenden, nicht in der Server-Umgebung installieren. Der vorhandene Terminal-LXC muss nicht erneut eingerichtet werden.

Die aktuelle Anwendung enthält Konten, PDF-Einweisungen, externe Zertifikate, Tätigkeitsregeln, SMTP/Ablaufmails, NFC/Anwesenheit und den internen Chat. Nach der erfolgreichen Neuinstallation von **0.3.4** hat der Nutzer auch das erfolgreiche Update auf **0.5.0** bestätigt. Genaue Revision und Schemaausgabe wurden nicht neu übermittelt. Der einmalige Serviceschritt unter [Nach dem Update](#nach-dem-update) betrifft ältere Stände ohne eingerichtete Hintergrunddienste. Direkt nach dem Installationsabschluss folgt unten die [Einrichtung des ersten Admins](#nach-der-installation-ersten-admin-einrichten). Das separate Kiosk-Erstsetup hat eine eigene [Anleitung mit Prüfplan](Kiosk-Testterminal.md).

## Update 0.6.18: Startseitenlisten und größere Logvorschau

Im Debian-Container das vorhandene Updateskript ausführen:

```bash
bash /opt/makerlab-pass/current/script/upDateMakerLabPassService
```

Erwartet: Version **0.6.18**, Exit-Code **0**, Webdienst **active**, Schema weiterhin **0026**. Keine erneute Installation oder Änderung der Zertifikate erforderlich. Danach Startseite abgemeldet neu laden: bis zu drei nächste persönliche Termine und drei aktuelle veröffentlichte Einweisungen erscheinen automatisch; fehlen passende Einträge, zeigt die betreffende Kachel eine Meldung. Die wichtigen Hinweise bleiben in der dritten Kachel. Beschriftungen standardmäßig Englisch, temporär über die Sprachwahl Deutsch. Unter **Einstellungen → Protokolle** sind jetzt bis zu 100 aktuelle Logeinträge sichtbar. [Details zur Startseite](Konten-und-Anmeldung.md#automatische-startseitenlisten-ab-0618), [Loganzeige](Protokollierung.md#100-aktuelle-logeinträge-ab-0618). Reale Serverübernahme und visuelle Abnahme dieses Standes noch offen.

## Update 0.6.17: konsistentes Englisch und temporäre Sprachwahl

Reguläres Backendupdate über **bash /opt/makerlab-pass/current/script/upDateMakerLabPassService**. Schema bleibt **0026**; keine neue Bibliothek, Desktop-App oder Dienstneueinrichtung. Kontosprachen, Mail-Einstellungen und vorhandene Daten bleiben erhalten. Die Startseite und alle übrigen öffentlichen Einstiegsseiten beginnen wieder auf Englisch; eine explizite Auswahl im Kopf kann die aktuelle anonyme Sitzung vorübergehend auf Deutsch umstellen. Die Profilsprache gewinnt nach der Anmeldung. [Bedienung und Sprachregeln](Sprachen.md#englisch-als-standard-und-temporäre-sprachwahl-ab-0617).

Nach erfolgreichem Update Version 0.6.17 und Bereitschaft prüfen. In einer neuen privaten Browsersitzung ohne Anmeldung die englische Startseite öffnen, im Kopf Deutsch wählen und übernehmen, danach Anmeldung und Registrierung öffnen: dieselbe temporäre Sprache muss erhalten bleiben. Anschließend mit einem Testkonto anmelden und prüfen, dass dessen gespeicherte Profilsprache gilt. Abmelden setzt die öffentliche Sprache auf Englisch zurück. Visuelle Desktop-/Mobilprüfung, echtes Serverupdate und Nutzerabnahme noch offen. Die zehn vorher erstellten Markdown-Beispielchecklisten können weiterhin unabhängig von der UI-Sprache als Inhalte hochgeladen werden; ihre fachliche Freigabe erfolgt gesondert.

## Update 0.6.16: öffentliche Startseite

Reguläres Backendupdate über **bash /opt/makerlab-pass/current/script/upDateMakerLabPassService**. Schema bleibt **0026**; keine neue Bibliothek, Desktop-App oder Dienstneueinrichtung. Vorhandene Mail-Einstellungen, lokale Bindung auf 127.0.0.1:8080 und HTTPS-Konfiguration bleiben bestehen. Die neue Startseite erklärt MakerPass und bietet die Registrierung im dunklen Logokasten an. Zwei Kacheln sind zunächst klar gekennzeichnete Platzhalter; die dritte enthält den wichtigen Spamhinweis. [Bedienung](Konten-und-Anmeldung.md#öffentliche-startseite-ab-0616).

Nach erfolgreichem Update Versions-/Bereitschaftsausgabe prüfen. Im abgemeldeten oder privaten Browserfenster https://makerpass.hs-pforzheim.de öffnen: erwarteter Titel **Dein Einstieg ins MakerLab.**, Registrierungsbutton, Anmeldelink, drei Kacheln und Version 0.6.16 im Footer. Bereits angemeldete Nutzer sehen weiterhin ihre persönliche Übersicht. /health/ready bleibt der technische Bereitschaftsnachweis; auf der öffentlichen Seite gibt es keine Installationsstatuskarte mehr. Erst echte Nutzerprüfung als visuelle Abnahme dokumentieren. Serverupdate und visuelle Desktop-/Mobilprüfung aktuell offen.

## Produktionsübernahme 0.6.15 bestätigt

Am 15. Dezember 2026 bestätigt der Bereitschaftsendpunkt über HTTPS die installierte Revision **2c01c7cd120191037d5dfac8f53cd2394daf38a2**. /login zeigt im ausgelieferten HTML Version **0.6.15** und beide Spamhinweise; beide Endpunkte liefern HTTP 200. Der Nutzer bestätigt den tatsächlichen E-Mail-Empfang. Normale Versandaktivierung, Ablageordner und visuelle Desktop-/Mobilprüfung bleiben separat offen. Kein erneutes Backendupdate allein für diese Dokumentationsnachführung erforderlich. [Mail-Teilabnahme und nächster Schritt](E-Mail-und-Zertifikate.md#reale-teilabnahme-0615-am-15-dezember-2026).

## Update 0.6.15: internes SMTP-Relay und Spamhinweis

Reguläres Backendupdate mit vorheriger Sicherung; **Schema 0026 bleibt unverändert**. Keine neue Bibliothek, Desktop-App oder Dienstneueinrichtung erforderlich. Neue Auswahl **Ohne Verschlüsselung (Relay ohne Anmeldung)** wird erst nach dem Update sichtbar. Vorhandene Mail-Einstellungen werden beim Update nicht automatisch auf diesen Modus umgestellt. Anschließend den ausdrücklichen Nutzerwunsch unter [SMTP-Relay ohne Verschlüsselung](E-Mail-und-Zertifikate.md#smtp-relay-ohne-verschlüsselung-ab-0615) umsetzen: speichern, Testmail und tatsächlichen Empfang prüfen, dann Versand aktivieren. Der wichtige Spamhinweis erscheint öffentlich auf /login.

Am **15. Dezember 2026** hat der Nutzer die neue Produktionsinstallation **0.6.14**, Revision **07bafa0dbf41f50c0fb11e634c48a41e185f20aa**, Schema **0026**, unter https://makerpass.hs-pforzheim.de bestätigt. Debian 13 LXC, 4 GiB RAM, zwei CPU-Kerne, 24 GiB Systemlaufwerk. NGINX läuft im selben Container und leitet HTTPS intern an 127.0.0.1:8080 weiter. Die lokale systemd-Ergänzung **/etc/systemd/system/makerlab-pass.service.d/10-local-backend.conf** setzt hierfür den vollständigen Startbefehl mit zwei Workern und 300 Sekunden Zeitlimit; bei künftigen Änderungen an Port, Workerzahl oder Startoptionen diese lokale Ergänzung mitprüfen. Automatische Anwendungsupdates sind ausgeschaltet. Dienststarts, Bereitschaft über HTTPS, HTTP-Weiterleitung, Adminanlage/-anmeldung und erneute Prüfung nach Debian-Paketaktualisierung sind bestätigt.

Das von der Hochschule gelieferte Webzertifikat gilt bis **2. Juli 2027**. Erneuerung vorher organisieren. Code, vertrauliche Konfiguration und Zertifikatsschlüssel liegen getrennt. Der bisherige SMTP-Test war nicht erfolgreich; daraus keine reale Mailabnahme ableiten. Die neue Version 0.6.15 ist lokal vorbereitet und vom Nutzer zur Veröffentlichung freigegeben; Serverupdate und Mail-/Hinweisabnahme stehen noch aus. Eine gesonderte ausführliche Einsteigeranleitung zum tatsächlich durchgeführten Zertifikats-/Installationsablauf bleibt für später vorgesehen.

## Teilnehmergrenze für Termine 0.6.14 und Schema 0026

Reguläres Backendupdate nach vorheriger Sicherung mit Migration **0025 → 0026**. Die neue optionale Spalte max_participants erhält alle bestehenden Termine und Buchungen zunächst ohne Teilnehmergrenze. Neue Termine und Formularbearbeitungen verlangen eine maximale Teilnehmerzahl von 1–9999; ein Absenken unter vorhandene Buchungen ist gesperrt. Freie Plätze und Ausgebucht werden angezeigt; Buchungen werden auch bei gleichzeitigem Zugriff gegen die Grenze geprüft. Eine eigene Stornierung gibt den Platz wieder frei. [Bedienung, Bilder und Prüfplan](Einweisungen.md#maximale-teilnehmerzahl-ab-0614).

Keine neue Bibliothek, Dienstkonfiguration, Matrixfreigabe oder Desktop-App erforderlich. Portable Sicherungen enthalten die Grenze und erfordern wie bisher denselben Schemastand auf Quelle und Ziel. Keine reale Installation verändert; echte Übernahme/Abnahme offen.

## Persönliche Terminübersicht 0.6.13

Reguläres Backendupdate mit neuen Templates und statischen Dateien; Schema bleibt **0025**. Keine neue Migration, Bibliothek, Matrixfreigabe oder Desktop-App erforderlich. Alle aktiven eingerichteten Konten finden **Persönlich → Termine** mit allen Einweisungsterminen als Tabelle, 30 Terminen je Seite, eigener Buchung/Anwesenheit und Detailzugang. Die Hinweiseausblendung erledigter persönlicher Einweisungen und die geschützte Mitarbeiterverwaltung bleiben erhalten. [Bedienung, Bilder und Prüfplan](Einweisungen.md#persönliches-menü-termine-ab-0613). Keine echte Installation verändert; reale Übernahme/Abnahme offen.

## Einweisungstermine 0.6.12 und Schema 0025

Reguläres Backendupdate mit vorheriger Sicherung und Migration **0024 → 0025**. Neue Tabellen instruction_appointments und instruction_bookings speichern versionierte Termine, unveränderliche Checklistenquelle, Buchungen, Anwesenheit und Verweise auf individuelle Protokolle. Bestehende Einweisungen und Nachweise bleiben erhalten. Keine neue Bibliothek, Dienstkonfiguration oder Desktop-App erforderlich. Portable Sicherungen enthalten die neuen Tabellen; für einen Import müssen Quelle und Ziel dasselbe Schema haben. Alte Sicherungen gegebenenfalls zuerst in einer passenden isolierten Version wiederherstellen und regulär migrieren.

**Verwaltung → Einweisungstermine** und der aufklappbare Übersichtsbereich bieten Planung, Buchung und gemeinsame Durchführung mit expliziter Anwesenheitsauswahl. Neue Rechte **appointments.manage** und **appointments.view** in bestehenden Matrizen ausdrücklich erteilen; Durchführung zusätzlich mit dem vorhandenen Praxisrecht und Kontoleserechten. Nicht erschienene Personen erhalten keine Bestätigungsaufgabe. [Bedienung, Bilder und Prüfplan](Einweisungen.md#persönliche-einweisungstermine-ab-0612). Keine echte Installation verändert; reale Übernahme/Abnahme offen.

## Update 0.6.11: gefilterte Modulauswahl

Normales Backendupdate, Schema bleibt **0024**; keine neue Migration, Bibliothek, Dienstkonfiguration oder Desktop-App erforderlich. Unter Modulzugang bietet der Zuweisungsselect nur noch nicht bearbeitete aktive veröffentlichte Module des betrachteten Kontos an. Historie gilt über Versionen/Sprachen, ein Eintrag je Modul, bei fehlenden Treffern ein Hinweis. Vorhandene Zugänge und Präsenznachweisauswahl behalten ihre bisherigen Regeln. [Bedienung, Bilder und Prüfstand](Einweisungen.md#modulzugang-nur-unbearbeitete-module-ab-0611). Keine echte Installation verändert; reale Übernahme/Abnahme offen.

## Update 0.6.10: Datensicherung und Hiwi-Datenschutz

Reguläres Backendupdate, Schema bleibt **0024**; keine neue Migration, Bibliothek oder Desktop-App erforderlich. **Einstellungen → Datensicherung** bietet ausschließlich System-Admins vollständigen Export und bestätigten Import in eine neue Installation, ohne Logdateien. Vor dem vollständigen Ersatz wird das Ziel gesichert. Nach Import mit Zugangsdaten aus der Sicherung anmelden und SMTP prüfen; alte Sitzungen/Links und wartende Mails werden nicht wieder aktiv. [Schrittweise Umzugsanleitung, Bilder, Proxygrenzen und Rücksicherung](Datensicherung.md).

Der erzeugte Gunicorn-Webdienst erhält für die begrenzten synchronen Sicherungen ein Zeitlimit von **300 Sekunden**. Bei einem Reverse Proxy für den Importpfad die Uploadgrenze auf **513 MiB** einschließlich Formularrahmen und passende Zeitlimits setzen; vorhandene Proxy-/HTTPS-/Zugriffsvorgaben beibehalten. Die Anwendung selbst begrenzt die Sicherungsdatei auf 512 MiB. Während des Imports mit einer kurzen Unterbrechung für andere Schreibzugriffe rechnen; bevorzugt eine neue, noch nicht genutzte Zielinstallation verwenden. Kein selektiver Datenimport in diesem Schritt.

Die ausdrücklich freigegebenen Hiwi-Regeln sind ebenfalls umgesetzt: fremde E-Mail, abgeschlossene Einweisungen und noch persönliche Einweisungsschritte sehen, Chat öffnen; keine weiteren fremden Profildaten. Auch frühere großzügige Matrizen und Direktaufrufe umgehen diese Grenze nicht. [Hiwi-Bedienung und Bilder](Konten-und-Anmeldung.md#hiwi-datenschutz-ab-0610). Lokale Tests von echter Serverübernahme unterscheiden; kein reales Deployment oder Proxyupdate ausgeführt.

## Update 0.6.9: kompaktere Oberfläche

Normales Backendupdate mit neuen Templates und statischen Dateien. Schema bleibt **0024**; keine neue Migration, Bibliothek, Dienstkonfiguration oder Desktop-App erforderlich. Protokollvorschau, Einstellungsnavigation und vier Verwaltungslisten sind kompakter. Übersicht und Meine Einweisungen starten mit geschlossenen verfügbaren Angeboten; die Übersicht zeigt ungelesene eigene und berechtigte Teamnachrichten. Der Terminhinweis bezeichnet nur eine künftige Funktion, keine bereits verfügbaren Einladungen. [Bedienung, Bilder und Prüfstand](Oberflaechenpruefung.md#lokale-prüfung-069-kompaktere-oberfläche). Nach Übernahme die neuen Ansichten mit den jeweils berechtigten Rollen prüfen. Keine echte Installation verändert; Serverübernahme und Nutzerabnahme offen.

## Update 0.6.8: persönliche Einweisungen als Verwaltungsaufgabe

Den normalen Backendupdateweg verwenden. Schema bleibt 0024; keine zusätzliche Bibliothek und kein Desktop-Appupdate allein für diese Ergänzung. Nach erfolgreicher Übernahme erscheint für eingerichtete berechtigte Mitarbeiter/Admins **Verwaltung → Persönliche Einweisungen** mit einer Anzahl, auch wenn sie null ist. Erforderlich sind das bestehende Recht **Praktische Einweisung bestätigen** und die jeweiligen Kontoleserechte. Die neue Liste trennt Online-Rückstände, offene Durchführung und fehlende Teilnehmerbestätigung. [Bedienung, Bilder und Prüfplan](Einweisungen.md#persönliche-einweisungen-auffinden-ab-068).

Eine Kontoanlage allein erzeugt keine Einweisungsaufgabe. Aufgaben entstehen durch aktive Modulzuweisung oder Beginn einer Einweisung; bestehende Abschlüsse werden nicht neu geöffnet. Konto-/Startpassworthinweise in der Aufgabenliste beachten. Es wurde keine echte Installation aktualisiert; Serverübernahme und Nutzerabnahme sind offen.

## Update 0.6.7: tägliche Protokolle und automatische Löschung

Den normalen Backendupdateweg dieser Anleitung verwenden. Migration **0024** ergänzt eine Datei-Exportwarteschlange und erhält vorhandene Konten, Nachweise, Einstellungen sowie die Datenbank-Audithistorie. Das Updateskript richtet den neuen Protokolldienst samt Minuten-Timer ein und startet ihn nach der Web-Bereitschaftsprüfung. Es genügt nicht, nur Pythondateien ohne Migration und neue Dienstdateien zu übernehmen. Eine zusätzliche Desktop-Appinstallation ist hierfür nicht nötig.

Nach erfolgreichem Serverupdate als System-Admin **Einstellungen → Protokolle** öffnen. Zunächst sind alle Aktionen und 30 Tage Aufbewahrung gewählt. Das Eingabefeld und die einzelnen Aktionen lassen sich für den Testbetrieb anpassen. Vollständige Tagesdateien enthalten auch geschützte System-Admin-Aktivitäten und sind deshalb ausschließlich für System-Admins zugänglich. Etwa nach der ersten Minute sollten Exportzeit und erste Tagesdatei erscheinen. [Bedienung, Bilder und Prüfplan](Protokollierung.md).

Der Timername lautet `makerlab-pass-logs.timer`, der zugehörige Dienst `makerlab-pass-logs.service`. Bei Fehlern den [Betriebshinweisen](Protokollierung.md#automatik-installation-und-betrieb) folgen. Aufbewahrung löscht die Tagesdateien, nicht die getrennte Datenbank-Audithistorie oder frühere Sicherungen. Diese Änderung wurde lokal geprüft; echte Übernahme und Timerprüfung im Server-LXC stehen noch aus.

## Neuinstallation im HTTP-Testbetrieb: Standardport 80

Auf Nutzerwunsch verwenden **neue HTTP-Testinstallationen** mit `--homeoffice` jetzt Port **80**. Die Browseradresse lautet `http://CONTAINER-IP`, ohne `:8080`. Verwende die unten aktualisierten Homeoffice-Befehle. Die Vorschau zeigt auch den vorgesehenen Webdienst-Port; die echte Installation verlangt weiterhin die ausdrückliche Bestätigung mit `JA`.

Eine ausdrücklich angegebene abweichende URL wie `http://CONTAINER-IP:8080` wird weiterhin berücksichtigt und schlägt ihren Port im Dialog vor. Eine andere Portwahl muss mit der öffentlichen Testadresse übereinstimmen. Der Webdienst bleibt beim eigenen Dienstkonto; ausschließlich für HTTP/80 richtet seine systemd-Unit `CAP_NET_BIND_SERVICE` ein. Versand-, Erinnerungs- und Updatedienste erhalten diese Berechtigung nicht. Keine globale Änderung der Python-Dateirechte oder Netzwerksystemeinstellungen.

**Produktions-HTTPS** verwendet öffentlich weiterhin Port **443** am Reverse Proxy. Dessen interner Backendport bleibt getrennt und wird bei der Produktionsinstallation als solcher bezeichnet. Der Installer richtet weiterhin kein Zertifikat oder Reverse Proxy automatisch ein. Bestehende gespeicherte Ports bleiben erhalten. Am laufenden Server wurde nichts angepasst; der Nutzer prüft den Ablauf durch eine Neuinstallation. Die geänderten Skripte müssen dafür im verwendeten GitHub-Stand vorliegen, weil der Installer einen sauberen Checkout auf dem gewählten Remote-Commit verlangt.

31 isolierte Betriebs-/Kioskprüfungen erfolgreich, einschließlich Standardadresse ohne Port, Portabgleich, privater Adressgrenze, Dienstkonto/Bindeberechtigung, bestätigter Erstinstallation, Abbruch, Vorschau und bisherigen Updatefällen. Die Tests schreiben ausschließlich temporäre Testziele und simulieren Hostdienste. Eine echte LXC-Neuinstallation und der Dienststart auf Port 80 sind damit noch nicht abgenommen.

## Update 0.6.6: eindeutige Archivierung und Modulwiederaktivierung

Den normalen Backendupdateweg verwenden. Schema bleibt **0023**; keine neue Migration, Bibliothek, Dienstkonfiguration oder Desktop-Appinstallation erforderlich. Archivierte Module werden beim Update nicht automatisch wieder aktiviert; einzelne Versionsstatus, Nachweise und Pausen bleiben erhalten.

Nach Übernahme führt **Module verwalten → Gesamtes Modul verwalten** zur neuen Statusprüfung und bestätigten Modularchivierung beziehungsweise Wiederaktivierung. Nur eine alte Fassung über ihren Versionseditor und **Nur diese Version archivieren** stilllegen. Bei versehentlicher Modularchivierung zuerst die gespeicherten Versionsstatus prüfen und bei Bedarf das Modul ausdrücklich wieder aktivieren, danach gegebenenfalls nur V1 archivieren. [Vollständiger Ablauf und Prüfplan](Einweisungen.md#version-oder-ganzes-modul-archivieren-ab-066). Echte Übernahme und Nutzerabnahme von 0.6.6 sind offen.

## Update 0.6.5: persönliche Einweisung mit Checkliste, Schema 0023

Den normalen Backendupdateweg einschließlich Migration **0023** verwenden. Die Migration ergänzt Checklisten und persönliche Protokolle; bestehende Konten, Karten, Stationsschlüssel, veröffentlichte Einweisungsfassungen und Nachweise bleiben erhalten. Vorhandene Entwürfe und neue Fassungen verwenden bei erforderlicher persönlicher Einweisung den neuen Ablauf. Keine neue Bibliothek, kein zusätzlicher Dienst und kein Desktop-Appupdate allein für diese Webfunktion nötig. Eine Rückkehr zum alten Schema benötigt die vorherige vollständige Sicherung.

Der **Modulersteller** erstellt und prüft die `.md`-Datei. Nach dem Update im Entwurf unter **Module verwalten → Fassung → Checkliste für die persönliche Einweisung** hochladen, Vorschau prüfen und zusammen mit dem PDF veröffentlichen. Für bestehende veröffentlichte Module eine neue Fassung anlegen; keine laufenden Durchläufe oder historischen Nachweise automatisch umstellen. Berechtigte Mitarbeiter öffnen die Aufgaben auf ihrer Übersicht. Teilnehmer bestätigt nach dokumentierter Durchführung im selben Modul wie die Online-Lesebestätigung mit seinem Namen. Bis dahin kein vollständiger Nachweis.

[Vollständiger Ablauf, Formatvorlage und Prüfplan](Einweisungen.md#persönliche-einweisung-mit-markdown-checkliste-ab-065). Echte Übernahme und Abnahme mit der vom Modulersteller gelieferten Datei sind noch offen; lokale Umsetzung und synthetische Browserprüfungen sind keine reale LXC-Installation.

## Erweiterung 0.5.22: NFC-Anzeige auf Terminal-LXC 131, Schema 0019

Zwei getrennte Schritte: **Server-LXC 130** über den vorhandenen Updateweg auf den bereitgestellten Stand 0.5.22 bringen; Migration **0019** ergänzt nur die Stations-Anzeigeschlüssel und erhält Karten/Besuche. Danach unter Einstellungen → Stationen für die aktive Station den eigenen Anzeigeschlüssel erzeugen. Der bestehende HTTP-Testschalter muss eingeschaltet bleiben. Schlüssel nur einmal angezeigt, nicht in Kommandozeilen oder Chat übernehmen.

**Terminal-LXC 131** mit dem neuen Skript `setupMakerLabPassTerminalReader` erweitern, nicht das ursprüngliche Kiosk-Erstsetup wiederholen. Zuerst --prepare, dann genau das bestätigte USB-Gerät vom Proxmox-Host durchreichen, danach den vollständigen kontaktlosen Linux-Readernamen wählen und den Schlüssel verdeckt im Einrichtungsdialog eingeben. Lokaler Dienst und Browser starten anschließend gemeinsam. Die bestehende Bildschirmgröße und RDP-/VNC-Konfiguration bleiben erhalten; die Browseradresse wird auf die lokale Anzeige gesetzt. Auflage zeigt Namen, Abheben oder Fehler zeigt Logo. Keine automatische Anwesenheit.

Die [vollständige phasenweise Anleitung](Kiosk-Testterminal.md#nfc-anzeige-auf-dem-vorhandenen-terminal-ab-0522) trennt Host-, Server- und Terminalbefehle und enthält die bestätigten IDs und Adressen. Jeder neue Installer beginnt mit einer schreibfreien Vorschau und verlangt vor tatsächlichen Änderungen JA. Gerätefreigabe nur bei gestopptem Container, keine breite USB-Freigabe; nach physischem Wiederanschluss beziehungsweise USB-Nummernwechsel die spezifische Gerätezuordnung bei gestopptem Container aktualisieren und anschließend starten. Die reale 0.5.22-Installation und Abnahme sind noch offen.

## Erweiterung 0.5.21: NFC-Zuordnung per Scan, Schema 0018

Normaler Updateweg einschließlich Migration **0018**. Sie ergänzt kurzlebige Readerkopplungen und Zuordnungsaufträge. Vorhandene Konten, Kartenprüfwerte, aktive/gesperrte Karten, Besuche, Nachweise und Nachrichten bleiben erhalten. Altbestand oberhalb des neuen Limits wird nicht automatisch gesperrt: vor weiterer Aktivierung/Zuordnung die Zahl aktiver Karten korrigieren. Ab jetzt höchstens eine aktive Karte je Person, bei der Personengruppe Mitarbeitende drei.

Nach dem Update stehen Scanbutton im Konto, zentrale Kartenübersicht und manuelle Ersatzzuordnung zur Verfügung. Für den vom Nutzer gewünschten ersten Testbetrieb ist **HTTP ohne Zertifikat** zugelassen: als System-Admin **Einstellungen → Allgemein → NFC-Reader im HTTP-Testbetrieb zulassen** einschalten und speichern. Den lokalen Reader mit `--enroll --http-test --portal-url http://DEINE-PRIVATE-IP:8080` und seinem exakten kontaktlosen Namen starten; der [NFC-Leitfaden](NFC-und-Anwesenheit.md#reader-für-die-verwaltungszuordnung-verbinden) enthält den vollständigen Aufruf für den dokumentierten Testserver. Serverfreigabe und Startoption sind beide erforderlich. Kopplungscode im Backend eingeben, danach Karten im Konto scannen und bestätigen. Der bestehende Homeoffice-Modus und private IPv4-Adressen sind Voraussetzung. Die Korrektur bleibt 0.5.21/Schema 0018, ohne zusätzliche Migration oder Bibliothek.

Später den HTTP-Testschalter ausschalten und den Reader an der eingerichteten HTTPS-Adresse neu koppeln. Eine Änderung am Schalter beendet Kopplungen und offene Scans, erhält gespeicherte Karten und Besuche. Die mTLS-Terminalstation für Anwesenheitsbuchungen ist getrennt von dieser Arbeitsplatz-Kartenausgabe. Es wurde kein echtes Serverupdate, Zertifikat oder Readerautostart durch Codex eingerichtet.

Auf dem Reader-PC Version 0.5.21 des Checkouts verwenden und den optionalen Readerclient mit `--enroll` starten. Neue Serverabhängigkeiten gibt es nicht; pyscard bleibt eine separate Readerabhängigkeit. Pro Verwaltungssitzung den angezeigten Code unter **NFC-Karten verwalten → Reader verbinden** eingeben, danach Karten im Konto scannen und ausdrücklich speichern. Schritte und offene Abnahme im [NFC-Leitfaden](NFC-und-Anwesenheit.md#reader-für-die-verwaltungszuordnung-verbinden). Vorhandene Browserseiten nach dem Update neu laden. Rückkehr zu Schema 0017 nur über die vorherige vollständige Sicherung.

## Erweiterung 0.5.20: direkter NFC-Lesedienst, Schema unverändert 0017

Der neue PC/SC-Lesedienst läuft auf dem Rechner, an dem der Reader angeschlossen ist. Die optionale Abhängigkeit `pyscard==2.3.2` wird dort separat installiert; der Portalserver braucht sie nicht. Für die lokale Windows-Diagnose ist kein Serverupdate erforderlich. [Reader-Einrichtung und Prüfplan](NFC-und-Anwesenheit.md#pcsc-reader-unter-windows-und-linux-0520) beschreiben Auflistung, gezielte Schnittstellenwahl und UID-Lesen. CR393 mit einem Tag unter Windows geprüft; CR392AC und echte Terminalbuchung offen. Keine automatische Einrichtung von USB-Passthrough, Autostart oder mTLS-Zertifikaten.

## Erweiterung 0.5.19: Admin-Lesebestätigungen, Schema 0017

Normaler Updateweg einschließlich Migration **0017**. Sie ergänzt den Nachrichtenmodus und persönliche Team-Lesungen. Neue Nachrichten von Admin/Super-Admin an MakerLab werden pro Teamkonto bestätigt; andere Absender behalten den gemeinsamen Status. Keine neue Bibliothek oder Dienstkonfiguration.

Altbestand wird nach der Absenderrolle beim Update eingeordnet. Ein konkret bekannter alter Erstleser behält seine persönliche Bestätigung; unbekannte frühere Leser gelten nicht automatisch als bestätigt. Deshalb können alte Admin-Nachrichten bei weiteren Teamkonten wieder als ungelesen erscheinen. Vorhandene Texte, Nachrichten und alte Quittungen bleiben erhalten. Bereits offene Chatseiten nach dem Update neu laden, damit die neuen konto-/sitzungsgebundenen Anzeige-Tickets verwendet werden. Keine Anmeldung oder Sprachpräferenz wird pauschal zurückgesetzt.

[Bedienung und lokale Bilder](Chat-und-Nachrichten.md). Synthetische lokale Tests mit mehreren Teamkonten und datenerhaltendem Upgrade; keine reale Installation oder Mailzustellung verändert. Reales Update und Nutzerabnahme offen.

## Erweiterung 0.5.18: getrennte Menügruppen, Schema unverändert 0016

Normales Anwendungsupdate verwenden. Persönliche Funktionen oben, berechtigte Verwaltungsaufgaben darunter; persönliche und Teamnachrichten mit getrennten Zählern. Keine neue Migration, Bibliothek oder Dienstkonfiguration. [Bedienung und lokale Bilder](Konten-und-Anmeldung.md). Codex hat keine reale Installation verändert; Update und Nutzerabnahme offen.

## Korrektur 0.5.17: Modulgrund, Schema 0016

Der normale Updateweg führt jetzt bis Migration **0016**. Auch eine bereits auf 0.5.17 mit Schema 0015 aktualisierte Installation benötigt für diese Korrektur das neue Update. Migration 0016 ergänzt nur trainings.archive_reason; Versionsgründe und Nachweise bleiben erhalten. Keine neue Bibliothek oder Dienstkonfiguration.

Im Editor Modul archivieren aufklappen: Pflichtgrund direkt vor dem Button. Nach bewusstem Archivieren erscheint der gespeicherte Modulgrund im gekürzten Nutzerhinweis. Bestehende unbekannte Modulgründe bleiben leer. [Bedienung und lokale Bilder](Einweisungen.md). Übernahme und Nutzerabnahme dieser Korrektur offen; Codex hat keine reale Installation verändert.

## Erweiterung 0.5.17: Archivierungsgrund, Schema 0015

Der normale Updateweg führt vor dem Start Migration **0015** aus. Sie ergänzt nur `training_versions.archive_reason`; bestehende Versionen, bereits archivierte Fassungen ohne Grund, Fortschritte, Nachweise und Kontodaten bleiben erhalten. Keine neue Bibliothek, Mailkonfiguration oder zusätzlicher Dienst erforderlich. Bereits archivierte Fassungen ohne Grund zeigen einen erklärenden Altbestandshinweis; es wird kein Grund erfunden.

Nach Übernahme mit vorgesehenen Testdaten Pflichtgrund im Editor, persönliche Archivmeldung mit Grund, aktuellen Ersatzlink bzw. Hinweis ohne Ersatz und erhaltene Nachweisgültigkeit prüfen. Die fachliche Wiederholungsentscheidung bleibt beim Team. Ein neuer Durchlauf muss ausdrücklich gestartet und gelesen werden. [Bedienung und lokale Bilder](Einweisungen.md). Keine reale Installation wurde durch Codex verändert; Schema-Update und Nutzerabnahme offen.

## Erweiterung 0.5.16: Filter und Sortierung, Schema unverändert 0014

Normales Anwendungsupdate verwenden. Sprache, Version, Status und Teiltextsuche in der Modulverwaltung ergänzen die Sortierauswahl. Keine neue Migration oder Abhängigkeit und keine Datenumschreibung. [Bedienung und lokale Bilder](Einweisungen.md). Reales Update und Nutzerabnahme offen.

## Erweiterung 0.5.15: Modulverwaltung, Schema unverändert 0014

Normales Anwendungsupdate verwenden. Keine neue Migration oder Abhängigkeit. Modulübersicht nun als Tabelle, Erstellen über eigenes Formular; Hauptmenü bleibt bei Meine Einweisungen. Code, interne IDs und bisherige Nachweise bleiben erhalten. Änderungszeit aus vorhandenen Protokollen, gegebenenfalls Veröffentlichung; unbekannte Altzeit als —. [Bedienung und lokale Bilder](Einweisungen.md). Reales Update und Nutzerabnahme offen.

## Erweiterung 0.5.13: Hilfe und erste Schritte, Schema 0014

Der normale Updateweg führt vor dem Start Migration **0014** aus. Sie ergänzt nur die optionale kontobezogene Ausblendpräferenz; bestehende Konten, Sprachen und Fachdaten bleiben erhalten. Keine neue Bibliothek, Mailkonfiguration oder zusätzlicher Dienst erforderlich.

Vorhandene Konten sehen die neue Einstiegskarte bei ihrem nächsten Übersichtsaufruf, bis sie **Weiter zur Übersicht** wählen. Das Ausblenden bleibt über Sitzungen/Neuanmeldungen erhalten. **Hilfe** steht unabhängig von den konfigurierten Links immer im Footer. Nach Übernahme mit vorgesehenem Testkonto englischen Einstieg, deutschen Sprachwechsel, Ausblenden, erneute Anmeldung und Footer-Zugang prüfen. Ein erforderlicher Erstpasswortwechsel bleibt vorgeschaltet. [Bedienung und lokale Bilder](Hilfe-und-Erste-Schritte.md). Keine reale Installation wurde durch Codex verändert; Update und Benutzerabnahme offen.

## Erweiterung 0.5.12: Galerie-Dialog

Keine neue Migration oder Abhängigkeit; Schema bleibt **0013**. Der normale Updateweg übernimmt die neuen Templates und das lokale Galerie-Script. Nach Übernahme mit einem vorgesehenen Testkonto Einweisung weiterlesen öffnen, Größenanpassung, Vor-/Zurückblättern, Zoom, ×/Esc und aktualisierten Fortschritt prüfen. Die abschließende Namens-/Hakenbestätigung muss weiterhin ausdrücklich erfolgen. Auf Mobilgeräten bleiben Bedienelemente sichtbar; ohne JavaScript bleiben die normalen Seitenlinks nutzbar. [Bedienung und lokale Bilder](Einweisungen.md). Keine reale Installation wurde durch Codex verändert; Übernahme und Benutzerabnahme offen.

## Erweiterung 0.5.11: Einweisungsnavigation

Keine neue Migration oder Abhängigkeit; Schema bleibt **0013**. Nach dem normalen Update eine vorgesehene Testeinweisung öffnen: Navigation oben und unten, Zurückblättern und erneutes Vorwärtsblättern sowie die Bezeichnungen Einweisung weiterlesen/ansehen/herunterladen prüfen. Bestehende Fortschritte, ausdrückliche Namens-/Hakenbestätigung und Nachweise bleiben erhalten. [Bedienung und lokale Bilder](Einweisungen.md). Keine reale Installation wurde durch Codex verändert; Übernahme und Benutzerabnahme offen.

## Erweiterung 0.5.10: Markdown und Footer-Links

Schema bleibt **0013**, keine neue Datenbankmigration. Den normalen Updateweg einschließlich Installation aus requirements.lock verwenden: Die Hash-gesperrten Abhängigkeiten ergänzen markdown-it-py und mdurl für serverseitiges Markdown-Rendering. Vorhandene MakerLab-/Rechtstext-URLs bleiben erhalten und werden erst bei ausdrücklichem Speichern in die neue Struktur übernommen. Keine neue Mailkonfiguration, kein externer Renderdienst und kein zusätzlicher Webserverdienst erforderlich.

Nach Übernahme als System-Admin unter **Einstellungen → Webpage** fünf Linktitel/Adressen/Öffnungsarten und die eigenen Markdown-Texte für Impressum/Datenschutz prüfen. Vorschau veröffentlicht nichts; anschließend bewusst speichern und beide Seiten ohne Anmeldung sowie die Linkziele prüfen. Tab-/Fensterdarstellung hängt auch vom Browser ab. [Bedienung und synthetische Bilder](Webpage-und-Rechtstexte.md). Keine echte Installation oder echten Texte wurden durch Codex verändert; reales Update und Abnahme offen.

## Erweiterung 0.5.9: Profilbild und Anschrift, Schema 0013

Der bestehende Updateweg führt vor dem Start der neuen Anwendung Migration **0013** aus. Sie ergänzt die optionalen Tabellen für Profilbilder und Postanschriften; alte Konten, Chats, Sitzungen und übrige Fachdaten bleiben erhalten. Nach dem Update beginnen vorhandene Konten ohne Bild und Anschrift. Keine neue Bibliothek, kein externer Bilddienst, kein zusätzlicher Dateispeicher und keine neue Mailkonfiguration erforderlich; vorhandenes Pillow wird verwendet. Bilder und Anschriften liegen in der bestehenden SQLite-Datenbank und werden mit ihr gesichert.

Nach Übernahme mit vorgesehenen Testkonten eigenes Profil öffnen, Bild auswählen/Vorschau/speichern, im Chat prüfen und Bild wieder entfernen. Ohne Bild müssen Vor-/Nachnamensinitialen erscheinen, der gemeinsame MakerLab-Chat behält ML. Optionale Anschrift speichern, nach erneuter Anmeldung und in berechtigter Kontoverwaltung prüfen; im Chat darf sie nicht erscheinen. Leere Adressfelder speichern entfernt die Anschrift. [Bedienung und lokale Bilder](Konten-und-Anmeldung.md). Die Projektversion ist gemäß Nutzervorgabe 0.5.9; tatsächliches Update und Benutzerabnahme bleiben offen.

## Ergänzung 0.5.7: Admin-Passwortreset

Keine neue Migration oder zusätzliche LXC-/Mailkonfiguration erforderlich; Schema bleibt 0012. Nach Übernahme der neuen Anwendung als System-Admin unter **Einstellungen → Berechtigungen** das Recht **Passwörter anderer Konten zurücksetzen** für gewünschte Rollen prüfen. In einer schon gespeicherten Matrix bleiben fehlende neue Rechte für andere Rollen aus. System-Admins behalten ihren geschützten Zugriff; normale Admins erhalten weiterhin keinen Zugriff auf geschützte System-Admin-Konten.

Der Ablauf unter **Konten → Konto öffnen → Benutzerpasswort zurücksetzen** funktioniert ohne SMTP. Das eigene Adminpasswort bestätigt die Aktion; das neue Startpasswort wird direkt weitergegeben. Der Nutzer muss es bei der nächsten Anmeldung ersetzen. Für die spätere Abnahme ausschließlich vorgesehene Testkonten verwenden, da bestehende Sitzungen und Kontolinks tatsächlich widerrufen werden. [Bedienung und Prüfplan](Konten-und-Anmeldung.md). Keine echte Installation wurde von Codex verändert.

## Ergänzung 0.5.5: Chatverwaltung, Schema 0012

Der bestehende Updateweg führt vor dem Start der neuen Anwendung Migration **0012** aus. Bestehende Chats werden erhalten; die Migration löscht keine Verläufe. Keine zusätzlichen Dienste, Systemrechte oder Mailtests erforderlich. Nach dem Update als System-Admin unter **Einstellungen → Berechtigungen** das neue Recht **Gemeinsame Chatverläufe dauerhaft löschen** für gewünschte Teamrollen prüfen. In einer zuvor gespeicherten Matrix sind fehlende neue Rechte für andere Rollen aus; System-Admins behalten den geschützten Zugriff. Nutzer können ihren eigenen zugänglichen Verlauf ohne Teamrecht löschen.

Kontoaktion und Bestätigungsablauf nur mit dafür vorgesehenen Testkonten abnehmen: Eine bestätigte Löschung entfernt den Verlauf für beide Seiten. Nicht zum Testen echte Gesprächsdaten löschen. Vorhandene Sicherungen und das Verfahren nach einer Rücksicherung separat regeln; siehe [Chat-Bedienung und Prüfplan](Chat-und-Nachrichten.md). Reales Update/Abnahme durch den Nutzer bleibt offen.

## Neu in 0.5.2: gemeinsamer Team-Chat

Das erfolgreiche Update auf **0.5.0** ist bestätigt. Der normale Updateweg auf **0.5.2** migriert auf **0010**. Nach dem Update als System-Admin unter **Settings → Permissions** Teamzugriff und Gesprächsbeginn für die gewünschten Rollen prüfen; Hiwis bei Bedarf freischalten. Nutzer schreiben direkt an MakerLab, das berechtigte Team arbeitet gemeinsam im Verlauf. Die alte Einzelkontaktwahl ist für den Chat entfallen. [Bedienung und Prüfplan](Chat-und-Nachrichten.md) zeigen Nutzer- und Teamansicht mit Bildern.

Vorhandene Chats aus 0.5.1 werden zusammengeführt, Texte/Absender/Lesestatus und Links erhalten. Die Migration beendet alte Mailhinweise und lässt Chat-Infomails ausgeschaltet. 60 Minuten bleiben Startwert; **Settings → Chat** steuert nur optionale Mailhinweise und Team-Mailempfänger. Echte Mailtests später. Keine zusätzlichen LXC-Rechte oder Chat-Dienste nötig; vorhandene Mailtimer genügen. Reales Update auf 0.5.2 mit Nutzer- und zwei Team-Testkonten noch abnehmen.

## Neu in 0.5.0: Terminal und Anwesenheit

Für die neue Version führt das normale Update Migration **0008** aus. Ohne Terminalaktivierung bleibt der vorhandene Portalzugang nutzbar; Stationen, Karten und Besuchsverwaltung liegen im Backend unter **Settings → Stations**, beim Konto unter **Manage NFC cards** und unter **Attendance**. Neue konfigurierbare Matrixrechte bei Bedarf ausdrücklich erteilen. Das Update auf 0.5.0 wurde inzwischen als erfolgreich bestätigt; echte Mailtests bleiben verschoben.

Ein echtes Terminal verlangt einen getrennten HTTPS-/mTLS-Zugang und einen lokal vorgeschalteten Proxy. Dafür die tatsächlichen Hostnamen, CA-/Zertifikatsdateien, Ports und Terminalnetze festlegen. Nicht einfach den laufenden HTTP-Test auf Produktion umschalten. Erst nach vollständiger Konfiguration das neue Service-Skript ausführen: Es stoppt und startet die Dienste jetzt bewusst neu, damit die Loopback-Bindung tatsächlich gilt. Die [NFC-Anleitung](NFC-und-Anwesenheit.md) enthält den vollständigen Ablauf samt Beispielen und offenen Hardware-/LXC-Prüfungen.

## Welchen Abschnitt brauchst du

| Deine Situation | Nächster Schritt |
|---|---|
| Auf dem Container ist MakerLab Pass noch nicht installiert | Mit [Konsole und Container prüfen](#konsole-und-container-prüfen) beginnen |
| Der neue Produktions-LXC ist vorbereitet; IP-Adresse und DNS-Eintrag stehen fest | [Produktionsinstallation mit HTTPS](#produktionsinstallation-mit-https) verwenden: zuerst Zertifikat und Reverse Proxy, danach MakerLab Pass installieren |
| Du möchtest einen privaten Test ohne Zertifikat durchführen | Nach der gemeinsamen Vorbereitung [Homeoffice-Testinstallation mit HTTP](#homeoffice-testinstallation-mit-http) verwenden |
| Die Webseite läuft bereits und du möchtest neue Projektänderungen installieren | Direkt zu [MakerLab Pass manuell aktualisieren](#makerlab-pass-manuell-aktualisieren) gehen |
| Du möchtest Debian-Pakete aktualisieren | [Debian getrennt aktualisieren](#debian-getrennt-aktualisieren) verwenden |
| Ein Befehl bricht ab oder die Webseite erscheint nicht | Bei [Fehler erkennen und eingrenzen](#fehler-erkennen-und-eingrenzen) weiterlesen |

## Befehle in der Konsole eingeben

Gib jede Befehlszeile einzeln ein und drücke **Enter**. Warte, bis wieder die Eingabeaufforderung erscheint, bevor du den nächsten Befehl ausführst. Bei einem Fehler erst die Ursache klären und nicht mit den folgenden Installationsschritten fortfahren.

Eine Anzeige wie `root@MakerLab-Pass01:~#` gehört zur Konsole. Du tippst nur den Befehl dahinter ein, nicht die Anzeige selbst. Linux unterscheidet Groß- und Kleinschreibung: `MakerLab-Pass` und `makerlab-pass` können verschiedene Ordner sein. Die Skriptnamen ebenfalls genau übernehmen.

Beim Anmelden bleibt das Passwort unsichtbar; auch Sternchen erscheinen normalerweise nicht. Tippe es trotzdem vollständig ein und drücke Enter. Die Beispiele benötigen kein `sudo`, weil du bereits als root angemeldet bist.

## Konsole und Container prüfen

Wähle in Proxmox den MakerLab-Pass-Container und öffne dessen Konsole. Verwende hier die Container-Konsole, nicht die Shell des Proxmox-Hosts.

Prüfe den angemeldeten Benutzer:

```bash
whoami
```

Erwartet wird `root`. Prüfe anschließend das Betriebssystem:

```bash
cat /etc/os-release
```

Es muss Debian mit `VERSION_ID="13"` sein. Danach:

```bash
systemd-detect-virt --container
```

Erwartet wird `lxc`. Das Setup prüft diese Voraussetzungen später ebenfalls.

### IP Adresse finden

```bash
ip -brief -4 address
```

Suche die IPv4-Adresse an der Netzwerkschnittstelle, häufig `eth0`. Steht dort beispielsweise `192.168.10.20/24`, ist die gesuchte Adresse `192.168.10.20`; `/24` wird nicht mit übernommen. `127.0.0.1` an `lo` bezeichnet den Container selbst und ist nicht die Adresse für den Browser auf deinem PC. Die kurze IPv4-Ausgabe wird durch `-brief -4` ausgewählt. [Debian-Dokumentation zu ip](https://manpages.debian.org/trixie/iproute2/ip.8.en.html)

Merke dir deine tatsächliche Adresse. Die Beispieladresse ist keine Vorgabe für dein Netzwerk.

## Erstinstallation vorbereiten

Aktualisiere zunächst die Paketlisten:

```bash
apt-get update
```

Dadurch erfährt Debian, welche Pakete verfügbar sind. Der Befehl installiert noch keine neuen Versionen vorhandener Programme. [Debian-Dokumentation zu apt-get](https://manpages.debian.org/trixie/apt/apt-get.8.en.html)

Installiere die Werkzeuge zum Herunterladen des Projekts:

```bash
apt-get install -y git ca-certificates
```

`git` lädt den Projektstand von GitHub. `ca-certificates` stellt die Zertifikate für die HTTPS-Verbindung bereit. `-y` bestätigt die Paketinstallation automatisch; die MakerLab-Pass-Installation verlangt später eine eigene Bestätigung.

### Projekt zum ersten Mal herunterladen

Führe diesen Befehl aus, wenn der Ordner `/root/MakerLab-Pass` noch nicht vorhanden ist:

```bash
git clone https://github.com/know-how-schmiede/MakerLab-Pass.git /root/MakerLab-Pass
```

Wechsle danach in diesen Ordner:

```bash
cd /root/MakerLab-Pass
```

### Falls der Projektordner schon existiert

Führe nicht erneut `git clone` in denselben Ordner aus. Wechsle hinein und prüfe den Zustand:

```bash
cd /root/MakerLab-Pass
git status --short
```

Wenn keine Zeilen erscheinen, kannst du diesen Download-Ordner aktualisieren:

```bash
git pull --ff-only
```

Wenn `git status --short` Änderungen auflistet oder `git pull` einen Fehler meldet, halte hier an und kläre die Ursache. `--ff-only` übernimmt Aktualisierungen nur ohne Zusammenführen auseinanderentwickelter Git-Stände. [Git-Dokumentation zu pull](https://git-scm.com/docs/git-pull)

Dieser Ordner ist die Quelle für die Erstinstallation. Eine bereits laufende MakerLab-Pass-Installation wird über das eigene Updateskript aktualisiert; `git pull` allein aktualisiert deren Webdienst nicht.

## Produktionsinstallation mit HTTPS

Für einen neuen Produktions-LXC mit fertiger IP-Adresse und DNS-Eintrag empfehlen wir, **zuerst das Zertifikat und den HTTPS-Zugang einzurichten und anschließend MakerLab Pass zu installieren**. Technisch kann die Anwendung schon vorher installiert werden; der hier beschriebene Produktionsweg setzt jedoch einen vorbereiteten HTTPS-Reverse-Proxy voraus. Der MakerLab-Pass-Installer beantragt kein Zertifikat und richtet den Reverse Proxy nicht ein.

### 1. Zertifikat für den endgültigen DNS-Namen beantragen

Lege die spätere Portaladresse fest, zum Beispiel `https://makerpass.example.org`. Der Name ist ein Platzhalter und muss durch euren tatsächlichen DNS-Namen ersetzt werden. Kläre mit der zuständigen IT, ob sie das Zertifikat bereitstellt oder ob beispielsweise Let's Encrypt verwendet werden soll. MakerLab Pass muss für die Zertifikatsausstellung noch nicht laufen.

Bei Let's Encrypt hängt die Prüfung vom gewählten Verfahren ab: **HTTP-01** benötigt einen öffentlich erreichbaren Prüfpfad auf Port **80**. **DNS-01** verwendet einen öffentlichen DNS-TXT-Eintrag und kann auch eingesetzt werden, wenn der Webserver nur intern erreichbar ist. Ein vorhandener DNS-Eintrag allein ersetzt diese Prüfung nicht. [Let's Encrypt: Validierungsverfahren](https://letsencrypt.org/docs/challenge-types/)

### 2. HTTPS-Reverse-Proxy einrichten

Der Reverse Proxy nimmt die verschlüsselte Browserverbindung entgegen und leitet sie intern an MakerLab Pass weiter. Er kann für das Portal direkt im neuen LXC oder auf einem vorhandenen zentralen Proxy laufen. Kläre den Standort vor der Einrichtung; er bestimmt, wo Zertifikat und privater Schlüssel hinterlegt werden und welche interne Zieladresse verwendet wird.

- Das Zertifikat muss zum endgültigen Portalnamen passen; die Zertifikatskette muss auf den vorgesehenen PCs als vertrauenswürdig gelten. Zuständigkeit für Erneuerung und anschließendes Laden des erneuerten Zertifikats festlegen.
- HTTPS auf Port `443` einrichten. Bei einem Proxy im selben LXC lautet das spätere Backendziel normalerweise `http://127.0.0.1:8080`; bei einem zentralen Proxy ist es die tatsächlich erreichbare interne Containeradresse mit dem gewählten Backendport.
- Den internen Backendport durch Netz-/Firewallregeln auf die nötigen Zugriffe begrenzen. Der Webdienst bindet ohne aktiviertes mTLS-Terminal standardmäßig an `0.0.0.0`; der Produktionsmodus allein sperrt den direkten Zugriff auf `8080` nicht.
- Die [NGINX-Vorlage](../deployment/nginx-makerlab-pass.conf.example) dient als Ausgangspunkt für die getrennte Portal-/mTLS-Terminalkonfiguration. Alle Platzhalter und Netzregeln müssen zur tatsächlichen Umgebung passen. Für das echte mTLS-Terminal ist zusätzlich der lokale vertrauenswürdige Proxy gemäß [NFC-Anleitung](NFC-und-Anwesenheit.md) erforderlich; ein zentraler Portalproxy allein ersetzt diesen Aufbau nicht.

Prüfe vor der Anwendungsinstallation den HTTPS-Verbindungsaufbau unter dem endgültigen Namen: gültiges Zertifikat, passende Namenszuordnung und keine Zertifikatswarnung. Eine vorgeschaltete Testseite kann dafür verwendet werden. Bei bereits eingerichteter Weiterleitung kann vor dem Start von MakerLab Pass noch `502 Bad Gateway` erscheinen, weil das Backend fehlt. Das ist noch kein erfolgreicher Anwendungstest; nach der Installation muss die MakerLab-Pass-Seite erscheinen.

### 3. MakerLab Pass im Produktionsmodus installieren

Prüfe den Container wie unter [Konsole und Container prüfen](#konsole-und-container-prüfen) beschrieben und erledige die gemeinsame [Vorbereitung der Erstinstallation](#erstinstallation-vorbereiten), falls noch nicht geschehen. Arbeite danach als `root` im Projektordner `/root/MakerLab-Pass`.

Lass die Konsole nach der endgültigen HTTPS-Adresse fragen:

```bash
read -r -p "Endgültige Portaladresse (https://DNS-Name, ohne abschließenden Schrägstrich): " MAKERLAB_PRODUCTION_URL
```

Gib die vollständige Adresse mit `https://` ein, ohne Unterpfad und normalerweise ohne Portangabe. Die Variable gilt nur für diese Konsolensitzung. Zeige anschließend die Vorschau an:

```bash
bash script/setupMakerLabPass --plan --public-url "$MAKERLAB_PRODUCTION_URL"
```

Die Vorschau verändert keine Installationsziele. Prüfe Quelle, Ziel, Modus `production` und die endgültige HTTPS-Adresse. Starte danach die Installation:

```bash
bash script/setupMakerLabPass --apply --public-url "$MAKERLAB_PRODUCTION_URL"
```

**Kein `--homeoffice` ergänzen:** Ohne diese Option verwendet das Setup den Produktionsmodus. Es fragt nach Git-Branch (Vorschlag `main`), internem HTTP-Port (`8080`), Web-Workern (`2`), öffentlicher HTTPS-Adresse und automatischen GitHub-Updates (im Produktionsmodus Vorschlag `yes`). Der interne Port muss mit dem Proxyziel übereinstimmen. Wenn ihr Updates zunächst manuell freigeben möchtet, gib bei automatischen Updates ausdrücklich `no` ein.

Prüfe die abschließende Zusammenfassung und gib nur bei passenden Werten **`JA`** ein. Enter allein oder eine andere Antwort bricht vor den Paket-/Installationsänderungen ab. Nach Bestätigung installiert das Skript die Anwendung samt Datenbank und startet den Webdienst. Die eingebauten Bereitschaftsprüfungen prüfen das lokale Backend; sie ersetzen die anschließende HTTPS-Prüfung über den Proxy nicht.

### 4. Produktionszugang prüfen und ersten Admin einrichten

Die Abschlussübersicht muss `Installation abgeschlossen`, `Exit-Code: 0`, die richtige HTTPS-Adresse und einen aktiven Webdienst melden. Eine Abbruchmeldung ist keine erfolgreiche Installation. Prüfe anschließend den lokalen Status:

```bash
bash /opt/makerlab-pass/current/script/statusMakerLabPass
```

Öffne die endgültige HTTPS-Adresse im Browser eines vorgesehenen Nutzer-PCs. Erwartet werden die MakerLab-Pass-Seite mit installierter Version und ein gültiges Zertifikat ohne Browserwarnung. Richte danach den [ersten Admin](#nach-der-installation-ersten-admin-einrichten) ein und prüfe seine Anmeldung über dieselbe HTTPS-Adresse unter `/login`. Erst nach diesen Prüfungen den Produktivbetrieb freigeben. Überspringe den folgenden Homeoffice-Abschnitt.

Für die tatsächliche Umgebung noch festzuhalten: endgültiger Portalname, Zertifikatsanbieter, Proxy-Standort, interne Weiterleitung, Erneuerungsverfahren und Ergebnisse der HTTPS-/Anmeldeprüfung. Der Nutzer hat den neuen Produktions-LXC sowie die fertige IP-/DNS-Einrichtung bestätigt; die konkreten Werte, Zertifikat, Proxy und erfolgreiche Produktivinstallation sind noch nicht nachgewiesen. Bestehende HTTP-Testinstallationen werden durch diese Anleitung nicht automatisch umgestellt.

## Homeoffice-Testinstallation mit HTTP

Dieser Abschnitt gilt für einen privaten Test ohne Zertifikat. Neue Installationen verwenden standardmäßig **HTTP-Port 80**, also `http://CONTAINER-IP`. Das Setup richtet dafür eine begrenzte Bindeberechtigung im Webdienst ein; die Anwendung läuft weiterhin als eigener Dienstbenutzer. Bereits gespeicherte Installationsports werden nicht automatisch verändert. Für den Produktivbetrieb verwende stattdessen [Produktionsinstallation mit HTTPS](#produktionsinstallation-mit-https).

Lass die Konsole nach der tatsächlichen Container-IP fragen:

```bash
read -r -p "IPv4-Adresse des Containers: " MAKERLAB_TEST_IP
```

Tippe nur die vorher ermittelte Adresse ein, ohne `http://`, Port oder `/24`, und drücke Enter. `MAKERLAB_TEST_IP` merkt sie sich für diese Konsolensitzung. Nach einer neuen Anmeldung musst du diese Abfrage vor den folgenden Befehlen erneut ausführen.

### Vorschau ohne Installation

```bash
bash script/setupMakerLabPass --plan --homeoffice --public-url "http://${MAKERLAB_TEST_IP}"
```

Die Vorschau verändert keine Installationsziele. Sie zeigt Quelle, Ziel und Betriebsmodus. Die spätere Installation verwendet `/opt/makerlab-pass`, `/etc/makerlab-pass` und `/var/lib/makerlab-pass`. Die vollständige Prüfung des Systems erfolgt erst beim Installationslauf.

### Installation ausführen

```bash
bash script/setupMakerLabPass --apply --homeoffice --public-url "http://${MAKERLAB_TEST_IP}"
```

Die Optionen bedeuten: `--apply` startet die echte Installation nach Bestätigung; `--homeoffice` wählt den lokalen HTTP-Testbetrieb; `--public-url` setzt die Adresse, unter der du die Seite aufrufst.

Das Skript stellt folgende Fragen. Für den ersten Test kannst du die Vorschläge jeweils mit Enter übernehmen:

| Frage | Vorschlag | Bedeutung |
|---|---|---|
| Git-Branch | `main` | Entwicklungsstand, der installiert wird |
| HTTP-Port | `80` | Standard für HTTP; in der Browseradresse keine Portangabe nötig |
| Web-Worker | `2` | Anzahl der Prozesse, die Webanfragen bearbeiten |
| Interne Testadresse | `http://` und die Adresse aus deiner Eingabe, ohne Portangabe | Noch einmal auf die richtige Container-IP prüfen |
| Automatisches GitHub-Update | `no` | Updates zunächst gezielt von Hand starten |
| Mit diesen Werten installieren | `nein` | Nur mit ausdrücklich eingegebenem `JA` installieren |

Bei der letzten Frage **`JA` in Großbuchstaben eingeben**. Enter allein oder eine andere Antwort bricht den Installationsvorgang vor Paket-/Installationsänderungen ab. Bereits ausgeführte Vorbereitungen wie das Herunterladen des Projekts bleiben bestehen.

Nach `JA` installiert das Skript die benötigten Pakete und die Anwendung, legt den Dienstbenutzer an, richtet die Datenbank ein und startet den Webdienst. Warte bis zur abschließenden Übersicht. Während dieses Laufs kein zweites Setup und kein Update starten.

### Erfolg erkennen und Webseite öffnen

Die Übersicht muss `Installation abgeschlossen`, `Exit-Code: 0` und einen aktiven Webdienst melden. Bei einer Abbruchmeldung ist keine erfolgreiche Installation erfolgt, auch wenn dabei `Exit-Code: 0` steht.

Die Adresse kannst du dir erneut anzeigen lassen:

```bash
printf 'http://%s\n' "$MAKERLAB_TEST_IP"
```

Öffne diese Adresse im Browser deines PCs im selben erreichbaren Netzwerk. Sie gehört in die Adresszeile des Browsers, nicht als Befehl in die Proxmox-Konsole. Die öffentliche Startseite zeigt standardmäßig **Your start in the MakerLab.**, den Registrierungsbutton und die installierte Version im Footer; die temporäre Sprachwahl ist ab 0.6.17 im Kopf verfügbar. Den technischen Bereitschaftsstatus über das Statusskript beziehungsweise /health/ready prüfen. Der bestätigte erste Serverstand war 0.1.0; inzwischen ist auch der erfolgreiche Updateweg auf 0.1.2 mit passender Revision und Bereitschaft belegt. Ab dem tatsächlich eingespielten 0.2.0 ist der Web-Login unter `/login` vorhanden; erste Adminanlage und Mailkonfiguration sind in [Konten und Anmeldung](Konten-und-Anmeldung.md) beschrieben.

Port `80` wird in der Browseradresse weggelassen. Wenn du ausdrücklich einen anderen Port wie `8080` wählst, muss dieser als `:8080` in der Testadresse und den Diagnosebefehlen stehen. Eine ausdrücklich angegebene URL mit abweichendem Port schlägt diesen Port auch im Installationsdialog vor. Der Homeoffice-Modus verwendet HTTP innerhalb des privaten Netzes. Den Weg für einen neuen Produktions-LXC beschreibt [Produktionsinstallation mit HTTPS](#produktionsinstallation-mit-https); weitere Betriebsdetails stehen im [Betriebsleitfaden](Betrieb.md).

## Nach der Installation: ersten Admin einrichten

**Die erfolgreiche Installation legt noch kein Web-Administratorkonto an. Dieser Schritt gehört zur Ersteinrichtung, bevor du das Backend verwendest.** Ein bereits vorhandener System-Admin bleibt bei normalen Updates erhalten; dann kein zweites Bootstrap-Konto anlegen.

Bleibe in der Proxmox-Konsole des Servercontainers als `root` und führe aus:

```bash
runuser -u makerlab-pass -- env MAKERLAB_PASS_CONFIG=/etc/makerlab-pass/config.toml /opt/makerlab-pass/current/.venv/bin/python /opt/makerlab-pass/current/tools/runtime.py create-admin
```

Der Befehl startet die interaktive Adminanlage unter dem Anwendungsbenutzer. Gib Vorname, Nachname, E-Mail und ein mindestens zwölf Zeichen langes Passwort ein. Das Passwort wird zweimal verdeckt abgefragt; beim Tippen erscheinen keine Zeichen. Es gibt kein mitgeliefertes Standardpasswort. Nutze eine tatsächlich erreichbare eigene E-Mail-Adresse, damit später die SMTP-Testmail ankommt.

Nach der Erfolgsmeldung im Browser deines PCs die installierte Serveradresse mit `/login` öffnen, zum Beispiel `http://DEINE-CONTAINER-IP/login`. **DEINE-CONTAINER-IP** durch die wirkliche Adresse ersetzen. Mit der gerade eingegebenen E-Mail und dem Passwort anmelden. Die Proxmox-/Linux-Zugangsdaten sind davon unabhängig.

Anschließend diese Ersteinrichtung im Backend durchführen:

1. **Settings → General:** erlaubte Registrierungsdomains sowie Organisationen und Studiengänge prüfen. Die anfängliche erlaubte Domain ist `hs-pforzheim.de`.
2. **Settings → Permissions:** Rollenrechte prüfen. Bei einem Update bleiben neue konfigurierbare Rechte in einer bereits gespeicherten Matrix zunächst aus; der System-Admin erteilt sie ausdrücklich.
3. **Settings → Email:** SMTP-Host, Port, Transport, erlaubten Absender und gegebenenfalls Zugangsdaten speichern. **Send test email** sendet an deine bestätigte Adminadresse. Nach dem nächsten Versandlauf die Seite neu laden, Teststatus und Posteingang prüfen, dann **Enable delivery** wählen. Zugangsdaten nur hier im eigenen Backend eingeben.
4. Bei Bedarf Erinnerungsregeln aktivieren sowie **Settings → Certificates** und **Activities** fachlich einrichten. Die [Bedienungsanleitung für E-Mail und Zertifikate](E-Mail-und-Zertifikate.md) beschreibt die Schritte und die noch offenen LXC-Prüfungen.

Konten lassen sich auch mit **Create without email** anlegen, solange SMTP noch nicht eingerichtet ist. Selbstregistrierung und Kontomails benötigen dagegen einen aktivierten Mailtransport. Die [Kontenanleitung](Konten-und-Anmeldung.md) erläutert die getrennte Freischaltung und den verpflichtenden Wechsel eines administrativen Startpassworts.

### Dokumentierter Teststand im Homeoffice

Die folgende frühere Nutzeraufnahme vom 2. Dezember 2026 zeigt die im Browser erreichbare Startseite in Version 0.1.0. Sie meldet **„Setup needs attention“**. Danach hat der Nutzer die erfolgreiche Installation bestätigt. Die Aufnahme bleibt als damaliger Zwischenstand erhalten; neue Diagnoseausgaben wurden nicht übermittelt.

![Homeoffice-Test der LXC-Installation mit sichtbarer Meldung Setup needs attention](screenshots/lxc-homeoffice-0.1.0-bereitschaft-offen.png)

Falls diese Meldung erneut erscheint, mit [Dienst und letzte Meldungen anzeigen](#dienst-und-letzte-meldungen-anzeigen) fortfahren und vor einem Update die Bereitschaft klären. Der Screenshot allein belegt keine konkrete Fehlerursache oder Behebung. Update, Datenerhalt und Neustart bleiben gesonderte Nachtests.

## MakerLab Pass manuell aktualisieren

Dieser Abschnitt setzt eine erfolgreich abgeschlossene Installation voraus. Führe für ein Update nicht nochmals `setupMakerLabPass --apply` aus. Das Updateskript kennt die gespeicherten Installationswerte und benötigt weder die IP-Variable noch einen Wechsel in den Download-Ordner.

**Einmalige Ausnahme für den Wechsel aus 0.1.0/0.1.1:** Das dort installierte Updateskript enthält den unten beschriebenen [REVISION-Rechtefehler](#revisionsdatei-ist-für-den-webdienst-nicht-lesbar). Die laufende Installation zuerst gezielt reparieren und prüfen. Sobald der korrigierte Stand ab 0.1.2 auf GitHub verfügbar ist, im sauberen Download-Ordner `/root/MakerLab-Pass` mit `git pull --ff-only` aktualisieren und die dortige Version prüfen. Dieses erste Update mit `bash /root/MakerLab-Pass/script/upDateMakerLabPassService` ausführen. Dadurch läuft bereits das korrigierte Updateskript. Der alte installierte Updater lädt seine Funktionen vor dem Versionswechsel und würde sonst auch beim ersten Update auf 0.1.2 erneut eine unlesbare Revisionsdatei anlegen. Nach dem erfolgreichen Wechsel kann der normale installierte Updatebefehl unten verwendet werden. Lokale Vorbereitungen sind noch keine Veröffentlichung auf GitHub.

### Vor dem Update

Melde dich als root in der Container-Konsole an und prüfe den aktuellen Zustand:

```bash
bash /opt/makerlab-pass/current/script/statusMakerLabPass
```

Erwartet werden Version, `Status geprueft`, `Exit-Code: 0` und ein aktiver Webdienst. Bei einem bestehenden Fehler zuerst die Diagnose durchführen. Für einen Update-Test ein Zeitfenster wählen, in dem eine kurze Unterbrechung der Webseite möglich ist. Eine aktuelle, geprüfte Containersicherung außerhalb des Containers ergänzt die lokale Sicherung des Updateskripts; den vorgesehenen Sicherungsweg mit der Proxmox-Administration abstimmen.

Prüfe den freien Speicherplatz:

```bash
df -h /opt /var/lib /var/backups
```

Die Spalte `Avail` beziehungsweise `Verf.` zeigt freien Platz. Alte und neue Releases sowie Sicherungen bleiben erhalten. Bei knappem oder vollem Speicher erst Platzbedarf und Aufbewahrung klären; die Anleitung löscht keine vorhandenen Daten.

### Update starten

**Dieser Befehl startet das Update sofort und fragt nicht noch einmal nach:**

```bash
bash /opt/makerlab-pass/current/script/upDateMakerLabPassService
```

Das Skript lädt den neuen Stand des gespeicherten GitHub-Branches, baut ein neues Release und installiert dessen Abhängigkeiten. Bei einem tatsächlich neuen Stand hält es anschließend die Anwendung an, sichert Daten und Konfiguration, führt Migrationen aus und startet den Webdienst wieder. Es prüft, ob der erwartete Git-Stand antwortet. Das Updateskript hat keinen Vorschauparameter `--plan`.

Wenn kein neuer Stand vorhanden ist, meldet es `Bereits aktuell und bereit`; der Dienst bleibt unverändert. Bei einem erfolgreichen neuen Stand erscheint `Update erfolgreich`. In beiden Fällen muss die Abschlussübersicht `Exit-Code: 0` zeigen. Ein neuer Git-Stand kann auch nur Dokumentationsänderungen enthalten; die Projektversionsnummer muss sich dabei nicht ändern.

### Nach dem Update

Für Version **0.5.2** muss die Runtime-Prüfung Schema **0010** melden. Der normale Updater übernimmt die Abhängigkeiten und Migrationen; nicht nur einzelne Python-Dateien austauschen. Nur beim ersten Wechsel aus einem älteren Stand ohne eingerichtete Hintergrunddienste anschließend einmal die Dienstkonfiguration mit dem neu installierten Skript übernehmen; von 0.5.0 auf 0.5.2 ist für Chat kein zusätzlicher Serviceschritt nötig:

```bash
bash /opt/makerlab-pass/current/script/setupMakerLabPassService
```

Dieser Schritt ist nötig, weil der ältere Updater seine bisherigen Startfunktionen vor dem Versionswechsel geladen hat und die Hintergrundtimer noch deaktiviert lassen kann. Das neue Service-Skript schreibt die Units und aktiviert Mail-/Erinnerungstimer nach Webbereitschaft. Bei einer frischen Installation mit 0.4.0 geschieht das bereits im Setup. Es werden keine neuen Proxmox-Sonderrechte benötigt.

Der Nutzer verschiebt den echten Mailtest ausdrücklich auf später. SMTP-Versand und Erinnerungsregeln bis dahin deaktiviert lassen; die übrigen Funktionen können unabhängig davon genutzt werden. Voraussetzungen für den späteren Mailtest stehen unter [LXC-Vorbereitung](E-Mail-und-Zertifikate.md#lxc-vorbereitung-und-verschobener-mailtest).

```bash
bash /opt/makerlab-pass/current/script/statusMakerLabPass
```

Öffne die Webseite erneut und lade sie neu. Prüfe Version, Bereitschaft und die Funktionen, die mit dem Update geändert wurden. Halte Datum, Version, Ergebnis und gegebenenfalls den angezeigten Sicherungspfad fest. Ein unveränderter Updatelauf ersetzt nicht den Test einer tatsächlich neuen Version mit vorhandenen Daten.

Der Ordner `/root/MakerLab-Pass` muss für diesen Updateweg nicht mit `git pull` aktualisiert werden. Die laufende Anwendung und ihr eigenes Repository liegen unter `/opt/makerlab-pass`; diese Verzeichnisse nicht von Hand auf einen anderen Git-Stand zurücksetzen.

## Automatische Updates einordnen

Im Homeoffice-Setup ist `no` voreingestellt. Prüfen kannst du den Update-Timer so:

```bash
systemctl is-enabled makerlab-pass-update.timer
systemctl list-timers --all makerlab-pass-update.timer --no-pager
```

`disabled` bedeutet, dass der Timer nicht für den automatischen Start eingerichtet ist; bei dieser Abfrage ist ein von null abweichender Rückgabewert dann erwartbar. Der Timer ist ein Zeitplan für den Aufruf des Updateskripts. [Debian-Dokumentation zu systemctl](https://manpages.debian.org/trixie/systemd/systemctl.1.en.html)

Lass automatische Updates für die ersten Tests ausgeschaltet. Wenn sie später gewünscht sind, den gespeicherten Wert `AUTO_UPDATE` und die Dienste gemeinsam nach dem [Betriebsleitfaden](Betrieb.md#dateiaufbau-und-dienste) konfigurieren. Ein bloßes manuelles Einschalten des Timers ändert die gespeicherte Setup-Einstellung nicht. Davon unabhängig aktiviert die Servicekonfiguration ab 0.4.0 beide Mail-/Erinnerungstimer; ob tatsächlich versendet oder geplant wird, entscheidet die jeweilige Backendkonfiguration.

## Debian getrennt aktualisieren

Das MakerLab-Pass-Updateskript aktualisiert die Anwendung. Debian-Pakete werden im Container separat gepflegt. Führe deren Aktualisierung in einem eigenen Wartungsschritt aus:

```bash
apt-get update
apt-get upgrade
```

`upgrade` zeigt die vorgesehenen Paketaktualisierungen und fragt vor deren Installation nach. Lies die Übersicht und bestätige mit der angebotenen Antwort. Dieser Befehl aktualisiert vorhandene Pakete, wechselt aber nicht automatisch auf eine neue Debian-Hauptversion. [Debian-Dokumentation zu apt-get](https://manpages.debian.org/trixie/apt/apt-get.8.en.html)

Bei Rückfragen zu geänderten Konfigurationsdateien die angezeigte Änderung prüfen und bei Unklarheit Unterstützung holen. Danach den MakerLab-Pass-Status und die Webseite erneut prüfen. Aktualisierungen des Proxmox-Hosts gehören in dessen eigene Administration.

## Fehler erkennen und eingrenzen

### Dienst und letzte Meldungen anzeigen

Nach einer vorhandenen Installation:

```bash
systemctl status makerlab-pass.service --no-pager
journalctl -u makerlab-pass.service -n 80 --no-pager
```

`status` zeigt den Dienstzustand, `journalctl` die letzten 80 Protokollzeilen. `--no-pager` verhindert eine zusätzliche Blätteransicht. [systemctl-Dokumentation](https://manpages.debian.org/trixie/systemd/systemctl.1.en.html), [journalctl-Dokumentation](https://www.freedesktop.org/software/systemd/man/latest/journalctl)

Prüfe zusätzlich die Antwort direkt innerhalb des Containers:

```bash
curl --fail http://127.0.0.1:8080/health/ready
```

Bei Erfolg erscheint eine längere Git-Kennung. Sie bezeichnet den laufenden Projektstand. Dieser Test prüft die lokale Anwendung; er beweist noch nicht, dass die Netzwerkverbindung vom PC zum Container funktioniert.

| Meldung oder Beobachtung | Bedeutung und nächster Schritt |
|---|---|
| `command not found` | Schreibweise prüfen; `ip address` oder `ip -brief -4 address` sind gültig. Für ein fehlendes `git` zuerst den Paketinstallationsschritt ausführen. |
| `destination path ... already exists` | Der Download-Ordner existiert schon. Den Abschnitt für vorhandene Projektordner verwenden. |
| `Setup-Checkout und GitHub-Branch unterscheiden sich` | Im Download-Ordner den Git-Zustand prüfen und bei sauberem Stand `git pull --ff-only` ausführen. Danach Setup erneut aufrufen, sofern noch keine Installation besteht. |
| `Installationspfade existieren` oder `Dienstkonto existiert bereits` | Es gibt eine Installation oder Reste eines früheren Versuchs. Bei erfolgreicher Installation den Updateweg verwenden; bei einem fehlgeschlagenen Teillauf die konkreten Meldungen prüfen lassen. |
| `Temporary failure resolving ...` oder GitHub nicht erreichbar | Netzwerk und DNS des Containers in Proxmox prüfen. Den fehlgeschlagenen Schritt erst nach Behebung fortsetzen. |
| `Eine andere Wartung laeuft bereits` | Ein anderer Setup-/Updatelauf hält die Wartungssperre. Dessen Abschluss prüfen; keine parallelen Wartungen erzwingen. |
| `Bereits aktuell und bereit` | Kein Fehler: Der gespeicherte GitHub-Stand ist bereits installiert und antwortet. |
| `Release-Verzeichnis existiert bereits` | Ein Release liegt schon am Ziel, möglicherweise aus einem abgebrochenen Versuch. Ursache prüfen lassen, statt den Ordner ungeprüft zu löschen. |
| Lokal antwortet `curl`, am PC erscheint aber keine Webseite | Tatsächliche Container-IP, Port, Netzwerkverbindung und Proxmox-/Container-Firewall für TCP 8080 prüfen. |
| `curl` meldet HTTP 503 oder keine Verbindung | Die Anwendung ist nicht bereit oder nicht erreichbar. Dienststatus und Journal prüfen. |
| `No space left on device` | Speicherplatz ist erschöpft. Platzbedarf und Sicherungsaufbewahrung gezielt klären. |

### Revisionsdatei ist für den Webdienst nicht lesbar

Der Nutzerbefund vom 2. Dezember 2026 zeigt eine erfolgreiche Datenbankprüfung mit Schema `0001`, einen aktiven Webdienst und einen Statusfehler mit Exit-Code 22. Gleichzeitig meldet `stat` für `/opt/makerlab-pass/current/REVISION` den Zustand `640 root:root`. Der Dienst läuft als `makerlab-pass` und kann diese Datei damit nicht lesen. Die Webseite zeigt deshalb „Setup needs attention“.

Ursache ist ein Fehler der Installations-/Updateskripte aus 0.1.0/0.1.1: Sie erstellen `REVISION` nach der allgemeinen Freigabe der Release-Dateien unter umask `027`. Stand 0.1.2 setzt direkt nach dem Schreiben ausdrücklich Modus `0644`; Veröffentlichung und erfolgreicher Versionswechsel im Nutzer-LXC sind inzwischen bestätigt. Die Revisionskennung enthält keine Zugangsdaten. Konfigurationsdateien, Datenbank und Sicherungen behalten ihre bisherigen Schutzrechte.

Bei genau diesem Befund als root in der **Server-Konsole** die eine Datei korrigieren und den Status erneut prüfen:

```bash
chmod 0644 /opt/makerlab-pass/current/REVISION
bash /opt/makerlab-pass/current/script/statusMakerLabPass
```

Der Webdienst liest die Datei bei jeder Bereitschaftsanfrage neu; dafür ist kein Dienstneustart erforderlich. Bei Erfolg soll die Statusübersicht `Status geprueft`, Exit-Code 0 und die laufende Git-Revisionskennung zeigen. Danach die Webseite neu laden; erwartet wird „Application ready“. Die gezielte Rechtekorrektur ändert weder die installierte Version noch den Datenbestand und aktualisiert auch das alte Updateskript nicht. Der Nutzer hat diese Reparatur anschließend bestätigt: Status-Exit-Code 0, aktiver Dienst, Antwortrevision 5a1ee6fb00074d0cd20a07bacfaaa640f5803ad2 und eine Aufnahme mit „Application ready“. Die installierte Serverversion bleibt 0.1.0; dies ist eine Rechtekorrektur und noch kein Anwendungsupdate.

### Falls ein Update fehlschlägt

Ein Fehler beim Herunterladen oder Bauen vor dem Dienststopp lässt die bisherige Anwendung normalerweise weiterlaufen. Bei einem Fehler ab dem Anhalten lässt das Updateskript die Anwendung gestoppt und meldet das ausdrücklich. Dann keinen Neustart als Ersatz für die Wiederherstellung erzwingen.

Notiere die Fehlermeldung, den Exit-Code und den angezeigten Sicherungspfad. Nicht jede angelegte Sicherung ist schon vollständig; die Übersicht kennzeichnet ihren Zustand. Eine vollständige Updatesicherung enthält `state.tar.gz`, `units/`, `revision.txt` und `release.txt`. Sie liegt unter `/var/backups/makerlab-pass/` im Container und ersetzt keine außerhalb gespeicherte Sicherung.

Die Wiederherstellung muss Daten, Konfiguration und Programmstand gemeinsam berücksichtigen. Verwende dafür mit Unterstützung die [Wiederherstellungsanleitung im Betriebsleitfaden](Betrieb.md#wiederherstellung-nach-fehlgeschlagenem-update). Die praktische Wiederherstellungsabnahme im LXC steht noch aus. Ein bloßes `git reset`, das erneute Erstsetup oder das Löschen der Datenbank ist kein dokumentierter Wiederherstellungsweg.

## Wichtige Ordner verstehen

| Ort | Inhalt |
|---|---|
| `/root/MakerLab-Pass` | Heruntergeladenes Projekt für die Erstinstallation und zum Lesen der Dokumentation |
| `/opt/makerlab-pass/current` | Verweis auf den aktuell ausgewählten Programmstand |
| `/opt/makerlab-pass/releases` | Einzelne installierte Programmstände einschließlich ihrer Python-Umgebung |
| `/opt/makerlab-pass/repository` | Vom Updateskript verwendetes Git-Repository |
| `/etc/makerlab-pass` | Lokale Konfiguration einschließlich geschützter Einstellungen |
| `/var/lib/makerlab-pass` | Datenbank und weitere Anwendungsdaten |
| `/var/backups/makerlab-pass` | Lokale Sicherungen des Updateskripts |

Für Unterstützung die Abschlussübersicht und die betreffenden Fehlermeldungen bereitstellen. Konfigurationsdateien und Sicherungen können Geheimnisse oder später personenbezogene Daten enthalten und sollten nicht öffentlich geteilt werden.

## Hinweise zu früheren Funktionsständen

Die folgenden Abschnitte dokumentieren frühere Versionsschritte; für 0.4.0 gelten zusätzlich die neue SMTP-/Zertifikatsanleitung und Migration 0007.

## Persönliche Startseite in 0.3.4

Nach dem Update und der Anmeldung steht oben neben **Sign out**, welches Konto angemeldet ist. Unter den drei Kontokacheln erscheint **Available training**: Einweisung starten, fortsetzen oder wiederholen; gültige Abschlüsse zeigen **✓ OK** und Ablaufdatum. Der MakerLab-Pass-Link führt zurück zu dieser Übersicht. Ohne Anmeldung bleibt die öffentliche Homepage bestehen. Die Ergänzung benötigt keine neue Datenbankmigration.

## Abschlussanzeige und Homepage-Footer in 0.3.3

Der Akkus-Upload und ein Studenten-Leselauf sind inzwischen vom Nutzer bestätigt; die Serverversion 0.3.2 ist lesend geprüft. Nach dem normalen Update auf 0.3.3 steht die Version auch unten auf der Homepage. Unter **My Training** erhält eine bereits vollständig erledigte, noch gültige Einweisung ein grünes **✓ OK**. Wenn eine persönliche Einweisung noch aussteht, bleibt die Anzeige auf **Online part completed**. Abgelaufene und widerrufene Nachweise erhalten kein grünes OK. Für diese Ergänzung ist keine zusätzliche Datenbankmigration nötig.

## Uploadkorrektur in 0.3.2

Wenn ein PDF-Upload in 0.3.1 trotz kleinerer Datei mit „Verbindung zurückgesetzt“ abbricht, kann die korrigierte Multipart-Grenze aus 0.3.2 benötigt werden. Die Akkus-PDF wurde damit lokal erfolgreich hochgeladen und in 33 Seiten umgewandelt. Es ist keine neue Datenbankmigration und keine Änderung der erlaubten PDF-Größe notwendig. Zuvor angelegte Entwürfe können weiterverwendet werden. Inzwischen ist Serverversion 0.3.2 lesend bestätigt; der Nutzer bestätigt den erfolgreichen Akkus-Upload.

## PDF-Leseablauf in 0.3.1

Der neue Stand ist lokal vorbereitet. Nach Veröffentlichung führt der normale Updateweg Migration **0006** aus und installiert die PDF-Renderer-Abhängigkeit aus der Hash-Lockdatei. Bisherige Veröffentlichungen und Nachweise bleiben erhalten. Neue Einweisungen werden per PDF angelegt; am Schluss bestätigen Teilnehmende mit Namen und Haken. Persönliche Einweisung und Quiz bleiben optional je Version. Die [Bedienung mit Bildern](Einweisungen.md) erklärt den vereinfachten Ablauf.

Falls ein vorgeschalteter Proxy Uploads begrenzt, für die geschützte PDF-Route 20 MiB zuzüglich Formularrahmen zulassen. PDF und erzeugte Seiten sind in der normalen Datenbanksicherung enthalten. Nach dem Update ein eigenes PDF zunächst als Entwurf hochladen, Vorschau/Zoom prüfen und mit einem Testkonto die Bestätigung sowie gegebenenfalls offene Praxis testen. Keine erneute Rollenfreigabe erforderlich, sofern das bestehende Modulverwaltungs-/Praxisrecht bereits erteilt ist.

## Einweisungen in 0.3.0

Version 0.3.0 ist lokal vorbereitet; die folgenden Funktionen stehen nach Veröffentlichung und dem unten beschriebenen Serverupdate bereit. Das Update installiert die Hash-Lockabhängigkeiten und führt Migration **0005** aus. Die Datenbanksicherung enthält auch die neu gespeicherten PDF-/Bild-Unterlagen. Es werden keine fachlichen Module automatisch angelegt.

Nach dem Update als System-Admin **Settings → Permissions** prüfen: Neue konfigurierbare Rechte bleiben in einer schon gespeicherten Matrix zunächst aus, etwa **Change defaults for new training versions** oder zusätzliche Team-Bestätigungen. Die bisher vorbereiteten Modul-/Zuweisungs-/Praxisrechte sind jetzt wirksam. Anschließend unter **Settings → Training defaults** Startwerte setzen und unter **My Training → Manage modules** eigene Entwürfe erstellen. Teilnehmende dürfen veröffentlichte Module selbst starten. Die [Einweisungsanleitung](Einweisungen.md) erklärt Upload, Veröffentlichung und Abschluss. Vor fachlicher Nutzung die Inhalte und Bedingungen prüfen und mit Testkonten abnehmen.

## Neue Rechtematrix in 0.2.4

Die Rollenauswahl in 0.2.3 ist inzwischen vom Nutzer bestätigt. Version 0.2.4 ist lokal vorbereitet und noch nicht auf den Server eingespielt. Nach Veröffentlichung und dem unten beschriebenen Update als System-Admin **Settings → Permissions** öffnen. Rollen stehen in Spalten, Rechte in Zeilen. Checkbox ändern und **Save permissions** wählen; gespeicherte Änderungen wirken ab dem nächsten Seitenaufruf. Geschützte Zellen sind fest. Einweisungsrechte sind vorbereitet, das Einweisungsmodul folgt später.

Das Datenbankschema bleibt 0004. Die gespeicherte Matrix liegt in der normalen Anwendungsdatenbank und muss mit dieser gesichert werden. Für die spätere Abnahme Speichern/Neuladen sowie Erteilen und Entziehen eines Rechts mit einem Testkonto gemäß [Konten-Prüfplan](Konten-und-Anmeldung.md#prüfplan-und-tatsächlicher-stand) prüfen.
