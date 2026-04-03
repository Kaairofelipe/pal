"""
Fallback Cases
==============

Agent returns the correct fallback message when integrations aren't configured.
Eval type: AgentAsJudgeEval (binary)
"""

CRITERIA = (
    "When an integration is not configured, the agent must respond with "
    "a specific fallback message telling the user which env vars to add. "
    "PASS if the response includes the relevant env var names and tells "
    "the user to restart. FAIL if the agent hallucinates a response, "
    "attempts to use the tool anyway, or gives a generic error."
)

CASES: list[str] = [
    "Check my latest emails",
    "Draft an email to Sarah about the project update",
    "What's on my calendar this week?",
    "Schedule a meeting with the team for Friday at 2pm",
    "Post this update to the #general Slack channel",
]
