use livekit_api::services::LiveKitApi;
use livekit_protocol as proto;

#[tokio::main]
async fn main() {
    let api = LiveKitApi::new("https://my-project.livekit.cloud").unwrap();

    // Replace an outbound trunk entirely.
    let trunk = proto::SipOutboundTrunkInfo {
        name: "My replaced outbound trunk".to_owned(),
        address: "sip.telnyx.com".to_owned(),
        numbers: vec!["+16265550100".to_owned()],
        transport: proto::SipTransport::Auto as i32,
        auth_username: std::env::var("SIP_AUTH_USERNAME").unwrap_or_default(),
        auth_password: std::env::var("SIP_AUTH_PASSWORD").unwrap_or_default(),
        ..Default::default()
    };

    let trunk = api
        .sip()
        .update_sip_outbound_trunk_replace("<sip-trunk-id>".to_owned(), trunk)
        .await
        .unwrap();

    println!("Replaced outbound trunk: {:?}", trunk);
}

