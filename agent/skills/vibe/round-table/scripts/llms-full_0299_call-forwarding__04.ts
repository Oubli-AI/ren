import { LiveKitAPI, ServerError, SipCallError } from 'livekit-server-sdk';

// ...

async function transferParticipant(participant) {
  console.log('transfer participant initiated');

  const api = new LiveKitAPI();
  const transferTo = 'tel:+15105550100';

  try {
    await api.sip.transferSipParticipant('open-room', participant.identity, transferTo, {
      playDialtone: false,
    });
    console.log('SIP participant transferred successfully');
  } catch (error) {
    if (error instanceof ServerError) {
      // Why the transfer failed, for example STR_REJECTED
      const transferReason = error.metadata?.sip_transfer_reason;
      if (transferReason) {
        console.error('Transfer failure reason: ', transferReason);
      }
      if (error instanceof SipCallError) {
        // Only set when the destination or its provider reports a SIP status
        console.error('SIP error code: ', error.sipStatusCode);
        console.error('SIP error message: ', error.sipStatus);
      } else if (!transferReason) {
        console.error('Error transferring SIP participant: ', error.code, error.message);
      }
    } else {
      console.error('Error transferring SIP participant: ', error);
    }
  }
}

