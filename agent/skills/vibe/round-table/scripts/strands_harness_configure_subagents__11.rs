use strands_harness::{
    BuiltinToolsConfig, HarnessAgentOptions, SubagentConfig,
    create_harness,
};

let subagent = SubagentConfig::builder().max_depth(1).build();
let tools = BuiltinToolsConfig::builder().subagent(subagent).build();
let _agent = create_harness(
    HarnessAgentOptions::builder().builtin_tools(tools).build(),
)
.await?;
