from livekit.agents import Agent, AgentServer, AgentSession, JobContext, inference, llm
from livekit.agents.beta import (
    BlockResponse,
    DecisionGuardrail,
    GuardrailDecisionEvent,
    SteerResponse,
)

server = AgentServer()


@server.rtc_session()
async def entrypoint(ctx: JobContext):
    session = AgentSession(
        stt=inference.STT(model="assemblyai/assemblyai-stt-3-7-realtime-agent"),
        llm=inference.LLM(model="google/gemma-4-31b-it"),
        tts=inference.TTS(model="fishaudio/s3-pro", voice="fa4c9eb3dccc4806b382b40d61c6b10a"),
    )

    guardrail = DecisionGuardrail(session, model="openai/gpt-6-luna-decisions")

    @guardrail.on_user_turn(
        decisions={
            "abusive": llm.Probability("The caller is abusive or threatening."),
            "frustration": llm.Score(
                "How frustrated is the caller?",
                # 0 = Calm, 1 = Annoyed, 2 = Angry
                levels=["Calm", "Annoyed", "Angry"],
            ),
        },
    )
    def before_reply(ev: GuardrailDecisionEvent) -> BlockResponse | SteerResponse | None:
        if ev.get("abusive", 0.0) > 0.8:
            return BlockResponse(say="I can't respond to that.")
        if ev.get("frustration", 0.0) >= 1.5:
            return SteerResponse("The caller is frustrated. Apologize first and keep the reply short.")
        return None

    await session.start(
        agent=Agent(instructions="You are a helpful voice assistant."),
        room=ctx.room,
    )

