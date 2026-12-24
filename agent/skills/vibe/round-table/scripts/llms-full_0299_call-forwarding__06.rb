require 'livekit'

room_name = 'open-room'
participant_identity = 'participant_identity'

def transferParticipant(room_name, participant_identity)
  lkapi = LiveKit::LiveKitAPI.new

  transfer_to = 'tel:+14155550100'

  begin
    lkapi.sip.transfer_sip_participant(
      room_name,
      participant_identity,
      transfer_to,
      play_dialtone: false
    )
    puts "SIP participant transferred successfully"
  rescue LiveKit::ServerError => e
    # Why the transfer failed, for example STR_REJECTED
    transfer_reason = e.metadata["sip_transfer_reason"]
    puts "Transfer failure reason: #{transfer_reason}" if transfer_reason
    if e.is_a?(LiveKit::SipCallError)
      # Only set when the destination or its provider reports a SIP status
      puts "SIP error code: #{e.sip_status_code}"
      puts "SIP error message: #{e.sip_status}"
    elsif transfer_reason.nil?
      puts "Error transferring SIP participant: #{e.code} #{e.message}"
    end
  end
end

