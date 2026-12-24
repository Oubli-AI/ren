async def agent_loop(stt_conn, speak_conn, llm):
    async for event in stt_conn:
        if event.event == "EndOfTurn":
            async for token in llm.generate_stream(event.transcript):
                await speak_conn.send({"type": "Speak", "text": token})
            await speak_conn.send({"type": "Flush"})
