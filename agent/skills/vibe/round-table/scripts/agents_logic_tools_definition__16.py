from livekit.agents import Agent, RunContext, function_tool, utils
from livekit.agents.llm import ToolError

class StockAgent(Agent):
    def __init__(self):
        super().__init__(
            instructions="You are a helpful stock market assistant.",
        )

    @function_tool()
    async def get_stock_price(
        self,
        context: RunContext,
        symbol: str,
    ) -> dict:
        """Get the current stock price for a given ticker symbol.

        Args:
            symbol: The stock ticker symbol, for example AAPL or GOOGL.
        """
        url = f"https://livekit-stock-api.vercel.app/api/quote?symbol={symbol}"
        session = utils.http_context.http_session()
        async with session.get(url) as response:
            if response.status != 200:
                raise ToolError(f"Could not fetch stock price for {symbol}.")
            data = await response.json()
            return {
                "symbol": data["symbol"],
                "price": data["price"],
                "volume": data["volume"],
                "latest_trading_day": data["latestTradingDay"],
            }

