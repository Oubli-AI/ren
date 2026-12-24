use livekit_api::services::egress::{EgressOutput, WebOptions};
use livekit_api::services::LiveKitApi;
use livekit_protocol as proto;
use livekit_protocol::{encoded_file_output, stream_output};

let api = LiveKitApi::with_api_key(host, api_key, api_secret);

let credentials = std::fs::read_to_string("/path/to/credentials.json")?;

let file = proto::EncodedFileOutput {
    filepath: "myfile.mp4".to_string(),
    output: Some(encoded_file_output::Output::Gcp(proto::GcpUpload {
        credentials,
        bucket: "my-bucket".to_string(),
        ..Default::default()
    })),
    ..Default::default()
};
let stream = proto::StreamOutput {
    protocol: proto::StreamProtocol::Rtmp as i32,
    urls: vec!["rtmp://myserver.com/live/stream-key".to_string()],
};

let res = api
    .egress()
    .start_web_egress(
        "https://my-site.com",
        vec![EgressOutput::File(file), EgressOutput::Stream(stream)],
        WebOptions::default(),
    )
    .await?;

