# thinking: silent context, which the model uses only if it becomes relevant
self.duplex_session.append_thinking("The caller is a Priority Plus member.")

# commentary: the model acts on this immediately, in its own words
self.duplex_session.append_commentary(
    "Tell the caller their delivery window just moved to Friday."
)

# instructions: developer guidance for the rest of the session
self.duplex_session.append_instructions("Confirm the delivery address before you book anything.")

