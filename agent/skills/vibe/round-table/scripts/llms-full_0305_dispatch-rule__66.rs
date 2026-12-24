use livekit_api::services::LiveKitApi;
use livekit_protocol as proto;

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    // host is required; API key and secret are read from
    // LIVEKIT_API_KEY and LIVEKIT_API_SECRET.
    let api = LiveKitApi::new("https://<your-subdomain>.livekit.cloud")?;

    // Replace a dispatch rule entirely.
    let rule = proto::SipDispatchRuleInfo {
        name: "My replaced dispatch rule".to_owned(),
        trunk_ids: vec!["<trunk-id1>".to_owned(), "<trunk-id2>".to_owned()],
        hide_phone_number: false,
        metadata: "{\"is_internal\": true}".to_owned(),
        rule: Some(proto::SipDispatchRule {
            rule: Some(proto::sip_dispatch_rule::Rule::DispatchRuleDirect(
                proto::SipDispatchRuleDirect { room_name: "caller-room".to_owned(), ..Default::default() },
            )),
        }),
        ..Default::default()
    };

    let dispatch_rule = api
        .sip()
        .update_sip_dispatch_rule_replace("<dispatch-rule-id>".to_owned(), rule)
        .await?;

    println!("Dispatch rule replaced: {:?}", dispatch_rule);
    Ok(())
}

