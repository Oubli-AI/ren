async def entrypoint(ctx: JobContext):
    # do some work
    ...

    await ctx.delete_room()

