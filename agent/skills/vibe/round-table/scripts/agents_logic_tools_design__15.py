@function_tool
async def verify_user(self, email: str) -> str:
    """Verify the user so they can manage their account."""
    user = await users_api.lookup(email)
    if user is None:
        return "No account found with that email."

    await self.update_tools(
        self.tools + [lookup_my_reservations, cancel_my_reservation]
    )
    await self.update_instructions(
        self.instructions + f" The user is verified as {user.name}."
    )
    return f"Got it, {user.name}. How can I help with your account?"

