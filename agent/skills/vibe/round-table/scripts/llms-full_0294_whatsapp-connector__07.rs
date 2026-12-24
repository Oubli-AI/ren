use livekit_api::services::connector::DialWhatsAppCallOptions;
use livekit_api::services::LiveKitApi;
use livekit_protocol::RoomAgentDispatch;

let api = LiveKitApi::with_api_key(host, api_key, api_secret);

let res = api
    .connector()
    .dial_whatsapp_call(
        "whatsapp-business-phone-number-id",
        "user-number-to-dial",
        "your-meta-access-token",
        "27.0",
        DialWhatsAppCallOptions {
            destination_country: Some("US".into()), // optional
            room_name: Some("whatsapp-connector-test".into()), // optional
            participant_identity: Some("test-identity".into()), // optional
            participant_name: Some("test-user".into()), // optional
            agents: Some(vec![RoomAgentDispatch {
                agent_name: "my-agent".into(),
                ..Default::default()
            }]),
            ..Default::default()
        },
    )
    .await?;

