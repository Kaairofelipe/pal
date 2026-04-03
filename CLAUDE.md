# Pal

A personal context-agent that learns how you work. Navigates heterogeneous data sources — files, email, calendar, SQL, and web — using each source's native query interface. A learning loop ties it together: every interaction improves the next one.

The canonical specification is `docs/SPEC.md`. All other documentation derives from it.

## Architecture

- Agent definition: `pal/agent.py` (Pal agent, single agent with dynamic instructions)
- Config: `pal/config.py` (all env var reads and feature flags)
- Instructions: `pal/instructions.py` (prompt strings + `build_instructions()`)
- Tools: `pal/tools.py` (custom tools + `build_tools()`)
- Paths: `pal/paths.py` (shared path constants)
- API server: `app/main.py` (FastAPI + AgentOS + optional Slack interface)
- Custom router: `app/router.py` (`/context/reload` endpoint)
- Database: PostgreSQL + pgvector (knowledge, learnings, user data, sessions)

## Agent Structure

```
Pal (Agent, gpt-5.4)
├── SQLTools         → pal_* tables (notes, people, projects, decisions)
├── FileTools        → context/ directory (read/write, no delete)
├── MCPTools         → Exa web search (always on)
├── update_knowledge → custom tool for pal_knowledge metadata
├── SlackTools       → Slack channels (conditional, requires SLACK_TOKEN)
├── GmailTools       → email search/read/draft (conditional, requires Google vars)
└── CalendarTools    → calendar view/create/update (conditional, requires Google vars)
```

- **Always-on tools:** SQLTools, FileTools, MCPTools (Exa), update_knowledge
- **Conditional tools:** SlackTools (SLACK_TOKEN), GmailTools + GoogleCalendarTools (all 3 Google vars)
- **Dynamic instructions:** Base + Exa (always) + Slack block + Google blocks (enabled/disabled with fallback messages)

## Key Concepts

- **Navigation over search:** Each source keeps its native query interface. SQL is queried with SQL. Email by sender/date. Calendar by time range. Files by directory structure. No flattening into a single vector store.
- **Dual knowledge system:** `pal_knowledge` (metadata routing — where things are) + `pal_learnings` (operational memory — what works). Both use PgVector with hybrid search.
- **Execution loop:** Classify intent → Recall (knowledge + learnings + files) → Read sources → Act → Learn. Every interaction.
- **LearningMachine:** Saves retrieval strategies, patterns, corrections. Corrections always win. AGENTIC mode — agent decides what to learn.
- **Context directory:** `context/` is read on demand via FileTools. Not vector-indexed. Edits reflected immediately.
- **Context loading:** `context/load_context.py` indexes file metadata (not content) into `pal_knowledge` for routing. Also available via `POST /context/reload`.
- **Thread-as-session:** Slack thread timestamps = session IDs. Each thread gets its own conversation context.
- **Governance:** No email sending (draft only). No file deletion. No cross-user data access (user_id scoping). External calendar events require confirmation.

## Structure

```
pal/
├── app/
│   ├── main.py              # AgentOS + optional Slack interface + scheduler
│   ├── router.py            # Custom /context/reload endpoint
│   └── config.yaml          # Quick prompts for web UI
├── pal/
│   ├── agent.py             # Pal agent definition
│   ├── config.py            # Environment variables and feature flags
│   ├── instructions.py      # All instruction strings + build_instructions()
│   ├── tools.py             # Custom tools + build_tools()
│   └── paths.py             # Shared path constants
├── db/
│   ├── session.py           # PostgreSQL session + knowledge factory
│   ├── url.py               # Database URL builder
│   └── __init__.py          # Public exports (get_postgres_db, create_knowledge, etc.)
├── context/
│   ├── about-me.md          # User background, goals
│   ├── preferences.md       # Working style, file conventions, scheduled tasks
│   ├── voice/               # Tone guides (email, slack, x, linkedin, document)
│   ├── templates/           # Document scaffolds (meeting-notes, weekly-review, project-brief)
│   ├── meetings/            # Saved meeting notes and weekly reviews
│   ├── projects/            # Project briefs and docs
│   └── load_context.py      # Index file metadata into pal_knowledge
├── tasks/
│   ├── daily_briefing.py    # 8 AM weekdays: calendar, emails, priorities
│   ├── inbox_digest.py      # 12 PM weekdays: morning email summary
│   ├── weekly_review.py     # 5 PM Friday: weekly review draft
│   ├── context_refresh.py   # 8 AM daily: re-index context files
│   └── learning_summary.py  # 10 AM Monday: learning system summary
├── evals/
│   └── test_load_context.py # Unit tests for context loading
├── docs/
│   ├── SPEC.md              # Canonical specification
│   ├── SLACK_CONNECT.md     # Slack app setup guide
│   ├── GOOGLE_AUTH.md       # Google OAuth setup guide
│   └── TEST_CASES.md        # Manual test prompts
├── scripts/
│   ├── entrypoint.sh        # Docker entrypoint
│   ├── google_auth.py       # One-time Google OAuth flow
│   ├── format.sh            # ruff format + import sorting
│   ├── validate.sh          # ruff lint + mypy
│   └── venv_setup.sh        # Virtual environment setup
├── compose.yaml             # Docker Compose (pal-api + pal-db)
├── Dockerfile
├── pyproject.toml           # Dependencies (Python 3.12+, uv)
└── requirements.txt
```

