use strands_harness::{HarnessAgentOptions, create_harness};

let _agent = create_harness(HarnessAgentOptions::builder().skills(false).build()).await?;
