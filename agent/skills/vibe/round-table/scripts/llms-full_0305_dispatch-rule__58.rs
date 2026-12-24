use livekit_api::services::LiveKitApi;
use livekit_protocol as proto;

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    // host is required; API key and secret are read from
    // LIVEKIT_API_KEY and LIVEKIT_API_SECRET.
    let api = LiveKitApi::new("https://<your-subdomain>.livekit.cloud")?;

    let update = proto::SipDispatchRuleUpdate {
        name: Some("My updated dispatch rule".to_owned()),
        metadata: Some("{\"key1\": \"value1\", \"key2\": \"value2\"}".to_owned()),
        rule: Some(proto::SipDispatchRule {
            rule: Some(proto::sip_dispatch_rule::Rule::DispatchRuleDirect(
                proto::SipDispatchRuleDirect { room_name: "new-room".to_owned(), ..Default::default() },
            )),
        }),
        ..Default::default()
    };

    let dispatch_rule =
        api.sip().update_sip_dispatch_rule("<rule-id>".to_owned(), update).await?;

    println!("Dispatch rule updated: {:?}", dispatch_rule);
    Ok(())
}

