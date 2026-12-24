use livekit_protocol::RoomAgentDispatch;

let response = api
    .connector()
    .connect_twilio_call(
        TwilioCallDirection::Outbound,
        "support-room",
        ConnectTwilioCallOptions {
            participant_identity: Some("caller-123".into()),
            agents: Some(vec![RoomAgentDispatch {
                agent_name: "customer-support-bot".into(),
                metadata: r#"{"language": "en", "queue": "technical"}"#.into(),
                ..Default::default()
            }]),
            ..Default::default()
        },
    )
    .await?;

