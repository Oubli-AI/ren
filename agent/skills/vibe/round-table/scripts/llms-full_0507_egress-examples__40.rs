use livekit_api::services::egress::TrackEgressOutput;
use livekit_api::services::LiveKitApi;
use livekit_protocol as proto;
use livekit_protocol::direct_file_output::Output;

let api = LiveKitApi::with_api_key(host, api_key, api_secret);

let output = proto::DirectFileOutput {
    filepath: "{room_name}/{track_id}".to_string(),
    output: Some(Output::Azure(proto::AzureBlobUpload {
        account_name: "account".to_string(),
        account_key: "account-key".to_string(),
        container_name: "container".to_string(),
    })),
    ..Default::default()
};

let info = api
    .egress()
    .start_track_egress("my-room", TrackEgressOutput::File(Box::new(output)), "TR_TRACK_ID")
    .await?;

