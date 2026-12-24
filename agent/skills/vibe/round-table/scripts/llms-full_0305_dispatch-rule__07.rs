use livekit_api::services::sip::CreateSIPDispatchRuleOptions;
use livekit_api::services::LiveKitApi;
use livekit_protocol as proto;

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    // host is required; API key and secret are read from
    // LIVEKIT_API_KEY and LIVEKIT_API_SECRET.
    let api = LiveKitApi::new("https://<your-subdomain>.livekit.cloud")?;

    let rule = proto::sip_dispatch_rule::Rule::DispatchRuleIndividual(
        proto::SipDispatchRuleIndividual {
            room_prefix: "call-".to_owned(),
            ..Default::default()
        },
    );

    let options = CreateSIPDispatchRuleOptions {
        name: "My dispatch rule".to_owned(),
        // Dispatch an agent into each room created by this rule.
        room_config: Some(proto::RoomConfiguration {
            agents: vec![proto::RoomAgentDispatch {
                agent_name: "inbound-agent".to_owned(),
                metadata: "job dispatch metadata".to_owned(),
                ..Default::default()
            }],
            ..Default::default()
        }),
        ..Default::default()
    };

    let dispatch_rule = api.sip().create_sip_dispatch_rule(rule, options).await?;
    println!("created dispatch rule {:?}", dispatch_rule);
    Ok(())
}

