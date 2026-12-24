let specialist = |name: &str, description: &str, prompt: &str| {
    strands::Agent::builder()
        .name(name)
        .description(description)
        .system_prompt(prompt)
        .printer(false)
        .build()
};
let researcher = specialist(
    "research_agent",
    concat!(
        "Provides factual, well-sourced information in response to ",
        "research questions.",
    ),
    "You are a specialized research assistant. Focus only on providing\n\
     factual, well-sourced information in response to research questions.\n\
     Always cite your sources when possible.",
)?;
let product = specialist(
    "product_agent",
    "Provides personalized product suggestions based on user preferences.",
    "You are a specialized product recommendation assistant.\n\
     Provide personalized product suggestions based on user preferences.",
)?;
let travel = specialist(
    "travel_agent",
    "Creates detailed travel itineraries based on user preferences.",
    "You are a specialized travel planning assistant.\n\
     Create detailed travel itineraries based on user preferences.",
)?;

strands::Agent::builder()
    .system_prompt(
        "You are an assistant that routes queries to specialized agents:\n\
         - For research questions and factual information → Use the \
         research_agent tool\n\
         - For product recommendations and shopping advice → Use the \
         product_agent tool\n\
         - For travel planning and itineraries → Use the travel_agent tool\n\
         - For simple questions not requiring specialized knowledge → \
         Answer directly\n\n\
         Always select the most appropriate tool based on the user's query.",
    )
    .tools([researcher, product, travel])
    .build()
