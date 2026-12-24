use schemars::JsonSchema;
use serde::Deserialize;

#[derive(Deserialize, JsonSchema)]
struct BillingResponse {
    summary: String,
    refund_amount: f64,
}

let billing = strands::Agent::builder()
    .name("billing_expert")
    .description("Answers billing questions: charges, refunds, and invoices.")
    .system_prompt("You handle billing questions with precision.")
    .structured_output_schema::<BillingResponse>()
    .printer(false)
    .build()?;
let billing_tool = billing.as_tool(strands::agent::AgentAsToolOptions::builder().delegate(true).build());
let mut orchestrator = strands::Agent::builder()
    .system_prompt(
        "Route billing questions to billing_expert.\n\
         Answer general questions yourself.",
    )
    .tools([billing_tool])
    .printer(false)
    .build()?;
let result = orchestrator.invoke("Why was I charged twice?").await?;
println!("{result}");
