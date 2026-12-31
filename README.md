# On This Day

Your chat history is full of things you worked out once and never looked at again. On This Day brings them back, one date at a time.

Open it in Hermes Desktop and you get every conversation you had on today's date in earlier years: the question you were stuck on a year ago, the plan you were making two years ago, the odd thing you asked at midnight three years ago. It is a small daily look back at what you were thinking about.

![Conversations from 19 January in earlier years, grouped by year](docs/screenshots/day.png)

## What you get

- **Every earlier year on one page.** Conversations are grouped by year, each with its title, time and a short excerpt of what you asked.
- **Any day, not just today.** Step back and forward a day at a time, or jump to a date with the picker. Birthdays, launch days and the week a project started are all worth a look.
- **Read it in place.** Open a card to read the whole exchange from that day without leaving the page.
- **Read-only and local.** It only reads your history. It never changes it, and nothing leaves your machine.

![Reading one exchange from that day](docs/screenshots/exchange.png)

## Bring your ChatGPT and Claude history too

On This Day gets better the further back your history goes, and for most people the early years are in ChatGPT or Claude, not Hermes.

I also built [Conversation Importer](https://github.com/danieljwonder/hermes-conversation-importer), a free companion plugin that brings those chats into Hermes from the official export ZIPs, under their original dates. Import them once and they show up here on the right days, next to your Hermes conversations.

You don't need it to use On This Day. It simply gives you more years to look back on.

## Install

```bash
hermes plugins install danieljwonder/hermes-on-this-day --enable
```

Restart Hermes, then open **On This Day** from the sidebar in Hermes Desktop. Needs Hermes 1.1.1 or later.

If your Desktop app connects to Hermes on another machine, install the plugin on that machine. If the page doesn't appear in the app, copy `desktop/plugin.js` into the app's `desktop-plugins/on-this-day/` folder and choose **Reload desktop plugins** from the command palette.

## Good to know

- **Dates follow your clock.** A day runs midnight to midnight in the time zone of the device you're using.
- **29 February** only shows leap years.
- **What's left out:** scheduled jobs, hidden sessions, tool output and days where you didn't write anything.
- **Plain text only.** The exchange view doesn't load pictures or files.
- **Your chats appear on screen as they are.** Nothing is redacted, so mind what's visible if you share your screen.

## Privacy

On This Day opens your profile's session database read-only. It makes no network requests, stores nothing on disk and sends no telemetry. A small cache of excerpts is held in memory and cleared when Hermes restarts. It is built for a single-user Hermes you trust.

## Development

In a Hermes Python environment:

```bash
python -m unittest test_days
node --input-type=module --check < desktop/plugin.js
hermes plugins validate .
```

The screenshots show example conversations. MIT licensed.
