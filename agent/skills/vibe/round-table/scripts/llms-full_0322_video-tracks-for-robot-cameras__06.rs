use futures_util::StreamExt;
use livekit::prelude::*;
use livekit::webrtc::video_stream::native::NativeVideoStream;

while let Some(event) = room_events.recv().await {
    let RoomEvent::TrackSubscribed {
        track: RemoteTrack::Video(track),
        ..
    } = event
    else {
        continue;
    };
    if track.name() != "front_camera" {
        continue;
    }
    tokio::spawn(async move {
        let rtc_track = track.rtc_track();
        let mut stream = NativeVideoStream::new(rtc_track);
        while let Some(frame) = stream.next().await {
            // Render the frame, run inference, or save it.
            // The pixels are in frame.buffer.
            let buffer = &frame.buffer;
            println!("{}x{}", buffer.width(), buffer.height());
        }
    });
}

