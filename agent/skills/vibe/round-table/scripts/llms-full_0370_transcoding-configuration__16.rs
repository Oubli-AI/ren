use livekit_api::services::ingress::CreateIngressOptions;
use livekit_api::services::LiveKitApi;
use livekit_protocol::{
    ingress_audio_options, ingress_video_options, AudioCodec, IngressAudioEncodingOptions,
    IngressAudioOptions, IngressInput, IngressVideoEncodingOptions, IngressVideoOptions,
    TrackSource, VideoCodec, VideoLayer, VideoQuality,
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
            enable_transcoding: Some(true),
            video: IngressVideoOptions {
                name: "my-video".to_string(),
                source: TrackSource::Camera as i32,
                encoding_options: Some(ingress_video_options::EncodingOptions::Options(
                    IngressVideoEncodingOptions {
                        video_codec: VideoCodec::H264Baseline as i32,
                        frame_rate: 30.0,
                        layers: vec![VideoLayer {
                            quality: VideoQuality::High as i32,
                            width: 1920,
                            height: 1080,
                            bitrate: 4_500_000,
                            ..Default::default()
                        }],
                    },
                )),
            },
            audio: IngressAudioOptions {
                name: "my-audio".to_string(),
                source: TrackSource::Microphone as i32,
                encoding_options: Some(ingress_audio_options::EncodingOptions::Options(
                    IngressAudioEncodingOptions {
                        audio_codec: AudioCodec::Opus as i32,
                        bitrate: 64_000,
                        channels: 1,
                        ..Default::default()
                    },
                )),
            },
            ..Default::default()
        },
    )
    .await?;
let ingress_id = info.ingress_id;

