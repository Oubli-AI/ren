use livekit_api::services::sip::ListSIPDispatchRuleFilter;
use livekit_api::services::LiveKitApi;

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    // host is required; API key and secret are read from
    // LIVEKIT_API_KEY and LIVEKIT_API_SECRET.
    let api = LiveKitApi::new("https://<your-subdomain>.livekit.cloud")?;

    let rules = api.sip().list_sip_dispatch_rule(ListSIPDispatchRuleFilter::All).await?;
    println!("{:?}", rules);
    Ok(())
}

