def is_teleop_allowed(participant: rtc.RemoteParticipant) -> bool:
    can_teleop = participant.attributes.get("can_teleop")

    if can_teleop is None:
        raise RuntimeError("Missing permission attribute")
    if can_teleop == "true":
        return True
    if can_teleop == "false":
        return False
    raise RuntimeError(
        f"Unsupported attribute value '{can_teleop}'"
    )

