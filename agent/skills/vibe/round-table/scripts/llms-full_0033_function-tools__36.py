@function_tool()
async def lookup_weather(
    self,
    context: RunContext,
    location: str,
) -> dict:
    if location == "mars":
        raise ToolError("This location is coming soon. Please join our mailing list to stay updated.")
    else:
        return {"weather": "sunny", "temperature_f": 70}

