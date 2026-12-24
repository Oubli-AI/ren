use livekit_api::services::connector::ConnectTwilioCallOptions;
use livekit_protocol::{
    connect_twilio_call_request::TwilioCallDirection, RoomAgentDispatch,
};

let res = api
    .connector()
    .connect_twilio_call(
        TwilioCallDirection::Outbound,
        "twilio-connector-test",
        ConnectTwilioCallOptions {
            destination_country: Some("US".into()),
            participant_identity: Some("test".into()),
            participant_name: Some("test".into()),
            agents: Some(vec![RoomAgentDispatch {
                agent_name: "my-agent".into(),
                ..Default::default()
            }]),
            ..Default::default()
        },
    )
    .await?;

// Use res.connect_url to configure a Twilio Media Stream

