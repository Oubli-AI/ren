import { RemoteVideoTrack, RoomEvent, TrackEvent } from 'livekit-client';

room.on(RoomEvent.TrackSubscribed, (track) => {
  if (!(track instanceof RemoteVideoTrack)) return;

  track.on(TrackEvent.TimeSyncUpdate, ({ rtpTimestamp }) => {
    const metadata = track.lookupFrameMetadata({ rtpTimestamp });
    if (!metadata) return;

    // metadata.userTimestamp is a bigint of microseconds; compare to measure latency.
    // metadata.frameId is a number; use it to detect gaps in the frame sequence.
    // metadata.userData is an optional Uint8Array. The browser SDK can read it
    // but not publish it, so it's only present when a publisher sends it.
    // Currently only supported by the Rust SDK.
  });
});

