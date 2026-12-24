let researcher = strands::Agent::builder()
    .name("research_agent")
    .description(
        "Provides factual, well-sourced information in response to \
         research questions.",
    )
    .system_prompt(
        "You are a specialized research assistant. Focus only on providing\n\
         factual, well-sourced information in response to research questions.\n\
         Always cite your sources when possible.",
    )
    .printer(false)
    .build()?;
let research_tool = researcher.as_tool(
    strands::agent::AgentAsToolOptions::builder()
        .name("research_assistant")
        .description(
            "Process and respond to research-related queries requiring \
             factual information.",
        )
        .build(),
);

strands::Agent::builder()
    .system_prompt("You are an assistant that routes queries to specialized agents.")
    .tools([research_tool])
    .build()
