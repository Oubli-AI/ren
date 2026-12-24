use strands::Agent;
use strands_harness::{HarnessAgentOptions, create_harness};

let researcher = Agent::builder()
    .name("researcher")
    .description("Returns a concise, sourced research summary.")
    .system_prompt("Research the topic and cite each source.")
    .build()?;
let _agent = create_harness(
    HarnessAgentOptions::builder().tools([researcher]).build(),
)
.await?;
