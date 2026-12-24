use livekit_api::services::{connector::ConnectTwilioCallOptions, LiveKitApi};
use livekit_protocol::{connect_twilio_call_request::TwilioCallDirection, RoomAgentDispatch};

// In your webhook handler
async fn handle_incoming_call(
    api: &LiveKitApi,
    from: &str,
    call_sid: &str,
) -> Result<String, Box<dyn std::error::Error>> {
    let response = api
        .connector()
        .connect_twilio_call(
            TwilioCallDirection::Inbound,
            format!("call-{call_sid}"),
            ConnectTwilioCallOptions {
                participant_identity: Some(from.into()),
                participant_name: Some(from.into()),
                agents: Some(vec![RoomAgentDispatch {
                    agent_name: "support-agent".into(),
                    ..Default::default()
                }]),
                ..Default::default()
            },
        )
        .await?;

    // Return TwiML with the WebSocket URL
    Ok(format!(
        r#"<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Say>This is LiveKit Twilio Connector.</Say>
    <Connect>
        <Stream url="{}" />
    </Connect>
</Response>"#,
        response.connect_url
    ))
}

