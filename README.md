![MakerLab Pass — Safety training, certificates, and NFC check-in for makerspaces.](images/MakerLab%20Pass%20%E2%80%93%20NFC%20f%C3%BCr%20Makerspaces-2.png)

# MakerLab Pass

Safety training, certificates, and NFC check-in for makerspaces.

**Version: 0.1.2** · **Status: server installation confirmed by the user; separate kiosk setup implemented, LXC kiosk acceptance pending**

MakerLab Pass is being built as a participant portal and NFC status station for a university makerspace. Version 0.1.1 added setup for a separate kiosk test container. Version 0.1.2 fixes release-revision read permissions in first installation and updates. The user has confirmed a successful live server update from 0.1.0 to 0.1.2, including the expected revision and readiness; the separate kiosk setup remains at 0.1.1. Registration, web sign-in, training, certificates, chat and attendance are planned features.

## First installation in a homeoffice LXC

For step-by-step explanations in German, use the [installation and update guide for Linux beginners](docu/Installation-und-Updates.md).

In the Proxmox console of a fresh Debian 13 container, as root:

```bash
apt-get update
apt-get install -y git ca-certificates
git clone https://github.com/know-how-schmiede/MakerLab-Pass.git /root/MakerLab-Pass
cd /root/MakerLab-Pass
bash script/setupMakerLabPass --apply --homeoffice --public-url http://CONTAINER-IP:8080
```

Replace `CONTAINER-IP` with the container's private IPv4 address. Accept or change the prompts, then enter `JA` to install. The installer creates a dedicated service account, installs locked dependencies, migrates the database, starts the web service and checks the homepage. Open the printed address in a browser on your PC; the Proxmox console itself does not display a graphical webpage. Automatic application updates default to off in homeoffice mode. This mode serves the initial status page over private HTTP; production mode requires an HTTPS reverse proxy. See [installation and operations](docu/Betrieb.md) for checks and diagnostics.

## Planned features

- Self-registration with allowed email domains, email verification and staff approval.
- Participant profiles, faculties, study programmes and role-based administration.
- Versioned training modules with reading confirmation, quizzes, practical instruction and expiry dates.
- PDF certificate upload, review, recognition and deletion with dependent permission updates.
- Personal and administrative views of expiring training records.
- Automatic expiry reminder emails with configurable lead times, renewal links, a persistent outbox and bounded retries. SMTP and reminder rules will be configurable in the backend.
- Internal chat between participants and staff/admins, with conversation history, unread counts and explicit read receipts. Messages left unread beyond a backend-configured delay will trigger a bundled email with a direct conversation link, in either direction. Suggested delay: 60 minutes.
- NFC tags linked to participants and a terminal at the door: MakerLab Pass logo while idle, certificate/training status after a scan, and optional staff login for user search, certificate viewing and certificate confirmation only. Full administration uses a separate link from a workplace PC.
- Terminal device authentication is specified to require a dedicated client certificate per station using mTLS. A fixed IP is optional for additional network rules and cannot replace the certificate.
- Student attendance check-in and check-out with arrival/departure times per visit, occupancy and usage reports, and restricted attendance records for a possible insurance case. Missing check-outs and authorised corrections must remain traceable; access and retention rules are to be agreed with the university.
- Audit logging of system actions, including user creation and deletion, password resets, role changes, training management and certificate uploads and deletions.
- English as the default interface language, with German planned as the first additional language.

An optional later extension is a student-only dashboard with voluntary presence display, a monthly attendance challenge and cumulative attendance levels such as Rookie through Senior Maker. Staff hours are excluded. Public visibility would use separate profile opt-ins and a first name or alias. Rank names, thresholds and a target release remain undecided; attendance levels grant no training or equipment permissions. See the [roadmap](docu/Roadmap.md) for the proposal.

The pilot will cover one station, a small test group, general safety training, FDM 3D printing and CO₂ laser training. The terminal provides public status display and a restricted staff dashboard; the server must enforce this restriction even for admin accounts using the terminal. Door opening and all decisions about building and room access remain exclusively with the university and are outside the project scope, including future extensions. Technical enablement of machine use may be considered later, subject to separate agreement with the university.

## Documentation

The detailed project documents are maintained in German.

| Document | Contents |
|---|---|
| [Project specification](docu/MakerLab-Pass_Projektdokumentation.md) | Scope, roles, training, certificates, internal chat, email notifications, NFC check-in and pilot acceptance criteria |
| [Roadmap](docu/Roadmap.md) | Planned milestones, dependencies and optional extensions |
| [Codex work instructions](docu/Arbeitsanweisung-Codex.md) | Implementation sequence, confirmed requirements, open decisions and acceptance checks for LXC, attendance, dashboard and levels |
| [Timeline](docu/Timeline.md) | Recorded changes, with the newest entries first |
| [Database design](docu/Datenbank.md) | Proposed schema, relationships, constraints and audit events |
| [Installation and operations](docu/Betrieb.md) | Debian 13 LXC, suggested resources and defaults, workers, install/update scripts and recovery |
| [Installation and updates for beginners](docu/Installation-und-Updates.md) | German walkthrough for the Proxmox console, first setup, manual updates, Debian maintenance and troubleshooting |
| [Kiosk test terminal](docu/Kiosk-Testterminal.md) | Separate Debian LXC with Chromium, Openbox, an always-on virtual screen and Windows Remote Desktop; setup and acceptance checks |
| [Design guide and screenshots](docu/Design-Guide.md) | MakerLab-inspired visual rules, three desktop screens and a mobile example |
| [Project version](version.py) | Central version source, currently `0.1.2` |
| [License](LICENSE) | MIT license |

