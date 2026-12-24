use livekit_api::services::{connector::ConnectTwilioCallOptions, LiveKitApi};
use livekit_protocol::connect_twilio_call_request::TwilioCallDirection;
use livekit_protocol::RoomAgentDispatch;

let api = LiveKitApi::with_api_key(host, api_key, api_secret);

let res = api
    .connector()
    .connect_twilio_call(
        TwilioCallDirection::Outbound,
        "twilio-connector-test",
        ConnectTwilioCallOptions {
            destination_country: Some("US".into()), // optional
            participant_identity: Some("test".into()), // optional
            participant_name: Some("test".into()), // optional
            agents: Some(vec![RoomAgentDispatch {
                agent_name: "my-agent".into(),
                ..Default::default()
            }]),
            ..Default::default()
        },
    )
    .await?;

