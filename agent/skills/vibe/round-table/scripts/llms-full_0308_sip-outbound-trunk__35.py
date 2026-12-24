import os
from livekit.protocol.sip import SIPOutboundTrunkInfo, SIPTransport

trunk = SIPOutboundTrunkInfo(
    address = "sip.telnyx.com",
    numbers = ['+15105550100'],
    name = "My replaced outbound trunk",
    transport = SIPTransport.SIP_TRANSPORT_AUTO,
    auth_username = os.getenv("SIP_AUTH_USERNAME"),
    auth_password = os.getenv("SIP_AUTH_PASSWORD"),
)

trunk = await lkapi.sip.update_outbound_trunk(
    "<sip-trunk-id>",
    trunk
)

