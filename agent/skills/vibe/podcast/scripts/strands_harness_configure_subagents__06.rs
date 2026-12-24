use strands_harness::{
    BuiltinToolsConfig, HarnessAgentOptions, create_harness,
};

let tools = BuiltinToolsConfig::builder().subagent(false).build();
let _agent = create_harness(
    HarnessAgentOptions::builder().builtin_tools(tools).build(),
)
.await?;
