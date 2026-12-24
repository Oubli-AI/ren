use livekit_api::services::sip::CreateSIPDispatchRuleOptions;
use livekit_api::services::LiveKitApi;
use livekit_protocol as proto;

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    // host is required; API key and secret are read from
    // LIVEKIT_API_KEY and LIVEKIT_API_SECRET.
    let api = LiveKitApi::new("https://<your-subdomain>.livekit.cloud")?;

    // Dispatch all callers to the same room
    let rule = proto::sip_dispatch_rule::Rule::DispatchRuleDirect(proto::SipDispatchRuleDirect {
        room_name: "open-room".to_owned(),
        ..Default::default()
    });

    let options = CreateSIPDispatchRuleOptions {
        name: "My dispatch rule".to_owned(),
        ..Default::default()
    };

    match api.sip().create_sip_dispatch_rule(rule, options).await {
        Ok(dispatch_rule) => println!("{:?}", dispatch_rule),
        Err(e) => eprintln!("failed to create dispatch rule: {e}"),
    }
    Ok(())
}

