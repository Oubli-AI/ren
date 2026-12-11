"""Retrieve learned workflows directly via the upstream ``strands_agents_sops`` library."""

from pathlib import Path

from strands.vended_plugins.context_injector import ContextInjector
from strands_agents_sops.utils import expand_sop_paths, load_external_sops


def native_sop_prompt(directory: Path, user_input: str = "", *, name: str = "workflow") -> str:
    """Load and validate the current approved workflow in-process via ``strands_agents_sops``.

    Reads directly from disk on each call using ``strands_agents_sops.utils.load_external_sops``
    so published SOP updates are visible immediately without spawning a stdio MCP subprocess.
    """
    directory = directory.resolve(strict=True)
    if not name or any(character not in "abcdefghijklmnopqrstuvwxyz0123456789-_" for character in name):
        raise ValueError("Invalid native SOP name")
    if not (directory / f"{name}.sop.md").is_file():
        raise ValueError(f"The requested {name}.sop.md is missing")
    sops = load_external_sops(expand_sop_paths(str(directory)))
    matched = next((sop for sop in sops if sop["name"] == name), None)
    if matched is None:
        raise ValueError(f"Unknown prompt: {name}")
    content = matched["content"]
    if not content:
        raise ValueError("The native Agent SOP loader returned an empty prompt")
    return (
        "Run this SOP:\n"
        f'<agent-sop name="{name}">\n'
        "<content>\n"
        f"{content}\n"
        "</content>\n"
        "<user-input>\n"
        f"{user_input}\n"
        "</user-input>\n"
        "</agent-sop>"
    )


def learning_sop_injector() -> ContextInjector:
    """Load the learning SOP in-process and wrap it in Strands' native user-turn ContextInjector."""
    prompt = native_sop_prompt(Path(__file__).parents[2] / "sops", name="learning-a-new-skill")
    return ContextInjector(lambda _context: prompt, trigger="userTurn", name="ron:learning-a-new-skill")
