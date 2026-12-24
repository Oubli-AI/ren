import { ParticipantKind } from '@livekit/rtc-node';

// Wait for the caller to join, then confirm they're a SIP participant
const participant = await ctx.waitForParticipant();

if (participant.kind === ParticipantKind.SIP) {
  try {
    const response = await ctx.room.localParticipant!.performRpc({
      destinationIdentity: participant.identity,
      method: 'lk.sip.GetRemoteHeaders',
      // Fetch all remote SIP headers. See "Filtering headers" note for details.
      payload: JSON.stringify({}),
    });

    // The response is a JSON string: {"headers": {"<name>": "<value>", ...}}
    const headers = JSON.parse(response).headers;
    console.log('SIP headers:', headers);
  } catch (error) {
    console.error('Failed to get SIP headers:', error);
  }
}

