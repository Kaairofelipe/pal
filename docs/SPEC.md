# Pal Specification

Pal is a personal context-agent that learns how you work.

It navigates heterogeneous data sources — files, email, calendar, SQL, and web — using each source's native query interface. A learning loop ties it together: every interaction improves the next one.

## Architecture

```
AgentOS (app/main.py)  [scheduler=True, tracing=True]
 ├── FastAPI / Uvicorn (port 8000)
 ├── Slack Interface (optional, thread-based sessions)
 └── Pal Agent (pal/agent.py)
     ├─ Model: GPT-5.4 (OpenAI)
     ├─ SQLTools         → PostgreSQL (pal_* tables)
     ├─ FileTools        → context/ directory
     ├─ MCPTools         → Exa web search
     ├─ update_knowledge → custom tool (pal/tools.py)
     ├─ SlackTools       → Slack channels (optional)
     ├─ GmailTools       → Gmail (optional)
     └─ CalendarTools    → Google Calendar (optional)

     Knowledge:  pal_knowledge  (metadata map — where things are)
     Learnings:  pal_learnings  (retrieval patterns — how to navigate)
```

**Infrastructure:**
- **Framework**: [Agno](https://docs.agno.com) (agents, knowledge, tools, orchestration)
- **Model**: OpenAI GPT-5.4 via `OpenAIResponses`
- **Database**: PostgreSQL 18 with pgvector (hybrid vector + keyword search)
- **Embeddings**: `text-embedding-3-small`
- **Container**: Docker + Docker Compose
- **Language**: Python 3.12+, managed with `uv`

## Core Capabilities

### 1. Context Navigation

Pal classifies user intent, then routes to the right data sources:

| Intent | Sources | Behavior |
|--------|---------|----------|
| `capture` | SQL | Insert, confirm, done |
| `retrieve` | SQL + Files + Knowledge | Query, present results |
| `connect` | SQL + Files + Gmail + Calendar | Multi-source synthesis |
| `research` | Exa (+ SQL to save) | Search, summarize, optionally save |
| `file_read` / `file_write` | Files | Read or write context directory |
| `email_read` / `email_draft` | Gmail + Files (voice) | Search/read or draft |
| `calendar_read` / `calendar_write` | Calendar | View schedule or create events |
| `organize` | SQL | Propose restructuring, execute on confirmation |
| `meta` | Knowledge + Learnings | Questions about Pal itself |

Requests can have multiple intents. "Draft a reply to Sarah's email about Project X" = `email_read` + `retrieve` + `email_draft`.

### 2. Execution Loop

Every interaction follows five steps:

1. **Classify** — Determine intent from the user request.
2. **Recall** — Search knowledge (routing metadata), learnings (patterns + corrections), and files (structure).
3. **Read** — Pull from identified sources in the order informed by learnings.
4. **Act** — Execute tool calls (SQL inserts, file writes, email drafts, Slack posts).
5. **Learn** — Save discoveries, retrieval strategies, and patterns for next time.

### 3. Dual Knowledge System

Two vector-backed stores serve different purposes:

- **`pal_knowledge`** — Metadata index (routing layer). Stores where things live: file manifests (`File:`), table schemas (`Schema:`), source capabilities (`Source:`), cross-source discoveries (`Discovery:`). Never stores raw content.
- **`pal_learnings`** — Operational memory. Stores what works: retrieval strategies (`Retrieval:`), recurring patterns (`Pattern:`), explicit user corrections (`Correction:`). Corrections always take priority.

Both use PgVector with hybrid search (vector + keyword).

### 4. Context Directory

The `context/` directory is Pal's primary document store, read on demand via FileTools:

```
context/
├── about-me.md             # User background, goals, active projects
├── preferences.md          # Working-style config, file conventions, scheduled tasks
├── voice/                  # Writing tone guides per channel
│   ├── email.md
│   ├── linkedin-post.md
│   ├── x-post.md
│   ├── slack-message.md
│   └── document.md
├── templates/              # Document scaffolds Pal fills per use
│   ├── meeting-notes.md
│   ├── weekly-review.md
│   └── project-brief.md
├── meetings/               # Saved meeting notes and weekly reviews
└── projects/               # Project briefs and docs
```

- **User → Pal**: Place voice guidelines, preferences, templates, and references. Pal reads them to shape behavior.
- **Pal → User**: Pal writes summaries, exports, and generated documents back.
- Files are NOT vector-indexed. Edits are reflected immediately without reindexing.
- File deletion is disabled at the code level.

### 5. SQL Data Store

Structured user data lives in PostgreSQL under the `pal` schema:

- Tables are created on demand by the agent (notes, people, projects, decisions).
- Schema conventions: `pal_` prefix, `id SERIAL PRIMARY KEY`, `user_id TEXT NOT NULL`, `created_at TIMESTAMP DEFAULT NOW()`, `TEXT` types, `TEXT[]` for tags.
- All queries scoped to `user_id` — hard security boundary.
- Tags are the cross-table connector (e.g., `['sarah', 'project-x']`).

### 6. Email (Gmail)

- Search, read threads, create drafts, manage labels.
- **Send is disabled at the code level.** Always creates drafts: "Draft created in Gmail. Review and send when ready."
- Reads voice guide (`context/voice/email.md`) before drafting.
- Requires: `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_PROJECT_ID`.

### 7. Calendar (Google Calendar)

- View schedule, create events, update events, find available slots.
- Personal events (no external attendees): created freely.
- Events with external attendees: always requires user confirmation.
- Requires: same three Google credentials as Gmail.

### 8. Slack

Two capabilities:
1. **Receiving messages** — Users interact with Pal via DMs, @mentions in channels, and thread replies. Each Slack thread gets its own session context.
2. **Sending messages** — Pal posts to channels proactively (scheduled task results to `#pal-updates`) or when the user asks.

Requires: `SLACK_TOKEN` + `SLACK_SIGNING_SECRET`.

### 9. Web Research (Exa)

- Web search via Exa MCP server (always loaded).
- Search, summarize, present. Optionally save findings to SQL or files.
- `EXA_API_KEY` is optional — enables authenticated access.

### 10. Scheduled Tasks

Five automated tasks on cron schedules (all times `America/New_York`):

| Task | Schedule | Description |
|------|----------|-------------|
| Context Refresh | Daily 8 AM | Re-indexes context files into the knowledge map |
| Daily Briefing | Weekdays 8 AM | Morning briefing — calendar, emails, priorities |
| Inbox Digest | Weekdays 12 PM | Midday email digest |
| Learning Summary | Monday 10 AM | Weekly summary of the learning system |
| Weekly Review | Friday 5 PM | End-of-week review draft |

Each task posts results to Slack (if configured). The scheduler polls PostgreSQL for due schedules and calls `/agents/pal/runs`.

### 11. Learning Over Time

Pal improves with use:
- Discovers which sources contain which data → saves `Discovery:` entries.
- Learns which retrieval strategies work → saves `Retrieval:` entries.
- Observes user patterns → saves `Pattern:` entries.
- Accepts corrections → saves `Correction:` entries (highest priority, always wins).

Learnings are deduplicated (search before save) and dated. When learnings conflict, most recent wins. Corrections always win.

## Agent Configuration

| Option | Value |
|--------|-------|
| `id` | `pal` |
| `model` | `gpt-5.4` (OpenAI) |
| `knowledge` | `pal_knowledge` (PgVector, hybrid search) |
| `learning` | `LearningMachine` with `LearningMode.AGENTIC` |
| `enable_agentic_memory` | `True` |
| `search_past_sessions` | `True` (5 sessions) |
| `num_history_runs` | `10` |
| `markdown` | `True` |

## Tools

### Always On
| Tool | Source | Capabilities |
|------|--------|-------------|
| `SQLTools` | PostgreSQL (`pal` schema) | Full CRUD on `pal_*` tables |
| `FileTools` | `context/` directory | Read, write, list, search (no delete) |
| `MCPTools` | Exa MCP server | Web search |
| `update_knowledge` | Custom (`pal/tools.py`) | Save metadata to `pal_knowledge` |

### Conditional (activated by env vars)
| Tool | Requires | Capabilities |
|------|----------|-------------|
| `SlackTools` | `SLACK_TOKEN` | `send_message`, `list_channels` |
| `GmailTools` | 3 Google vars | Search, read, draft, labels (no send) |
| `GoogleCalendarTools` | 3 Google vars | View, create, update, delete events |

## Governance

1. **No external side effects without confirmation.** Calendar events with attendees, messages to others — always confirm first.
2. **Personal events are free.** No external attendees = no confirmation needed.
3. **No file deletion.** Disabled at the code level.
4. **No email sending.** Send tools excluded. Always create drafts.
5. **No cross-user data access.** All queries scoped to `user_id`.

## Interfaces

| Interface | How It Works |
|-----------|-------------|
| **Web UI** | Connect via [os.agno.com](https://os.agno.com) → Add OS → Local → `http://localhost:8000` |
| **Slack** | DMs, @mentions, thread replies → each thread = session |
| **API** | FastAPI at `http://localhost:8000/docs` |
| **CLI** | `python -m pal.agent` (runs test cases) |

## File Structure

```
pal/
├── app/
│   ├── main.py              # AgentOS entry point, Slack interface, scheduler
│   └── config.yaml          # Quick prompts for web UI
├── pal/
│   ├── agent.py             # Pal agent definition, instructions, tools, knowledge
│   ├── tools.py             # Custom update_knowledge tool
│   └── paths.py             # Shared path constants
├── db/
│   ├── session.py           # PostgreSQL connection, knowledge base setup
│   ├── url.py               # DB URL builder from env vars
│   └── __init__.py          # Public exports
├── context/                 # User-facing documents (read/write on demand)
│   ├── about-me.md
│   ├── preferences.md
│   ├── voice/               # Tone guides per channel
│   ├── templates/           # Document scaffolds
│   ├── meetings/            # Saved meeting notes
│   ├── projects/            # Project briefs
│   └── load_context.py      # Bootstrap knowledge base with file metadata
├── tasks/                   # Scheduled task definitions
│   ├── daily_briefing.py
│   ├── inbox_digest.py
│   ├── weekly_review.py
│   ├── context_refresh.py
│   └── learning_summary.py
├── evals/                   # Tests
│   └── test_load_context.py
├── scripts/                 # Dev/deploy utilities
│   ├── entrypoint.sh
│   ├── google_auth.py
│   ├── format.sh
│   └── validate.sh
├── docs/                    # Documentation
│   ├── SPEC.md
│   ├── SLACK_CONNECT.md
│   ├── GOOGLE_AUTH.md
│   ├── TEST_CASES.md
│   └── KNOWLEDGE_BASE.md
├── compose.yaml             # Docker Compose (pal-api + pal-db)
├── Dockerfile               # Container build
├── pyproject.toml           # Dependencies (Python 3.12+, uv)
├── requirements.txt         # Pinned deps
├── example.env              # Configuration template
├── README.md                # User-facing docs
└── AGENTS.md                # Developer/agent reference
```

## Storage

| Layer | What Goes There |
|-------|----------------|
| PostgreSQL `pal_knowledge` | Metadata index (file manifests, schemas, discoveries) — vector embeddings |
| PostgreSQL `pal_learnings` | Operational memory (retrieval patterns, corrections) — vector embeddings |
| PostgreSQL `pal_contents` | Agent session data |
| PostgreSQL `pal.*` tables | User data (notes, people, projects, decisions) — SQL |
| `context/` directory | Voice guides, preferences, templates, generated exports — filesystem |

## Design Constraints

1. **Navigation over search.** Each source keeps its native query interface. No flattening into a single vector store.
2. **Metadata in vectors, content on demand.** Knowledge stores routing information, not raw data. Files and SQL are read at query time.
3. **Learning is agentic.** The agent decides what to learn, not a fixed pipeline. Corrections from users always take priority.
4. **Graceful degradation.** Missing credentials disable capabilities with clear fallback messages. No crashes.
5. **Dynamic instructions.** System prompt is assembled at startup based on configured capabilities. Each integration has its own instruction block.
6. **Thread-as-session.** Slack thread timestamps map to session IDs. Each thread is an independent conversation.
