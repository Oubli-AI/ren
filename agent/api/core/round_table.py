"""Squad's round table: who sits at it, where they stand and the evidence they bring.

An agent prepares the table from the checked research with ``prepare_round_table``; the live room (``agent/rooms``)
seats the moderator and the experts from it. Custom tool: it only checks and saves the table.
"""

from __future__ import annotations

from pathlib import Path
from typing import Final

from pydantic import BaseModel, Field
from strands import tool
from strands.types.tools import AgentTool

from agent.api.core.formation import JsonDict, inline_schema
from agent.api.core.podcast import Speaker, speakers_problem

FOLDER: Final[str] = "round_table"
TABLE_JSON: Final[str] = f"{FOLDER}/table.json"
TRANSCRIPT: Final[str] = f"{FOLDER}/transcript.json"

ROUND_TABLE_NOTE: Final[str] = (
    "Prepare a round table from the checked research with `prepare_round_table`: a moderator and two or more experts who "
    "hold different positions the evidence can support, the questions they take up, and the evidence behind their "
    "points. Oubli holds it as a live room, where the user and the people they invite listen, speak and are answered."
)


class Expert(Speaker):
    position: str = Field(description="Where they stand on the topic, and why.")


class Evidence(BaseModel):
    """One checked finding anyone at the table can point to."""

    id: str = Field(description="A short name, unique at this table.")
    claim: str = Field(description="What the source shows.")
    source: str = Field(description="The source's title.")
    url: str = Field("", description="The source's address.")


class RoundTable(BaseModel):
    topic: str = Field(min_length=1)
    moderator: Speaker
    experts: list[Expert]
    questions: list[str] = Field(description="What the table takes up, in order.")
    evidence: list[Evidence]


def read_table(workspace: Path) -> RoundTable | None:
    path = workspace / TABLE_JSON
    return RoundTable.model_validate_json(path.read_text(encoding="utf-8")) if path.is_file() else None


def prepare_round_table_tool(workspace: Path) -> AgentTool:
    """``prepare_round_table``, saving into one run's workspace."""

    @tool(inputSchema=inline_schema(RoundTable))
    def prepare_round_table(
        topic: str, moderator: Speaker, experts: list[Expert], questions: list[str], evidence: list[Evidence],
    ) -> JsonDict:
        """Save the round table: its moderator, its experts and their positions, its questions and its evidence."""
        table = RoundTable.model_validate({"topic": topic, "moderator": moderator, "experts": experts,
                                           "questions": questions, "evidence": evidence})
        problem = speakers_problem([table.moderator, *table.experts])
        if problem is None and len(table.experts) < 2:
            problem = "There are two or more experts."
        if problem is None and len({item.id for item in table.evidence}) != len(table.evidence):
            problem = "Every piece of evidence needs its own id."
        if problem is not None:
            raise ValueError(problem)
        (workspace / FOLDER).mkdir(parents=True, exist_ok=True)
        (workspace / TABLE_JSON).write_text(table.model_dump_json(indent=1), encoding="utf-8")
        return {"status": "success", "content": [{"text": f"The round table is ready: {workspace / TABLE_JSON}."}]}

    return prepare_round_table
