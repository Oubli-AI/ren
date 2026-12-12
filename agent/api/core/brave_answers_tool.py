"""The process-wide ``BraveAnswersClient`` (Brave Answers, ``POST /chat/completions``) for the Search page."""

from __future__ import annotations

from agent.api.core.brave_search import BraveAnswersClient

_CLIENT: BraveAnswersClient | None = None


def answers_client() -> BraveAnswersClient:
    """Process-wide client (one 2 req/s bucket for the whole API, matching the plan policy)."""
    global _CLIENT
    if _CLIENT is None:
        _CLIENT = BraveAnswersClient()
    return _CLIENT


def set_answers_client(client: BraveAnswersClient | None) -> None:
    """Test seam."""
    global _CLIENT
    _CLIENT = client
