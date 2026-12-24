#[strands::tool(description = "Process and respond to research-related queries requiring \
                   factual information.")]
async fn research_assistant(
    /// A research question requiring factual information.
    query: String,
) -> Result<String, strands::ToolError> {
    let mut agent = strands::Agent::builder()
        .system_prompt(
            "You are a specialized research assistant. Focus only on providing\n\
             factual, well-sourced information in response to research questions.\n\
             Always cite your sources when possible.",
        )
        .printer(false)
        .build()
        .map_err(strands::ToolError::new)?;
    let response = agent.invoke(query).await.map_err(strands::ToolError::new)?;
    Ok(response.to_string())
}
