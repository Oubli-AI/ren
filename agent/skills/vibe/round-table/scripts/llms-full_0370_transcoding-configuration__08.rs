use livekit_api::services::ingress::CreateIngressOptions;
use livekit_api::services::LiveKitApi;
use livekit_protocol::{
    ingress_audio_options, ingress_video_options, IngressAudioEncodingPreset, IngressAudioOptions,
    IngressInput, IngressVideoEncodingPreset, IngressVideoOptions, TrackSource,
};

let api = LiveKitApi::new("https://my-livekit-host")?;
let info = api
    .ingress()
    .create_ingress(
        IngressInput::RtmpInput,
        CreateIngressOptions {
            name: "my-ingress".to_string(),
            room_name: "my-room".to_string(),
            participant_identity: "my-participant".to_string(),
            participant_name: "My Participant".to_string(),
            video: IngressVideoOptions {
                source: TrackSource::ScreenShare as i32,
                encoding_options: Some(ingress_video_options::EncodingOptions::Preset(
                    IngressVideoEncodingPreset::H2641080p30fps3Layers as i32,
                )),
                ..Default::default()
            },
            audio: IngressAudioOptions {
                source: TrackSource::ScreenShareAudio as i32,
                encoding_options: Some(ingress_audio_options::EncodingOptions::Preset(
                    IngressAudioEncodingPreset::OpusMono64kbs as i32,
                )),
                ..Default::default()
            },
            ..Default::default()
        },
    )
    .await?;
let ingress_id = info.ingress_id;

