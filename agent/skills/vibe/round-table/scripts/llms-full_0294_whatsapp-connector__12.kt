import livekit.LivekitRtc.SessionDescription
   
val res = api.connector.connectWhatsAppCall(
    whatsappCallId = call.id,
    sdp = SessionDescription.newBuilder()
        .setType("answer")
        .setSdp(call.session.sdp)
        .build(),
).execute()

