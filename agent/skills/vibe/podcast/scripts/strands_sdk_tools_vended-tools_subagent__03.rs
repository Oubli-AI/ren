use strands::Agent;
use strands::vended_tools::subagent::subagent;

fn agent() -> strands::Result<Agent> {
    Agent::builder()
        .system_prompt("You are a manager.")
        .tools([subagent()])
        .printer(false)
        .build()
}
