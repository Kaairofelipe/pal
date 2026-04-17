# Connecting "Mustafa's PAL" (Second Slack Bot)

This guide creates a second Slack app — **"Mustafa's PAL"** — that runs
alongside the primary PAL bot on the same AgentOS.

Both bots route to the same `pal` team, share the same Postgres DB, and
share the same Google OAuth tokens (keyed per Slack user). The only things
that differ are the Slack app identity, the signing secret, and the events
endpoint.

| Thing             | Primary PAL               | Mustafa's PAL                          |
|-------------------|---------------------------|----------------------------------------|
| Events endpoint   | `/slack/events`           | `/mustafas-pal/slack/events`           |
| Env var: token    | `SLACK_TOKEN`             | `MUSTAFAS_PAL_SLACK_TOKEN`             |
| Env var: secret   | `SLACK_SIGNING_SECRET`    | `MUSTAFAS_PAL_SIGNING_SECRET`          |
| Bot display name  | Pal                       | Mustafa's PAL                          |

## Prerequisites

- Primary PAL working (complete `docs/SLACK_CONNECT.md` first)
- Google OAuth configured (`GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_PROJECT_ID`)
- A public URL for PAL (ngrok for local, deployed URL for prod)

## Step 1: Public URL

```sh
ngrok http 8000
```

Copy the `https://` URL. We'll call it `$PUBLIC_URL` below.

## Step 2: Create the Slack App

### Option A — Slack CLI (recommended)

```sh
brew install slack
slack login
slack app create --manifest docs/mustafas-pal-manifest.json
```

Replace `YOUR_URL_HERE` in the manifest with `$PUBLIC_URL` before running.

### Option B — api.slack.com UI

1. Go to [api.slack.com/apps](https://api.slack.com/apps)
2. **Create New App → From a manifest**
3. Pick your workspace
4. Switch to **JSON** and paste the manifest below
5. Replace `YOUR_URL_HERE` with `$PUBLIC_URL`
6. **Create**

### Manifest

```json
{
  "display_information": {
    "name": "Mustafa's PAL",
    "description": "Personal knowledge agent — private variant for Mustafa",
    "background_color": "#2d1a4e"
  },
  "features": {
    "app_home": {
      "home_tab_enabled": false,
      "messages_tab_enabled": true,
      "messages_tab_read_only_enabled": false
    },
    "bot_user": {
      "display_name": "Mustafa's PAL",
      "always_online": true
    }
  },
  "oauth_config": {
    "scopes": {
      "bot": [
        "app_mentions:read",
        "assistant:write",
        "channels:history",
        "channels:read",
        "chat:write",
        "chat:write.customize",
        "chat:write.public",
        "files:read",
        "files:write",
        "groups:history",
        "im:history",
        "im:read",
        "im:write",
        "search:read.public",
        "search:read.files",
        "search:read.users",
        "users:read",
        "users:read.email"
      ]
    }
  },
  "settings": {
    "event_subscriptions": {
      "request_url": "YOUR_URL_HERE/mustafas-pal/slack/events",
      "bot_events": [
        "app_mention",
        "message.channels",
        "message.groups",
        "message.im"
      ]
    },
    "org_deploy_enabled": false,
    "socket_mode_enabled": false,
    "token_rotation_enabled": false
  }
}
```

Note the `request_url` — it ends in `/mustafas-pal/slack/events`, NOT `/slack/events`.
That's what keeps this bot separate from the primary PAL bot.

## Step 3: Install to Workspace

1. In the Slack app settings, go to **Install App**
2. Click **Install to Workspace**
3. Copy the **Bot User OAuth Token** (`xoxb-...`)
4. From **Basic Information → App Credentials**, copy **Signing Secret**

## Step 4: Add to `.env`

```env
MUSTAFAS_PAL_SLACK_TOKEN="xoxb-your-mustafas-pal-token"
MUSTAFAS_PAL_SIGNING_SECRET="your-mustafas-pal-signing-secret"
```

## Step 5: Restart PAL

```sh
docker compose up -d --build
```

Or if running locally:

```sh
python -m app.main
```

## Step 6: Verify

- DM "Mustafa's PAL" in Slack → should respond
- Trigger Google OAuth: "List my emails" → bot replies with an OAuth URL. Click, consent, done.
- Attach a screenshot + ask a question about it → multi-modal input flows to the agent automatically.
- Search Drive: "Find my Q1 planning doc on Drive"
- Search Calendar: "What's on my calendar tomorrow?"

## Capabilities (inherited from primary PAL)

- **Gmail search**: search emails, read threads, navigate labels, download attachments
- **Calendar**: search events, find availability, update events
- **Drive**: search files, read Docs/Sheets/Slides contents
- **Multi-modal input**: images, PDFs, audio attached to Slack messages flow through to the agent
- **Per-user OAuth**: each Slack user authenticates independently; tokens stored in DB keyed by `user_id`

## Troubleshooting

- **"url_verification" challenge fails on Slack-side** — confirm PAL is running and `$PUBLIC_URL/mustafas-pal/slack/events` returns 200 on POST.
- **Bot gets "not_authed" on API calls** — re-copy `MUSTAFAS_PAL_SLACK_TOKEN` from the **Install App** page (not **OAuth & Permissions** → User Token).
- **Google OAuth redirect mismatch** — the OAuth callback uses the same `GOOGLE_CLIENT_ID` as primary PAL, so the redirect URI is shared. No additional Google Cloud Console config needed.
- **Both bots responding to the same message** — only happens if you install both bots to the same channel *and* both are @mentioned. DMs are bot-specific; no collision.
