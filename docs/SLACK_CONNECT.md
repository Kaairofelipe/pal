# Connecting Pal to Slack

Slack gives Pal two capabilities:
1. **Receiving messages** — users interact with Pal via DMs, @mentions, and thread replies.
2. **Sending messages** — Pal posts to channels proactively (scheduled task results) or on request.

Each Slack thread maps to a session ID, so every thread gets its own conversation context.

## Prerequisites

- Pal running locally (`docker compose up -d --build`)
- A Slack workspace where you can install apps

## Step 1: Get a Public URL

Slack needs a public URL to send events to Pal.

**Local development** — use [ngrok](https://ngrok.com/download/mac-os):

```sh
ngrok http 8000
```

Copy the `https://` URL (e.g., `https://abc123.ngrok-free.app`). This is your base URL.

**Production** — use your deployed URL (e.g., `https://pal.example.com`).

## Step 2: Create a Slack App

1. Go to [api.slack.com/apps](https://api.slack.com/apps)
2. Click **Create New App → From scratch**
3. Name it (e.g., `Pal`) and select your workspace

## Step 3: Configure Bot Permissions

1. Go to **OAuth & Permissions** in the sidebar
2. Under **Bot Token Scopes**, add:
   - `app_mentions:read` — respond when mentioned
   - `chat:write` — post messages
   - `chat:write.public` — post to public channels without joining
   - `im:history` — read DM history
   - `im:read` — view DMs
   - `im:write` — send DMs
   - `channels:read` — list public channels

## Step 4: Install to Workspace

1. Go to **Install App** in the sidebar (or top of OAuth & Permissions)
2. Click **Install to Workspace**
3. Authorize the requested permissions
4. Copy the **Bot User OAuth Token** (`xoxb-...`)

## Step 5: Get the Signing Secret

1. Go to **Basic Information** in the sidebar
2. Under **App Credentials**, copy the **Signing Secret**

## Step 6: Configure Event Subscriptions

1. Go to **Event Subscriptions** in the sidebar
2. Toggle **Enable Events**
3. Set the **Request URL** to: `{your-base-url}/slack/events`
   - Example: `https://abc123.ngrok-free.app/slack/events`
4. Wait for Slack to verify the endpoint (Pal must be running)
5. Under **Subscribe to bot events**, add:
   - `app_mention`
   - `message.im`
   - `message.channels`
   - `message.groups`
6. Click **Save Changes**

## Step 7: Enable App Home

1. Go to **App Home** in the sidebar
2. Under **Show Tabs**, enable **Messages Tab**
3. Check **Allow users to send Slash commands and messages from the messages tab**

## Step 8: Add Credentials and Restart

Add to your `.env`:

```env
SLACK_TOKEN="xoxb-your-bot-token"
SLACK_SIGNING_SECRET="your-signing-secret"
```

Restart Pal:

```sh
docker compose up -d --build
```

## Verify

- **DM**: Open a direct message to the Pal bot and send a message.
- **Channel**: @mention Pal in any channel (e.g., `@Pal what's on my calendar?`).
- **Thread**: Reply in a thread — Pal continues the conversation with full context.

## Updating Permissions

After changing scopes or event subscriptions, go to **Install App** and click **Reinstall to Workspace** to apply the new permissions.

## How It Works

Pal uses [Agno's Slack interface](https://docs.agno.com) which handles:

- **Event verification**: Validates the signing secret on every incoming event.
- **Message routing**: Bot mentions, DMs, channel messages, and group messages all route to the Pal agent.
- **Thread sessions**: Each Slack thread timestamp becomes a session ID. Thread replies reuse the same session context without needing to @mention again.
- **Streaming**: Responses stream to Slack in real time.

The Slack interface is registered conditionally in `app/main.py` — only when both `SLACK_TOKEN` and `SLACK_SIGNING_SECRET` are set. Without these, Pal runs without Slack and SlackTools are not loaded.

### Slack Channel for Scheduled Tasks

Scheduled tasks (daily briefing, inbox digest, weekly review, learning summary) post results to `#pal-updates` by default. Create this channel in your workspace, or update the channel name in the task prompts under `tasks/`.

### SlackTools vs Slack Interface

Two separate things:
- **Slack Interface** (`app/main.py`): Receives incoming events from Slack. Requires both `SLACK_TOKEN` and `SLACK_SIGNING_SECRET`.
- **SlackTools** (`pal/agent.py`): Lets the agent send messages to channels. Requires only `SLACK_TOKEN`. Enabled tools: `send_message`, `list_channels`.
