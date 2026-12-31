# On This Day

Open **On This Day** in Hermes Desktop to see conversations from the same calendar day in earlier years. The arrows move one day, the date picker sets the reference date and Today resets it. Choose a card to read that day’s exchange in place. Local midnight follows the client’s time zone. Leap day matches leap years only.

![The day view: conversations from 19 January in earlier years](docs/screenshots/day.png)

![Reading one exchange from that day](docs/screenshots/exchange.png)

The screenshots use made-up example conversations.

## Install

Install the repository with Hermes Plugins and enable both the agent package and Desktop UI. For a remote gateway install the backend on the gateway and the Desktop half on the client. If the client does not offer the package, put `desktop/plugin.js` in the app-level `desktop-plugins/on-this-day/` directory, reload Desktop plugins and enable On This Day.

## Data and privacy

For a trusted, single-user Hermes profile. Requires a recent Hermes schema with session visibility and compressed-summary flags. Reads the profile session database in read-only mode, including imported Claude sessions. Only days with user text appear. Scheduled jobs, hidden sessions, tool messages and flagged summaries are excluded. Filters are not redaction: private information in chats may appear on screen. Protect your gateway and avoid sharing the view.

On This Day reads native Hermes sessions only. Imported ChatGPT and Claude chats appear alongside your other conversations. If you have an export ZIP, the [Conversation Importer](https://github.com/danieljwonder/hermes-conversation-importer) can bring those chats into Hermes. You don’t need it to browse chats already in your profile.

If upgrading from archive mode, migrate any archive-only chats before updating; the old marker is ignored and no files are deleted.

The plugin keeps a bounded cache of extractive highlights in server memory. Restarting the plugin host clears it. No background tasks, telemetry, model tools or third-party requests. The exchange viewer is plain text and does not load embedded media.

## Checks

In a Hermes Python environment, run `python -m unittest test_days`, `node --input-type=module --check < desktop/plugin.js` and `hermes plugins validate .`.
