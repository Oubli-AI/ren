from livekit.agents import ToolError, function_tool

@function_tool
async def get_weather(city: str, units: str = "fahrenheit") -> dict[str, str | int] | ToolError:
    """Retrieve the current weather for a city.

    Args:
        city: The city to get the weather for.
        units: Temperature units, either 'celsius' or 'fahrenheit'.
    """
    try:
        weather = await fetch_weather(city, units)
    except Exception as e:
        # After receiving this error, Nova Sonic will inform the user that the request wasn't successful and to try again
        return ToolError(f"Could not get weather for {city}: {e}")

    return {"city": city, "temperature": weather.temperature, "units": units}

