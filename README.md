# On This Day

Open **On This Day** in Hermes Desktop to see conversations from the same calendar day in earlier years. The arrows move one day, the date picker sets the reference date and Today resets it. Choose a card to read that day’s exchange in place. Local midnight follows the client’s time zone. Leap day matches leap years only.

## Install

Install the repository with Hermes Plugins and enable both the agent package and Desktop UI. For a remote gateway install the backend on the gateway and the Desktop half on the client. If the client does not offer the package, put `desktop/plugin.js` in the app-level `desktop-plugins/on-this-day/` directory, reload Desktop plugins and enable On This Day.

## Data and privacy

For a trusted, single-user Hermes profile. Requires a recent Hermes schema with session visibility and compressed-summary flags. Reads the profile session database in read-only mode, including imported Claude sessions. Only days with user text appear. Scheduled jobs, hidden sessions, tool messages and flagged summaries are excluded. Filters are not redaction: private information in chats may appear on screen. Protect your gateway and avoid sharing the view.

Optional ChatGPT support: create `on-this-day/include-chatgpt` in the profile home to include existing Markdown transcripts under `imports/chatgpt-derived/conversations-md/`. Each file begins with a title and uses headings like `## User _2021-01-01T12:00:00Z_` and `## Assistant _2021-01-01T12:01:00Z_`. This does not unpack raw exports. Remove the marker to stop reading the archive.

The plugin keeps a date index and a bounded cache of extractive highlights in server memory. Restarting the plugin host clears them. No background tasks, telemetry, model tools or third-party requests. The optional summary button uses only a locally available browser Summarizer model and never downloads one. It summarises selected prompts, not verified outcomes. The exchange viewer is plain text and does not load embedded media.

## Checks

In a Hermes Python environment, run `python -m unittest test_days`, `node --input-type=module --check < desktop/plugin.js` and `hermes plugins validate .`.
