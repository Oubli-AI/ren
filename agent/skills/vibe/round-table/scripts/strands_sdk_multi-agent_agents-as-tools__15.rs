#[strands::tool(description = "Handle product recommendation queries by suggesting \
                   appropriate products.")]
async fn product_recommendation_assistant(
    /// A product inquiry with user preferences.
    query: String,
) -> Result<String, strands::ToolError> {
    let mut agent = strands::Agent::builder()
        .system_prompt(
            "You are a specialized product recommendation assistant.\n\
             Provide personalized product suggestions based on user preferences.",
        )
        .printer(false)
        .build()
        .map_err(strands::ToolError::new)?;
    let response = agent.invoke(query).await.map_err(strands::ToolError::new)?;
    Ok(response.to_string())
}

#[strands::tool(description = "Create travel itineraries and provide travel advice.")]
async fn trip_planning_assistant(
    /// A travel planning request with destination and preferences.
    query: String,
) -> Result<String, strands::ToolError> {
    let mut agent = strands::Agent::builder()
        .system_prompt(
            "You are a specialized travel planning assistant.\n\
             Create detailed travel itineraries based on user preferences.",
        )
        .printer(false)
        .build()
        .map_err(strands::ToolError::new)?;
    let response = agent.invoke(query).await.map_err(strands::ToolError::new)?;
    Ok(response.to_string())
}
