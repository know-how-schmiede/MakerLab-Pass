![MakerLab Pass — Safety training, certificates, and NFC check-in for makerspaces.](images/MakerLab%20Pass%20%E2%80%93%20NFC%20f%C3%BCr%20Makerspaces-2.png)

# MakerLab Pass

Safety training, certificates, and NFC check-in for makerspaces.

**Version: 0.6.19** · **Status: implemented locally; server rollout and visual desktop/mobile acceptance pending**

Version **0.6.19** adds an account approval button directly to the filtered account list for eligible pending accounts. Existing approval permissions, account scope, setup requirements and audit logging remain in force; filters are retained after approval. Schema remains **0026**.

Version **0.6.18** fills the public home page with up to three upcoming personal instruction appointments and three current published training modules. Each card explains when no matching entries are available; database failures have a separate message. Public fields exclude participants and internal notes. The daily log preview now shows up to **100 entries** instead of 20, including pending events without export duplicates. English remains the default with the existing temporary language control. Schema stays **0026**. [Home page rules](docu/Konten-und-Anmeldung.md#automatische-startseitenlisten-ab-0618), [log preview](docu/Protokollierung.md#100-aktuelle-logeinträge-ab-0618). Server rollout and visual desktop/mobile acceptance remain open.

Version **0.6.17** restores English as the default across the public landing page and account/help pages. An explicit language control in the public header can temporarily switch the anonymous browser session to German. On sign-in, the saved profile language takes precedence; new accounts remain English by default. The spam-folder notice follows the selected language. Selection is CSRF-protected and uses validated local redirects; no global or account preference is changed by the temporary control. Schema remains **0026**. [Language workflow](docu/Sprachen.md#englisch-als-standard-und-temporäre-sprachwahl-ab-0617). Includes the ten previously created matching personal-instruction Markdown examples. Server rollout and visual desktop/mobile acceptance remain open.

Version **0.6.16** turns the public landing page into a German introduction for new MakerPass users. It explains training, personal instruction appointments, records and team messages; the existing dark logo card invites visitors to create an account. Three cards prepare future appointment/training listings and show the current spam-folder notice. The first two cards are explicit placeholders. Authenticated users still go to their private overview; account language preferences and the readiness endpoint are preserved. Schema remains **0026**. [Workflow and checks](docu/Konten-und-Anmeldung.md#öffentliche-startseite-ab-0616). Server rollout and visual desktop/mobile acceptance remain open.

Version **0.6.15** adds an explicitly selected unencrypted SMTP relay mode without authentication and an important bilingual spam/junk-folder notice on the public sign-in page. STARTTLS remains the default with full certificate verification and no automatic fallback. Existing mail settings are preserved; changing transport requires a fresh successful test before enabling delivery. Schema remains **0026**. Production **0.6.14** with HTTPS and admin login has now been confirmed; the SMTP TLS test failed on an expired self-signed relay certificate. See the [mail setup and checks](docu/E-Mail-und-Zertifikate.md#smtp-relay-ohne-verschlüsselung-ab-0615). Version 0.6.15 is published and its production revision is verified over HTTPS. The user confirmed actual email receipt. Normal delivery activation, inbox/spam placement and visual desktop/mobile acceptance remain open.

MakerLab Pass is a participant portal for a university makerspace. It provides account registration and approval, profiles, a configurable permissions matrix, PDF-based training with explicit reading acknowledgement, optional quizzes and separate personal instruction. The personal homepage shows available training and current record validity.

Version **0.6.14** adds a required numeric **Maximum participants** field to appointment creation and editing. Maximum and available places are shown throughout the appointment views; full appointments reject further bookings while retaining cancellation. Server-side checks inside the existing serialised transaction prevent overbooking, including simultaneous attempts for the last place. Limits cannot be reduced below existing bookings. Migration **0026** preserves existing appointments and bookings with their former unlimited capacity until explicitly edited. No new dependency, permission or desktop-app update. [Workflow, screenshots and checks](docu/Einweisungen.md#maximale-teilnehmerzahl-ab-0614). Deployment and live acceptance remain pending.

Version **0.6.13** adds **Personal → Appointments**, listing all instruction appointments in a table styled like training records. It includes unbooked and completed appointments, date/time, duration/location, creator, booked places, status and your own booking, with 30 rows per page and a personal detail/booking return path. Completed personal instruction remains hidden only from dashboard notices. Existing roster permissions and Hiwi privacy remain enforced. Schema stays **0025**, with no new dependency, permission or desktop-app update. [Workflow, screenshots and checks](docu/Einweisungen.md#persönliches-menü-termine-ab-0613). Deployment and live acceptance remain pending.

Version **0.6.12** adds bookable personal instruction appointments: free date/time/duration/location, creator name, a collapsible dashboard section, configurable management/roster permissions and staff participant lists. Instructors select those actually present and complete one shared checklist. Only attendees receive individual staff protocols; each still confirms their own participation. No-shows receive no confirmation. Migration **0025** adds appointments and bookings, included in portable backups. No new dependency or desktop-app update. [Workflow, screenshots and checks](docu/Einweisungen.md#persönliche-einweisungstermine-ab-0612). Deployment and live acceptance remain pending.

Version **0.6.11** limits the **Module access** assignment picker to modules the selected user has not yet worked on. Started attempts, records and accepted external certificates exclude the whole module across languages and versions. Each remaining module appears once; an empty selection shows a clear message. Existing pause/enable controls and separate in-person record choices retain their behavior. Schema remains **0024**, with no new dependency or desktop-app update. [Workflow, screenshots and checks](docu/Einweisungen.md#modulzugang-nur-unbearbeitete-module-ab-0611).

Version **0.6.10** adds **Settings → Backups**, restricted to system admins: download a complete portable database snapshot without logfiles and restore it into a compatible installation. Import verifies the archive, creates a target safety backup and atomically replaces all target data after password and RESTORE confirmation. Local deployment configuration stays local; encrypted data and NFC assignments remain usable. Sessions and old links are revoked, pending mail is cancelled and SMTP is disabled for review. Hiwi users now see only email addresses and allowed training status for other accounts while retaining chat access; other personal profile fields and sensitive administration are protected even with older permissive matrices. Schema remains **0024**, with no new dependency or desktop-app update. [Backup and migration guide](docu/Datensicherung.md), [Hiwi views and screenshots](docu/Konten-und-Anmeldung.md#hiwi-datenschutz-ab-0610). Selective user/master-data/training transfer remains future work.

Version **0.6.9** makes the portal more compact: daily logs appear first, action groups start collapsed, settings use ordered button-style tabs, and four administration lists share compact filters and full-width status rows. Account creation and row actions are visible buttons. Available training starts collapsed on the dashboard and in My Training; record titles are bold. Dashboard notices show unread personal/team messages with existing permission-scoped counts. The appointment hint explicitly describes a future feature; invitations and scheduling are not implemented. Schema remains **0024**, with no new dependency or desktop-app update. See the [UI checks and linked screenshots](docu/Oberflaechenpruefung.md#lokale-prüfung-069-kompaktere-oberfläche).

Version **0.6.8** adds **Administration → Personal instructions** with a permission-scoped task count that remains visible at zero. The dedicated list separates pending online work, instruction to conduct and missing participant confirmations, with participant/module/status filters and 30 tasks per page. Active assignments without a started attempt and account-setup blockers are visible; existing confirmation rules, protected accounts and the normal ban on self-confirmation remain enforced. System admins may explicitly test their own personal instruction; their tasks are marked, the checklist still requires both confirmation steps, and the audit/file logs identify the self-test. The dashboard links to the list and shows the three counts. Schema remains **0024**, with no new dependency or desktop-app update. See the [workflow, screenshots and acceptance checks](docu/Einweisungen.md#persönliche-einweisungen-auffinden-ab-068).

Version **0.6.7** adds **Settings → Logs**: select individual actions, set automatic retention (default 30 days), and download protected daily JSONL files. The pilot starts with broad logging of accounts, sign-ins, password resets, training and personal instruction, certificates, NFC, attendance, mail, chat metadata and request failures. A transactional export queue and independent minute timer support retry and daily cleanup without portal traffic. Secrets and free text are excluded. Migration **0024** and the new logging service/timer ship through the normal backend update; the desktop app needs no update for this feature. Existing database audit history has separate retention. See the [logging guide, extension points and checks](docu/Protokollierung.md).

Version **0.6.6** separates version-only archiving from whole-module actions. The version editor names the exact version and language; archiving a whole module now has a separate review page with explicit confirmation. That page shows retained individual version statuses and offers confirmed reactivation after accidental module archiving. Existing records, individually archived versions and paused assignments are preserved. Schema remains **0023**. See the [archive and recovery guide](docu/Einweisungen.md#version-oder-ganzes-modul-archivieren-ab-066).

Version **0.6.5** adds creator-supplied Markdown checklists for personal instruction. Authorized staff see pending instruction on their dashboard, save checkpoint/notes drafts and explicitly confirm delivery. Participants then confirm their attendance with their full name in the same module as the online reading confirmation; only both confirmations can complete the new workflow. Migration **0023** preserves existing published rules and records. See the [checklist format, workflow and checks](docu/Einweisungen.md#persönliche-einweisung-mit-markdown-checkliste-ab-065). No desktop-app update is required for this portal feature.

Version **0.6.4** shows a clear terminal instruction when a known active card belongs to an account that still requires its initial password change: sign in to the MakerLab Pass portal and change the initial password. No identity or training is shown before completion. Update both the backend and desktop app for this instruction; schema remains 0022. The user identified this missing step as the cause of the reported card display issue.

Version **0.6.4** also adds confirmed deletion of card assignments, followed by a full fresh scan/registration of the same card. A separate permission controls deletion; old sessions and scans are invalidated while visits and training records remain. Migration **0022** prevents deleted card numbers from being reused. Account pages explain incomplete setup or required initial-password changes that prevent terminal display. See the [deletion workflow and checks](docu/NFC-und-Anwesenheit.md#kartenzuordnung-löschen-und-neu-registrieren-064).

Version **0.6.4** replaces the old reader pairing page with **Enrollment stations**: select an account and an available station, then confirm and start the scan from that account. The old pairing code, machine API and CLI enrollment agent are removed. Migration **0021** removes only their short-lived data; saved cards, station credentials and desktop app 0.6.3 remain compatible. The user confirmed 0.6.3 functionality. See the [new workflow and checks](docu/NFC-und-Anwesenheit.md#erfassungsstationen-statt-readerkopplung-ab-064).

Version **0.6.3** adds persistent enrollment stations. In the desktop settings, select **Display only**, **Enrollment only** or **Display and enrollment**. Enrollment-only mode requires only its own enrollment key and never requests personal display data. Select an available station from an account, start its exclusive 60-second scan, lift/place the card at that station, then review and explicitly save in the portal. A separate enrollment key never grants assignment rights; the existing display key stays valid. Jobs belong to the initiating portal session and current permissions. Reader errors, cancellation, expiry and revocation preserve card assignments. Backend and app 0.6.3 with migration **0020** are required. See the [station setup and acceptance checks](docu/NFC-und-Anwesenheit.md#dauerhaft-registrierte-erfassungsstation-ab-063).

Version **0.6.2** shows the person's name at the left centre, the current local time below it, and training on the right: valid records with green checks, followed by outstanding modules with red exclamation marks. Published active modules appear once, preferring German titles; expired, revoked or future records do not count as valid. Removing the card clears all personal display data. Update **both backend and desktop app to 0.6.2** for training details; existing keys/cards and schema 0019 remain unchanged. See the [desktop guide](docu/Desktop-Terminal.md) and [Zorin installer](docu/ZorinOS-Terminal.md).

Version **0.6.1** added a dedicated **Zorin OS 18.2 x64** desktop build based on Ubuntu 24.04/glibc 2.39, with a DEB installer/menu entry and portable archive. That version supported backend 0.6.0 or newer. Earlier packages are preserved.

Version **0.6.0** adds a native Python/PySide6 desktop terminal for **Windows and Linux**. Connect the reader directly to the app PC, select its contactless interface, and configure the server and display key in the GUI. Includes connection checks, OS-backed secret storage, full-screen/window modes and opt-in login autostart. The existing HTTP-test station API and card assignments are reused; the new status endpoint requires backend 0.6.0. Schema remains **0019**, with no new server dependency. Read-only card display does not book attendance. See the [desktop setup, packages and acceptance checklist](docu/Desktop-Terminal.md). The previously planned 0.6.0 audit/operations milestone moves to provisional 0.7.0 in the [Roadmap](docu/Roadmap.md).

Version 0.5.22 adds the local NFC terminal display for the existing kiosk: an assigned card shows its person's name while present; removal, unknown/blocked cards and reader/server errors show the approved MakerLab Pass logo. A separate read-only station key supports the private HTTP test without account login or attendance booking. Migration 0019 preserves existing accounts, cards and visits. Preparation and device-binding scripts target one explicit USB device; the user's confirmed environment is Proxmox 8.4.21, server CT 130, terminal CT 131, CR392AC-EU reader (USB 2ce3:9567). Software and browser checks passed locally; actual Proxmox/container deployment and hardware acceptance remain open. See the [step-by-step terminal setup](docu/Kiosk-Testterminal.md#nfc-anzeige-auf-dem-vorhandenen-terminal-ab-0522).

On 8 December 2026, the user confirmed real NFC tag scanning and assignment to a person in HTTP test mode, including three cards assigned to the tested admin account. The three-card limit remains based on the employee person group. Replacement, blocking/transfer, rejection above the limits, reader restart/reconnect and attendance booking still have separate acceptance checks. The exact deployed revision was not supplied.

Version 0.5.21 adds account-bound NFC enrollment: search an account, start a confirmed reader scan, review the card and explicitly save its assignment. Replacement blocks the previous card only after the new assignment succeeds. Employees may have three active cards; other people may have one. A central card register provides scoped search, filters, blocking, activation and access to label editing. Reader pairing belongs to the signed-in administration session. For the initial private HTTP test deployment, a system administrator enables **Settings → General → Allow NFC readers in HTTP test mode**, and the local reader uses `--http-test`. HTTPS remains available for later production use. Migration 0018 preserves existing cards and visits; the HTTP correction needs no additional migration. See the [enrollment guide and local browser evidence](docu/NFC-und-Anwesenheit.md#scan-im-benutzerkonto-ab-0521).

Version 0.5.20 adds a direct PC/SC NFC reader service with offline diagnosis and optional scan delivery through the existing mTLS terminal API. The CR393 was successfully tested on Windows 11 with one 7-byte UID tag; a held tag triggered only one scan. The CR392AC, second tag and complete terminal booking path still need hardware acceptance. No tag writing is needed for card assignment or attendance. See the [reader setup and test plan](docu/NFC-und-Anwesenheit.md#pcsc-reader-unter-windows-und-linux-0520).

Version 0.5.19 tracks each team account's own read confirmation for messages sent to MakerLab by an admin or super-admin. Reading such a message no longer clears other team accounts' unread indicators or pending notifications. Messages from other roles keep the shared team read status. Migration 0017 preserves existing messages and credits only known previous readers; reload open chat pages after updating. See the [chat guide](docu/Chat-und-Nachrichten.md).

Version 0.5.18 separates personal navigation in the upper row from permission-controlled administration below. Own training, validity, attendance and messages use personal views; modules and participant/team views have separate administration entries and active highlights. Personal and team inbox unread counts stay separate. Existing permissions and read-receipt rules are preserved; schema remains 0016 with no new dependencies. See the [navigation guide](docu/Konten-und-Anmeldung.md).

Version 0.5.17 requires reasons for archiving an instruction version or an entire module. Participant notices are now concise: instruction, reason and the next step. Module reasons take precedence when the whole module is archived; existing version reasons and record validity remain intact. Migration 0015 adds version reasons and migration 0016 adds module reasons. The user confirmed module filters, the table and menu highlighting; acceptance of this archive correction remains open. See the [instruction guide](docu/Einweisungen.md).

Version 0.5.16 adds combined language, version and status filters to module administration, with case-insensitive substring search across title and code. Sort any data column in either direction, including numeric version sorting. Filter values stay in the URL; result counts, an empty-state message and Reset filters are included. Schema remains 0014 with no new dependencies. See the [module guide](docu/Einweisungen.md).

Version 0.5.15 replaces module administration with a table showing module code, title, language, version, last change, status and Edit. Create new module opens a separate form. My Training stays active throughout administration and editing; version/language creation and module archiving remain available in the editor. Existing records and IDs stay unchanged; schema remains 0014. See the [module guide](docu/Einweisungen.md).

Version 0.5.14 separates the footer into two link blocks: configurable links and, on the far right, legal notice, privacy policy and Help. Footer links have no underline; on mobile the blocks stack. Schema stays at 0014 with no new dependencies. See the [footer guide](docu/Webpage-und-Rechtstexte.md).

Version 0.5.13 adds a short first-steps card on the signed-in overview and permanent **Help** in the footer. English source content has German translations following the existing profile language choice. The main help stays brief; separate guides cover profile/language, instructions and messages. **Continue to overview** hides the card persistently for that account, while Help remains available. Existing accounts also see the card on their next overview visit until dismissed. **Migration 0014** adds only the account-local help preference. See the [help guide](docu/Hilfe-und-Erste-Schritte.md).

Version 0.5.12 opens instructions in an in-page gallery dialog. The page fits the available window, while navigation, zoom and close controls remain visible. Arrow keys browse, Escape closes, and focus returns to the overview or explicit reading acknowledgement. Saved progress updates without reloading the overview; entering a gallery never marks a page read. Ordinary page links remain available without JavaScript. Schema stays at 0013 with no new dependencies. See the [instruction guide](docu/Einweisungen.md).

The user confirmed the gallery, interrupting/closing/reopening it, and reading acknowledgement with their name after an interruption. An incorrect name prevents acknowledgement. No exact new deployed revision or schema output was supplied; other browser, offline and session checks remain separately documented local evidence.

Version 0.5.11 adds instruction-page navigation above and below the content. Users can return to previous pages and move forward through unlocked pages without changing their saved progress. The final reading acknowledgement remains explicit. Controls now say **instruction** instead of **PDF**; the file format is still PDF. The user confirmed the profile link and avatar display in chat and profile; the exact deployed revision was not supplied. See the [instruction guide](docu/Einweisungen.md).

Version 0.5.10 adds Markdown fields for the public legal-notice and privacy pages, including a private unsaved preview. Five configurable footer links each have a custom title, URL and same-window/new-tab/new-window preference; the two legal links are additional. Existing URLs remain available, and stale forms cannot overwrite newer settings. Schema stays at 0013; the locked dependencies add markdown-it-py and mdurl. See the [Webpage and legal-content guide](docu/Webpage-und-Rechtstexte.md).

Version 0.5.8 makes the signed-in name a link to the user's own profile and removes the extra “Signed in as” label and profile menu item. The main menu uses labelled controls with icons and a current-section highlight. System administrators configure the MakerLab homepage, legal notice and privacy-policy URLs under **Settings → Webpage**; saved links appear in the public and authenticated footer, while empty fields hide individual links. See the [account and website guide](docu/Konten-und-Anmeldung.md).

The profile extension in version 0.5.9 adds optional uploaded avatars with a local preview, replacement and removal. First/last initials appear when no picture is stored; the shared MakerLab conversation keeps **ML**, while individual message authors show their own picture or initials. PNG, JPEG and WebP inputs up to 4 MiB/16 megapixels are re-encoded as 256×256 PNG without source metadata. An optional postal address is saved separately and shown only in the user's own profile and authorized account management. **Migration 0013** adds the two optional tables and preserves existing records. No availability status is introduced. See the [profile guide](docu/Konten-und-Anmeldung.md).

Version 0.4.0 adds external PDF certificate submission and review, separate practice confirmation, deletion with linked credit revocation, configurable activity requirements, participant expiry views, encrypted SMTP settings, a test-email activation gate and automatic expiry reminders with a durable outbox. The [email and certificate guide](docu/E-Mail-und-Zertifikate.md) explains the workflow with synthetic desktop/mobile screenshots.

The user confirmed the successful update to **0.5.0** on 4 December 2026, following the earlier fresh installation of 0.3.4. The exact deployed revision and schema output were not supplied. Earlier account workflows and the 0.3.4 training homepage/PDF completion are confirmed. Real SMTP delivery, backup restoration and actual terminal/reader hardware acceptance remain open. Real email testing has explicitly been deferred.

Version 0.5.0 adds a separate restricted terminal app, registered mTLS station certificates, hashed NFC card assignment/blocking, explicit check-in/check-out, staff password sign-in, protected certificate images and permitted confirmations. Private attendance records include corrections with reasons and daily completed-interval summaries. The [NFC and attendance guide](docu/NFC-und-Anwesenheit.md) covers the workflow and deployment prerequisites. No real LXC, reader or email configuration was changed.

Version 0.5.3 adds a **Log in** button at the right of the title bar. Once signed in, the same position shows the current user's name, email and **Sign out**. “Safety. Skills. Making.” sits below the wordmark as text. Unread chat messages add a small message icon beside **Messages**, updated by the existing polling and read receipts. See the [local interface checks](docu/Oberflaechenpruefung.md).

Version 0.5.4 adds German as an interface language. In **My profile > Interface language**, choose **Deutsch** or **English** and save. The account preference persists across sign-outs, devices and existing sessions. Navigation, account/training/certificate/attendance/chat screens and administration use the selected language. Training PDFs and user-authored text keep their own language. Schema 0011 preserves existing accounts with English as the default. See the [language guide](docu/Sprachen.md).

Version 0.5.5 fixes the untranslated certificate review filter and adds **Open chat** to account-row actions. Users and authorized team members can permanently delete a conversation for both sides after confirmation. A separate team permission controls deletion of other users' histories. Migration 0012 preserves existing chats and prevents stale creation forms and deleted conversation URLs from restoring a history. Messages, receipts, merged subjects and associated chat-mail jobs/outbox are removed atomically; existing backups and already dispatched mail are separate. See the [chat guide](docu/Chat-und-Nachrichten.md).

Version 0.5.6 explains unavailable chat actions directly in account rows. An active account still needs to complete any mandatory initial-password change; a manually provisioned account does not need verified email just to chat. Existing access rules remain in force. Schema stays at 0012.

Version 0.5.7 adds **Reset user password** under account management. Authorized admins confirm with their own password, set a new initial password and share it directly with the user. Portal/terminal sessions and unused account links are revoked; the user must choose a different personal password at the next sign-in. No mail delivery is required. Account approval, role and email verification remain unchanged. The separate permission and protected-account scope apply; schema remains 0012. See the [account guide](docu/Konten-und-Anmeldung.md).


## First installation in a homeoffice LXC

For step-by-step explanations in German, use the [installation and update guide for Linux beginners](docu/Installation-und-Updates.md).

In the Proxmox console of a fresh Debian 13 container, as root:

```bash
apt-get update
apt-get install -y git ca-certificates
git clone https://github.com/know-how-schmiede/MakerLab-Pass.git /root/MakerLab-Pass
cd /root/MakerLab-Pass
bash script/setupMakerLabPass --apply --homeoffice --public-url http://CONTAINER-IP
```

Replace `CONTAINER-IP` with the container's private IPv4 address. Accept or change the prompts, then enter `JA` to install. The installer creates a dedicated service account, installs locked dependencies, migrates the database, starts the web service and checks the homepage. Open the printed address in a browser on your PC; the Proxmox console itself does not display a graphical webpage. Automatic application updates default to off in homeoffice mode. New homeoffice installations use standard HTTP port 80, so the browser address has no port suffix. Production uses public HTTPS port 443 through the reverse proxy; its internal backend port remains separate. See [installation and operations](docu/Betrieb.md) for checks and diagnostics.

## Immediately after installation: create the first administrator

The installer does not create a web administrator. In the container console, run:

```bash
runuser -u makerlab-pass -- env MAKERLAB_PASS_CONFIG=/etc/makerlab-pass/config.toml /opt/makerlab-pass/current/.venv/bin/python /opt/makerlab-pass/current/tools/runtime.py create-admin
```

Enter your name, email and a password of at least 12 characters. Password entry is hidden. Open the installed server address with `/login`, sign in, then review **Settings → General** and **Settings → Permissions**. Configure SMTP through **Settings → Email**; save, send a test to your verified account address, check your inbox, then enable delivery. See the [complete post-installation instructions](docu/Installation-und-Updates.md#nach-der-installation-ersten-admin-einrichten).

## Implemented account functions

- Sign-in and server-side sessions with configurable idle and absolute limits, CSRF protection and shared request limits.
- Self-registration, one-time email confirmation and password reset, separate staff approval, profile and email/password changes.
- Staff account search and approval; admin account creation with an initial password even without mail delivery, account management and comma-separated registration domains; system-admin roles, protected accounts and organisation/study-programme lists.
- Atomic account audit events and a persistent account-mail queue with TLS SMTP or a homeoffice-only file transport for synthetic tests. SMTP settings and encrypted credentials are editable in the protected backend; earlier local configuration remains a fallback until backend settings are saved.

## Implemented training functions (0.3.4)

- The personal homepage lists published training below the three account tiles, with the name on the left and actions, OK and expiry on the right. Name and email identify the signed-in account on all portal pages.
- Participants start modules themselves, choose a language and work through the PDF pages; reading requires entering their full profile name and checking the confirmation box.
- Admins upload an existing PDF once; its pages are shown directly online with zoom. The text-page editor is replaced by this simpler flow. Published versions remain unchanged.
- Configurable validity, quiz score and practical/team requirements, with Settings → Training defaults for new drafts.
- Green **✓ OK** marks a currently valid completed training in the module list, attempts and records. An online part awaiting personal instruction is shown separately; expired and revoked records receive no green OK.
- Personal instruction is explicitly marked in the module list and remains pending after the online part until confirmed by an authorised team member. Quiz, records, expiry, repeats and revocation remain available.

The [training user guide](docu/Einweisungen.md) explains the workflow with five original user screenshots from version 0.3.4 and separate synthetic desktop/mobile examples. No real course content is installed automatically.

## Implemented certificates and email (0.4.0)

- Private PDF certificates, team review, optional separate practice, recognised records and deletion with linked revocation and a consequence preview.
- Activity requirements, supervised or independent use, and current status calculated from all required training types.
- Personal and administrative expiry views with training, organisation and study programme filters.
- Encrypted SMTP settings, mandatory TLS verification, test-email activation gate, delivery status and bounded retries.
- Global/per-training reminder thresholds, local send time and timezone, durable encrypted outbox and cancellation of obsolete reminders.

## Implemented NFC and attendance (0.5.0)

- Explicit Kommen/Gehen buttons following a fresh card scan; duplicate requests never toggle a visit.
- Station-bound mTLS identities and a separate terminal app with no workstation administration routes.
- Staff card plus existing password, scoped search/record viewing, practice and external-certificate confirmation.
- Card assignment, blocking and controlled transfer; station/certificate revocation applies to existing sessions.
- Private attendance, reasoned corrections and daily completed hours/occupancy, including midnight and DST handling.
- HTTPS reader/button event adapter; actual USB/PC/SC/GPIO integration follows the selected hardware.

## Implemented chat (0.5.2)

One persistent user-to-MakerLab chat per account, with a shared inbox for authorized admins, staff and optionally student assistants. The team can start a chat with a user or jointly reply in the same history. A user list sits beside the selected chat; system messages always appear on the left in blue, user messages on the right in green. Actual authors, timestamps, unread counts and shared team read receipts remain visible. No subject or personal contact selection is required.

Migration 0010 merges earlier private-contact conversations without losing messages, authors or receipts and retains old conversation links. Optional email hints remain off, with an editable 60-minute delay; team recipients are configurable separately from inbox access. See the [chat guide with screenshots and checks](docu/Chat-und-Nachrichten.md).

## Planned features

- A filtered browser for the separate database audit history; configurable daily file logs and protected downloads are implemented in 0.6.7.
- Further interface languages beyond English and German.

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
| [Activity logs](docu/Protokollierung.md) | Configurable actions, daily files, automatic retention, protected downloads, diagnostics and extension points |
| [Installation and updates for beginners](docu/Installation-und-Updates.md) | German walkthrough for the Proxmox console, first setup, manual updates, Debian maintenance and troubleshooting |
| [Training user guide](docu/Einweisungen.md) | Creating modules, settings defaults, uploads, self-start, quizzes, team confirmation and records |
| [NFC and attendance](docu/NFC-und-Anwesenheit.md) | Station certificates, explicit attendance, restricted staff terminal and deployment checks |
| [Email and certificates](docu/E-Mail-und-Zertifikate.md) | SMTP, external evidence, activity requirements, expiry reminders and acceptance checks |
| [Chat and messages](docu/Chat-und-Nachrichten.md) | Shared MakerLab inbox, persistent user threads, team read receipts and optional mail hints |
| [Accounts and sign-in](docu/Konten-und-Anmeldung.md) | Initial admin, configurable domains, account roles, transactional mail, local checks and pending live acceptance |
| [Interface languages](docu/Sprachen.md) | Persistent English/German preference, translated portal screens, content boundaries, screenshots and acceptance checks |
| [Kiosk test terminal](docu/Kiosk-Testterminal.md) | Separate Debian LXC with Chromium, Openbox, an always-on virtual screen and Windows Remote Desktop; setup and acceptance checks |
| [Design guide and templates](docu/Design-Guide.md) | MakerLab-inspired visual rules, three desktop design templates and a mobile example |
| [Interface checks and earlier test states](docu/Oberflaechenpruefung.md) | Local browser checks, synthetic screenshots and historical runtime observations |
| [Project version](version.py) | Central version source, currently `0.6.6` |
| [License](LICENSE) | MIT license |

## Proposed technology

Flask and SQLAlchemy, SQLite with database migrations for the pilot, a responsive web interface and a Raspberry Pi with a USB NFC reader and kiosk display. The server targets a **Debian 13 LXC container under Proxmox**. Suggested pilot resources are **2 vCPU, 4 GB RAM and 32 GB SSD**, with **two Gunicorn web workers** and separate scheduled reminder and mail processes. These are starting estimates, to be measured during the pilot.

The [hardware list and test plan](docu/Betrieb.md#hardware-nfc-reader-und-tags) describes the previously discussed ACS ACR1252U reader option, another user-linked card reader candidate (`B0H8CRTRMV`), the user-linked NTAG215 tags (`B0CSW9R7P7`), aluminium cards for possible use as an engraved carrier (`B0HGPYQF99`), an Eltichorix anti-metal tag candidate (`B0HKVJ41SZ`) and the original product links whose identity remains unresolved. NFC and tag UID reading support for the additional reader are unverified. Integrated NFC in the aluminium cards is unverified; the Eltichorix tag's chip specifications and its compatibility with the reader and aluminium carrier still need verification. The actual reader/tag/terminal combination still needs practical validation.

The user has confirmed the server installation. The first real server update from 0.1.0 to 0.1.2, service restart and exact-revision readiness are confirmed by the user. Data retention with populated test records and backup restoration remain open. Version 0.1.1 provides a [separate kiosk setup](docu/Kiosk-Testterminal.md) using the user-selected Chromium, Openbox and Windows Remote Desktop (xrdp). A persistent TigerVNC screen starts the browser at container boot. The user has supplied the successful kiosk installer summary (exit code 0, version 0.1.1). A user screenshot now confirms the visible page over RDP to the kiosk. After correcting the revision file permissions, the user supplied a successful server status (exit code 0) and an “Application ready” screenshot at version 0.1.0. Kiosk services, listener bindings and automatic browser recovery with restored RDP display are also confirmed. Detailed outage, TLS and remaining acceptance checks are tracked in the kiosk guide. Station mTLS, terminal functions and NFC hardware follow separately.

## Operations scripts

The scripts follow the installation, service and update steps used by NeoFab/NeoFab2. First installation now also starts the web service; the separate service script can reapply its configuration. They print an end-of-run console summary. GitHub updates are noninteractive and can run daily through systemd, with backups, migrations and a readiness check. The reminder timer remains disabled. The account-mail timer is enabled after readiness only when an account-mail transport has been configured.

```bash
bash script/setupMakerLabPass --plan
```

The plan does not change installation targets. The runtime entry points and hash lock are included. An [earlier user-supplied LXC screenshot](docu/Oberflaechenpruefung.md#nutzeraufnahme-aus-dem-homeoffice-lxc) shows “Setup needs attention”; the user subsequently confirmed successful installation on 2 December 2026. The later status output confirms successful update to 0.1.2, schema 0001 and the expected commit 9d2da8f. Retention of populated records and restoration remain separate acceptance checks. The initial status page exposes no personal records. Version 0.2.0 adds protected portal and administration routes; provision the first administrator through the runtime CLI. Follow the [account guide](docu/Konten-und-Anmeldung.md) after deploying that version.

## User screenshots of version 0.2.4

Five user-supplied desktop screenshots are stored unchanged in `docu/screenshots` and embedded alongside instructions in the [account user guide](docu/Konten-und-Anmeldung.md#bedienung-mit-bildschirmaufnahmen-024): account overview, personal profile, the Hiwi account filter, general settings and the permissions matrix. Each shows version 0.2.4. The design guide contains design templates; local test screenshots are documented separately under [interface checks](docu/Oberflaechenpruefung.md).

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

The Python checks need Python 3.13 and the dependencies from `requirements.lock` in a virtual environment. The suite covers account/session boundaries, permissions, populated migrations through the current schema, PDF rendering and transport limits, quizzes, two-party personal instruction, repeat records, concurrent edits and audit rollback. The current validation results and pending live acceptance checks are recorded in the [Timeline](docu/Timeline.md). The [personal instruction guide](docu/Einweisungen.md#persönliche-einweisung-mit-markdown-checkliste-ab-065) includes the Markdown format and synthetic desktop/mobile workflow screenshots. Real server update/restoration acceptance and training acceptance with the module creator's own checklist remain separate checks. The central project version is maintained in [version.py](version.py).

## Project assets

The README uses the existing [banner](images/MakerLab%20Pass%20%E2%80%93%20NFC%20f%C3%BCr%20Makerspaces-2.png). The [logo](images/MakerLab%20Pass%20mit%20NFC-Hexagon-1.png) is also available in `images/`.
