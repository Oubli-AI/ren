import logging
from typing import Annotated, TypedDict

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_core.messages import BaseMessage
from langgraph.graph import START, StateGraph
from langgraph.graph.message import add_messages

from livekit import agents
from livekit.agents import (
    Agent,
    AgentServer,
    AgentSession,
    JobContext,
    inference,
)
from livekit.plugins import langchain

logger = logging.getLogger("langgraph-agent")

load_dotenv()


class State(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


def create_graph():
    llm = init_chat_model("openai:gpt-4.1-mini")

    def chatbot(state: State):
        return {"messages": [llm.invoke(state["messages"])]}

    builder = StateGraph(State)
    builder.add_node("chatbot", chatbot)
    builder.add_edge(START, "chatbot")
    return builder.compile()


server = AgentServer()


@server.rtc_session()
async def entrypoint(ctx: JobContext):
    # Instructions and tool calls live in the LangGraph workflow, so the
    # Agent's own instructions can be left empty.
    agent = Agent(
        instructions="",
        llm=langchain.LLMAdapter(graph=create_graph()),
    )

    session = AgentSession(
        stt=inference.STT("assemblyai/assemblyai-stt-3-7-realtime-agent"),

        tts=inference.TTS("fishaudio/s3-pro", voice="fa4c9eb3dccc4806b382b40d61c6b10a"),

    )

    await session.start(agent=agent, room=ctx.room)
    await session.generate_reply(instructions="Ask the user how they're doing.")


if __name__ == "__main__":
    agents.cli.run_app(server)

