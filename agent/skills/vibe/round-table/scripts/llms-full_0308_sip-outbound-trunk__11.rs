use livekit_api::services::sip::CreateSIPOutboundTrunkOptions;
use livekit_api::services::LiveKitApi;

#[tokio::main]
async fn main() {
    let api = LiveKitApi::new("https://my-project.livekit.cloud").unwrap();

    let options = CreateSIPOutboundTrunkOptions {
        auth_username: std::env::var("SIP_AUTH_USERNAME").unwrap_or_default(),
        auth_password: std::env::var("SIP_AUTH_PASSWORD").unwrap_or_default(),
        ..Default::default()
    };

    let trunk = api
        .sip()
        .create_sip_outbound_trunk(
            "My trunk".to_string(),
            "sip.telnyx.com".to_string(),
            vec!["+12135550100".to_string()],
            options,
        )
        .await
        .unwrap();

    println!("Created outbound trunk: {:?}", trunk);
}

