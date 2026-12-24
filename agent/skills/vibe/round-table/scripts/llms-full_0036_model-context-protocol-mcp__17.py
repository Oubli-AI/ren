toolset.filter_tools(
    lambda tool: not tool.info.raw_schema.get("meta", {}).get("internal")
)

