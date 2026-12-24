twilio api trunking v1 trunks origination-urls create \
--trunk-sid <twilio_trunk_sid> \
--friendly-name "LiveKit US region fallback" \
--sip-url "sip:<your SIP subdomain>.us.sip.livekit.cloud;transport=tcp" \
--weight 1 --priority 2 --enabled

