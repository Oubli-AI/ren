twilio api trunking v1 trunks origination-urls create \
--trunk-sid <twilio_trunk_sid> \
--friendly-name "LiveKit SIP URI" \
--sip-url "sip:<your SIP endpoint>;transport=tcp" \
--weight 1 --priority 1 --enabled

