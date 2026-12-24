use livekit_api::services::sip::TransferSIPParticipantOptions;
use livekit_api::services::{LiveKitApi, ServerError, ServiceError, SipCallError};

#[tokio::main]
async fn main() {
    let api = LiveKitApi::new("https://my-project.livekit.cloud").unwrap();

    let room_name = "open-room".to_owned();
    let participant_identity = "<participant-identity>".to_owned();
    let transfer_to = "tel:+14155550100".to_owned();

    let result = api
        .sip()
        .transfer_sip_participant(
            room_name,
            participant_identity,
            transfer_to,
            TransferSIPParticipantOptions { play_dialtone: Some(false), ..Default::default() },
        )
        .await;

    match result {
        Ok(()) => println!("SIP participant transferred successfully"),
        Err(e) => {
            // Why the transfer failed, for example STR_REJECTED
            let transfer_reason = match &e {
                ServiceError::Twirp(ServerError::Twirp(code)) => {
                    code.meta.get("sip_transfer_reason").cloned()
                }
                _ => None,
            };
            if let Some(reason) = &transfer_reason {
                println!("Transfer failure reason: {reason}");
            }
            if let Some(sip) = SipCallError::from_error(&e) {
                // Only set when the destination or its provider reports a SIP status
                println!("SIP error code: {}", sip.sip_status_code().unwrap_or_default());
                println!("SIP error message: {}", sip.sip_status().unwrap_or_default());
            } else if transfer_reason.is_none() {
                eprintln!("Error transferring SIP participant: {e}");
            }
        }
    }
}