## Proposed technology

Flask and SQLAlchemy, SQLite with database migrations for the pilot, a responsive web interface and a Raspberry Pi with a USB NFC reader and kiosk display. The server targets a **Debian 13 LXC container under Proxmox**. Suggested pilot resources are **2 vCPU, 4 GB RAM and 32 GB SSD**, with **two Gunicorn web workers** and separate scheduled reminder and mail processes. These are starting estimates, to be measured during the pilot.

The [hardware list and test plan](docu/Betrieb.md#hardware-nfc-reader-und-tags) describes the previously discussed ACS ACR1252U reader option, another user-linked card reader candidate (`B0H8CRTRMV`), the user-linked NTAG215 tags (`B0CSW9R7P7`), aluminium cards for possible use as an engraved carrier (`B0HGPYQF99`), an Eltichorix anti-metal tag candidate (`B0HKVJ41SZ`) and the original product links whose identity remains unresolved. NFC and tag UID reading support for the additional reader are unverified. Integrated NFC in the aluminium cards is unverified; the Eltichorix tag's chip specifications and its compatibility with the reader and aluminium carrier still need verification. The actual reader/tag/terminal combination still needs practical validation.

The user has confirmed the server installation. The first real server update from 0.1.0 to 0.1.2, service restart and exact-revision readiness are confirmed by the user. Data retention with populated test records and backup restoration remain open. Version 0.1.1 provides a [separate kiosk setup](docu/Kiosk-Testterminal.md) using the user-selected Chromium, Openbox and Windows Remote Desktop (xrdp). A persistent TigerVNC screen starts the browser at container boot. The user has supplied the successful kiosk installer summary (exit code 0, version 0.1.1). A user screenshot now confirms the visible page over RDP to the kiosk. After correcting the revision file permissions, the user supplied a successful server status (exit code 0) and an “Application ready” screenshot at version 0.1.0. Kiosk services, listener bindings and automatic browser recovery with restored RDP display are also confirmed. Detailed outage, TLS and remaining acceptance checks are tracked in the kiosk guide. Station mTLS, terminal functions and NFC hardware follow separately.

## Operations scripts

The scripts follow the installation, service and update steps used by NeoFab/NeoFab2. First installation now also starts the web service; the separate service script can reapply its configuration. They print an end-of-run console summary. GitHub updates are noninteractive and can run daily through systemd, with backups, migrations and a readiness check. Mail and reminder timers remain disabled until those modules exist.

```bash
bash script/setupMakerLabPass --plan
```

The plan does not change installation targets. The runtime entry points and hash lock are included. An [earlier user-supplied LXC screenshot](docu/Design-Guide.md#nutzeraufnahme-aus-dem-homeoffice-lxc) shows “Setup needs attention”; the user subsequently confirmed successful installation on 2 December 2026. The later status output confirms successful update to 0.1.2, schema 0001 and the expected commit 9d2da8f. Retention of populated records and restoration remain separate acceptance checks. The initial page exposes no administration or personal records; an optional first administrator can be provisioned through the runtime CLI, while web sign-in follows in 0.2.0.

## Design preview

The interface follows the existing Technik-MakerLab homepage: yellow accents, a dark header strip, a light background and clearly structured cards. [View the design guide and all four screenshots](docu/Design-Guide.md), or open the [local HTML preview](docu/design/index.html).

![MakerLab Pass homepage design preview with example data](docu/screenshots/startseite-desktop.png)

To serve the previews locally with Node.js:

```bash
node tools/preview-server.mjs
```

Open `http://127.0.0.1:8765/docu/design/index.html`. The previews use example data and do not send email or persist backend settings. Stop the preview server with Ctrl+C.

## Local checks

```bash
node --test tests/operations.test.mjs
node --test tests/kiosk.test.mjs
python -m unittest discover -s tests -p 'test_*.py' -v
node tools/check-docs.mjs
```

The operations tests use isolated fixtures and simulated host commands; they do not install services. To regenerate screenshots and check the preview layouts, run `node tools/capture-design.mjs` while the preview server is running. Chrome is required; set `CHROME_BIN` for a different executable location. Bash is required for operations tests; set `BASH_BIN` if needed.

The Python checks need Python 3.13 and the dependencies from `requirements.lock` in a virtual environment. The backend currently covers the installation foundation; the domain modules, retention checks with populated records and real LXC restoration acceptance remain open. The current project version is maintained in [version.py](version.py).

## Project assets

The README uses the existing [banner](images/MakerLab%20Pass%20%E2%80%93%20NFC%20f%C3%BCr%20Makerspaces-2.png). The [logo](images/MakerLab%20Pass%20mit%20NFC-Hexagon-1.png) is also available in `images/`.
