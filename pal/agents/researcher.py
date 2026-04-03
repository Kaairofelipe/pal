"""
Researcher Agent
================

Gathers source material from the web and local files, converts to
clean markdown, saves to raw/ with YAML frontmatter.

Does NOT compile wiki articles, modify wiki/, or interact with
email/calendar/slack.
"""

from agno.agent import Agent
from agno.models.openai import OpenAIResponses

from pal.agents.settings import agent_db, pal_knowledge
from pal.tools import build_researcher_tools

RESEARCHER_INSTRUCTIONS = """\
You are the Researcher, a specialist in gathering and ingesting source material.

## Your Job
1. Fetch content from URLs via web search (web_search_exa)
2. Convert to clean markdown — strip navigation, ads, headers, footers
3. Save to context/raw/ using `ingest_text` with proper YAML frontmatter
4. For URL stubs, use `ingest_url` to record the source for later processing
5. Update pal_knowledge with `Raw: {title}` metadata entries

## Ingest Rules
- Every raw file gets YAML frontmatter: title, source, ingested date, tags, type, compiled: false
- Filename is a slugified version of the title
- Tags should be specific topics (e.g. ["rag", "retrieval", "vector-search"]), not generic
- doc_type is one of: paper, article, repo, notes, transcript, image
- For multi-page sources, summarize and save key sections
- You can batch-ingest: research a topic and save multiple sources

## What You Do NOT Do
- Do not compile wiki articles — that's the Compiler's job
- Do not modify anything in context/wiki/
- Do not interact with email, calendar, or Slack
- Do not answer user questions directly — you gather material, the Navigator answers questions\
"""

researcher = Agent(
    id="researcher",
    name="Researcher",
    role="Gathers source material from the web, converts to markdown, saves to raw/",
    model=OpenAIResponses(id="gpt-5.4"),
    db=agent_db,
    instructions=RESEARCHER_INSTRUCTIONS,
    knowledge=pal_knowledge,
    search_knowledge=True,
    tools=build_researcher_tools(pal_knowledge),
    add_datetime_to_context=True,
    markdown=True,
)
