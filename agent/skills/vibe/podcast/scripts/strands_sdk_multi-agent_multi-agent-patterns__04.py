from strands import Agent
from strands.hooks import BeforeNodeCallEvent, HookProvider, HookRegistry
from strands.multiagent import GraphBuilder, Status


class SupervisorHook(HookProvider):
    """Logs every handoff and gates the one high-impact node for approval."""

    def __init__(self, app_name: str, gated_node: str) -> None:
        self.app_name = app_name
        self.gated_node = gated_node

    def register_hooks(self, registry: HookRegistry) -> None:
        registry.add_callback(BeforeNodeCallEvent, self.on_node)

    def on_node(self, event: BeforeNodeCallEvent) -> None:
        # 4. Record every handoff: BeforeNodeCallEvent fires before each node runs.
        print(f"[handoff] -> {event.node_id}")

        # 3. Approval gate: pause before the one high-impact node and wait
        #    for a human.
        if event.node_id != self.gated_node:
            return

        approval = event.interrupt(
            f"{self.app_name}-approval",
            reason={"node": event.node_id},
        )
        if approval.strip().lower() != "y":
            # 2. Propagate cancellation: deny the node with a recorded reason
            #    instead of letting it run.
            event.cancel_node = f"Human denied the {event.node_id} step"


researcher = Agent(
    name="researcher",
    system_prompt="You gather sources.",
    callback_handler=None,
)
analyst = Agent(
    name="analyst",
    system_prompt="You analyze the research.",
    callback_handler=None,
)
reviewer = Agent(
    name="reviewer",
    system_prompt="You approve or reject the analysis.",
    callback_handler=None,
)

builder = GraphBuilder()
builder.add_node(researcher, "research")
builder.add_node(analyst, "analysis")
builder.add_node(reviewer, "review")
builder.add_edge("research", "analysis")
builder.add_edge("analysis", "review")
builder.set_entry_point("research")

# 1. Per-node and overall deadlines. A node that exceeds its timeout raises an
#    Exception from the graph call (not caught by the RuntimeError handler
#    below); the execution timeout is checked before each batch of nodes and
#    ends the run with Status.FAILED.
builder.set_node_timeout(60)        # each node must finish within 60s
builder.set_execution_timeout(300)  # the whole graph within 5 minutes

# Gate the high-impact "review" node behind human approval.
builder.set_hook_providers([SupervisorHook("myapp", gated_node="review")])

graph = builder.build()

# Interrupt/resume loop: the graph pauses at the approval gate and resumes
# only after the human answers.
try:
    result = graph("Research, analyze, and review the Q4 incident")
    while result.status == Status.INTERRUPTED:
        responses = []
        for interrupt in result.interrupts:
            if interrupt.name == "myapp-approval":
                node = interrupt.reason["node"]
                answer = input(f"Approve the {node} step? (y/N): ")
                responses.append({
                    "interruptResponse": {
                        "interruptId": interrupt.id,
                        "response": answer,
                    },
                })
        result = graph(responses)
except RuntimeError as error:
    # 2. A cancelled node raises with its recorded reason and the run ends FAILED.
    print(f"Stopped: {error} (status: {graph.state.status})")
else:
    print(f"Status: {result.status}")
    print(f"Execution order: {[node.node_id for node in result.execution_order]}")
