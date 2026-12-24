result.expect.next_event().is_message(role="assistant")
result.expect[0:2].contains_message(role="assistant")

