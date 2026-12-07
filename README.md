# Les Cahiers du Droit

A bilingual law teaching portfolio and public library. French and Arabic pages share a SQLite catalogue. The application stores PDF revisions inside the private database so file replacement, publication status and replay protection commit in one transaction. Every public download checks the current publication status. Run the web service and Discord worker on one host with persistent local storage.

## Development

Use Python 3.12. From the checkout run:

```sh
python -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m unittest -v
.venv/bin/gunicorn --bind 0.0.0.0:3000 app:app
```

Open /fr/ or /ar/. Set PROFESSOR_FR, PROFESSOR_AR, BIO_FR and BIO_AR to approved profile text. The profile appears when supplied. The library starts empty. PORTF_DB selects the database file and defaults to instance/library.db. The initial migration runs on startup. Customize the bilingual categories in the categories table using a parameterized insert with id, fr and ar. Category IDs are used in publishing commands.

## Publishing

Commands use vertical bars. Titles and announcement text need French and Arabic versions. Each draft reply includes the numeric ID. Confirm to make it public. Edits and replacements to published items take effect immediately.

| Command | Attachment | Effect |
|---|---|---|
| draft&#124;cours&#124;Titre&#124;العنوان | PDF | Prepare private resource |
| confirm&#124;1 | | Publish resource or announcement |
| replace&#124;1 | PDF | Store a new current revision |
| edit&#124;1&#124;Titre&#124;العنوان | | Edit bilingual text |
| unpublish&#124;1 | | Withdraw item |
| announce&#124;Texte&#124;النص | | Prepare announcement |

Initial category IDs are cours, td and exam. Files must have a PDF header and end marker and fit within 8 MiB. Old revisions remain private. The service trusts authorized publishers to select appropriate course materials.

### Local simulation

Use a separate database and local publisher IDs. Each distinct action needs a new event ID. Reusing an event ID on the same channel returns the recorded reply.

```sh
export PORTF_DB=/tmp/portf-demo.db WHATSAPP_PUBLISHER=local DISCORD_PUBLISHER=local
.venv/bin/python mock.py whatsapp local event1 'draft|cours|Contrats|العقود' --pdf ./lecture.pdf
.venv/bin/python mock.py discord local event2 'confirm|1'
```

Start the web process with the same PORTF_DB to view the result. The simulator runs locally and sends no messages to either provider.

### WhatsApp Business Platform

Configure a Meta developer app with the WhatsApp product, a business phone number and an access token with whatsapp_business_messaging permission. Configure WA_APP_SECRET, WA_TOKEN, WA_PHONE_ID, WA_GRAPH_VERSION (a supported Graph version including the v prefix), a private WA_VERIFY_TOKEN and WHATSAPP_PUBLISHER (the professor's exact WhatsApp sender ID). Register the public HTTPS callback /integrations/whatsapp with the same verification token. Subscribe the app to the business account and the messages webhook field. Send a PDF as a document with the draft command in its caption, then send confirm as text. Verify the returned ID and download on staging. Incoming requests require the Meta HMAC signature.

### Discord

Create an application and bot in the Discord Developer Portal. Enable Message Content Intent and install the bot in the intended server with View Channel and Send Messages permissions. Set DISCORD_TOKEN and DISCORD_PUBLISHER (the professor's numeric Discord user ID). Run .venv/bin/python discord_bot.py as a separate supervised worker with the same PORTF_DB. Prefix commands with "!law " and attach the document to the draft or replace message.

### Publishing API

Set API_TOKEN to a secret and API_PUBLISHER to service. POST multipart form data to /api/publish with Authorization: Bearer TOKEN, a unique Idempotency-Key header, a command field and an optional pdf file. Keep credentials server-side.

## Staging and operations

Install the locked direct dependencies on a persistent Linux host and supervise Gunicorn and the optional Discord worker. Point PORTF_DB at a service-owned persistent directory outside static files, restrict filesystem access to the service account, and configure the reverse proxy for TLS, an upload limit of 9 MiB and a request timeout suitable for Meta file transfers. Use separate staging and production credentials and databases. Confirm a real upload from each authorized sender, verify immediate French and Arabic visibility, then replace and withdraw the resource. Check replay handling and denied downloads before switching production traffic.

For a consistent backup use SQLite's backup API, or the SQLite CLI online backup command. For example:

```sh
sqlite3 "$PORTF_DB" ".backup '/secure/portf-backup.db'"
sqlite3 /secure/portf-backup.db 'PRAGMA integrity_check'
```

Protect backups like the original database because they include private revisions. Restore the backup to a new private path with the services stopped, point PORTF_DB there, restart both services, and verify the catalogue and a published download. The automated suite exercises SQLite backup with revision data. Remote staging and live provider checks require a host and provider accounts.
