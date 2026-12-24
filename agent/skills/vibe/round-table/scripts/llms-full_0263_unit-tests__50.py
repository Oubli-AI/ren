import json

from livekit.agents import JobContext


def resolve_dial_info(ctx: JobContext) -> dict:
    # In a simulation the scenario supplies the context; in production the job does.
    if sim := ctx.simulation_context():
        return sim.userdata().get("dial_info", {})
    return json.loads(ctx.job.metadata or "{}")

