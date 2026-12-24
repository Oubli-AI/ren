llm = langchain.LLMAdapter(graph=create_graph(), stream_mode=["messages", "custom"])