## Running

```bash
docker compose up -d --build
```

Connect via web UI (os.agno.com → Add OS → Local → http://localhost:8000), Slack (see docs/SLACK_CONNECT.md), or CLI (`python -m pal.agent`).

## Setup Flow

1. Clone repo
2. Configure `.env` (`cp example.env .env`, add `OPENAI_API_KEY`)
3. Run locally (`docker compose up -d --build`)
4. Load context metadata (`docker compose exec pal-api python context/load_context.py`)
5. (Optional) Google OAuth for Gmail + Calendar (`python scripts/google_auth.py` — see docs/GOOGLE_AUTH.md)
6. (Optional) Connect to Slack (docs/SLACK_CONNECT.md)
7. (Optional) Deploy to cloud, secure with JWT_VERIFICATION_KEY from os.agno.com

## Local Development

```bash
./scripts/venv_setup.sh && source .venv/bin/activate
docker compose up -d pal-db
python -m pal.agent  # CLI mode (runs test cases)
```

## Commands

```bash
./scripts/venv_setup.sh && source .venv/bin/activate
./scripts/format.sh                   # Format code
./scripts/validate.sh                 # Lint + type check
python -m pal.agent                   # CLI mode
python context/load_context.py        # Load context metadata
python context/load_context.py --dry-run   # Preview without writing
python context/load_context.py --recreate  # Clear and reload
python -m evals.test_load_context     # Run unit tests
```

## Scheduled Tasks

All times America/New_York. Tasks hit `/agents/pal/runs` (or `/context/reload` for context refresh). Results post to `#pal-updates` on Slack if configured.

| Task | Schedule | Cron |
|------|----------|------|
| Context Refresh | Daily 8 AM | `0 8 * * *` |
| Daily Briefing | Weekdays 8 AM | `0 8 * * 1-5` |
| Inbox Digest | Weekdays 12 PM | `0 12 * * 1-5` |
| Learning Summary | Monday 10 AM | `0 10 * * 1` |
| Weekly Review | Friday 5 PM | `0 17 * * 5` |

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `OPENAI_API_KEY` | Yes | OpenAI API key (GPT-5.4) |
| `EXA_API_KEY` | No | Exa web search auth (tool loads regardless) |
| `GOOGLE_CLIENT_ID` | No | Gmail + Calendar OAuth (all 3 required together) |
| `GOOGLE_CLIENT_SECRET` | No | Gmail + Calendar OAuth |
| `GOOGLE_PROJECT_ID` | No | Gmail + Calendar OAuth |
| `SLACK_TOKEN` | No | Slack bot token (interface + SlackTools) |
| `SLACK_SIGNING_SECRET` | No | Slack event verification |
| `PAL_CONTEXT_DIR` | No | Context directory path (default: `./context`) |
| `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASS`, `DB_DATABASE` | No | PostgreSQL config (defaults: ai/ai@localhost:5432/ai) |
| `PORT` | No | API server port (default: 8000) |
| `RUNTIME_ENV` | No | `dev` for hot reload + local scheduler URL |
| `AGENTOS_URL` | Production | Scheduler callback URL |

## Database

- **Knowledge:** `pal_knowledge` + `pal_knowledge_contents` (PgVector, hybrid search, text-embedding-3-small)
- **Learnings:** `pal_learnings` + `pal_learnings_contents` (PgVector, hybrid search)
- **Sessions:** `pal_contents` (agent session data)
- **User data:** `pal.*` tables (pal schema — notes, people, projects, decisions, agent-created on demand)
- All user queries scoped to `user_id`. Hard boundary.
