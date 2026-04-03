"""Register the wiki-lint schedule (8 AM Sunday).

Run:
    python -m tasks.wiki_lint
"""

from agno.scheduler import ScheduleManager

from db import get_postgres_db

mgr = ScheduleManager(get_postgres_db())

schedule = mgr.create(
    name="wiki-lint",
    cron="0 8 * * 0",
    endpoint="/teams/pal/runs",
    payload={
        "message": (
            "Run a health check on the wiki.\n"
            "1. Check for contradictions, stale articles, missing concepts.\n"
            "2. Find orphaned and thin articles.\n"
            "3. Suggest research topics and merge candidates.\n"
            "4. Write a lint report to context/wiki/lint-report.md.\n\n"
            "When done, post a summary to the #pal-updates Slack channel."
        ),
    },
    timezone="America/New_York",
    description="Weekly wiki health check — find issues, suggest improvements",
    if_exists="update",
)

print(f"Schedule ready: {schedule.name} (next run: {schedule.next_run_at})")
