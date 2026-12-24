import livekit.LivekitRtc.SessionDescription

val res = api.connector.connectWhatsAppCall(
    whatsappCallId = callId, // from the Meta webhook
    sdp = SessionDescription.newBuilder()
        .setType("answer")
        .setSdp(sdpFromWebhook)
        .build(),
).execute()

