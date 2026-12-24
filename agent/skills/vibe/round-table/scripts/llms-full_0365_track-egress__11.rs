use livekit_api::services::egress::{EgressClient, TrackEgressOutput};
use livekit_api::services::LiveKitApi;

let api = LiveKitApi::new("https://my-livekit-host")?;
let info = api
    .egress()
    .start_track_egress(
        "my-room",
        TrackEgressOutput::WebSocket("wss://my-websocket-server.com".to_string()),
        "TR_XXXXXXXXXXXX",
    )
    .await?;
let egress_id = info.egress_id;

