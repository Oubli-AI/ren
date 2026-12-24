import json

from livekit import rtc

# Wait for the caller to join, then confirm they're a SIP participant
participant = await ctx.wait_for_participant()

if participant.kind == rtc.ParticipantKind.PARTICIPANT_KIND_SIP:
    try:
        response = await ctx.room.local_participant.perform_rpc(
            destination_identity=participant.identity,
            method="lk.sip.GetRemoteHeaders",
            # Fetch all remote SIP headers. See "Filtering headers" note for details.
            payload=json.dumps({}),
        )

        # The response is a JSON string: {"headers": {"<name>": "<value>", ...}}
        headers = json.loads(response)["headers"]
        logger.info(f"SIP headers: {headers}")
    except Exception as e:
        logger.error(f"Failed to get SIP headers: {e}")

