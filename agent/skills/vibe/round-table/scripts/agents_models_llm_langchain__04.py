from langchain_core.messages import AIMessage
from langgraph.config import get_stream_writer


def lookup_status(state: State):
    writer = get_stream_writer()
    writer("Let me check on that for you.")  # spoken immediately

    status = fetch_status()  # your own long-running call
    message = f"Your order status is {status}."
    writer(message)  # spoken when ready

    # Record the turn in graph state. Only the writer output is spoken.
    return {"messages": [AIMessage(content=message)]}

