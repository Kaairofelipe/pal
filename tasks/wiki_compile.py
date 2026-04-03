"""Register the wiki-compile schedule (9 AM daily).

Run:
    python -m tasks.wiki_compile
"""

from agno.scheduler import ScheduleManager

from db import get_postgres_db

mgr = ScheduleManager(get_postgres_db())

schedule = mgr.create(
    name="wiki-compile",
    cron="0 9 * * *",
    endpoint="/teams/pal/runs",
    payload={
        "message": (
            "Compile any new raw sources into the wiki.\n"
            "1. Check the manifest for uncompiled documents.\n"
            "2. For each uncompiled document, read it, write summaries and concept articles.\n"
            "3. Update the wiki index and state.\n"
            "4. Mark compiled documents in the manifest.\n\n"
            "If there are no new documents, just confirm the wiki is up to date."
        ),
    },
    timezone="America/New_York",
    description="Daily wiki compilation — process new raw sources into articles",
    if_exists="update",
)

print(f"Schedule ready: {schedule.name} (next run: {schedule.next_run_at})")
