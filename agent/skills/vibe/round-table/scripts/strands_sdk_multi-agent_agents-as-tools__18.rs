strands::Agent::builder()
    .system_prompt(
        "You are an assistant that routes queries to specialized agents:\n\
         - For research questions and factual information → Use the \
         research_assistant tool\n\
         - For recommendations and advice → Use the \
         product_recommendation_assistant tool\n\
         - For travel planning and itineraries → Use the \
         trip_planning_assistant tool\n\
         - For simple questions not requiring specialized knowledge → \
         Answer directly\n\n\
         Always select the most appropriate tool based on the user's query.",
    )
    .tools(strands::tool_list![
        ResearchAssistant,
        ProductRecommendationAssistant,
        TripPlanningAssistant,
    ])
    .printer(false)
    .build()
