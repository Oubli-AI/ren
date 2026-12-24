const res = await api.connector.connectWhatsAppCall(call.id, {
  type: 'answer',
  sdp: call.session.sdp,
});

