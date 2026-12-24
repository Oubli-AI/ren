const tracks = useTracks([
  { source: Track.Source.Camera, withPlaceholder: true },
  { source: Track.Source.ScreenShare, withPlaceholder: false },
]);

const screenShareTracks = tracks.filter(
  (track) => track.publication.source === Track.Source.ScreenShare,
);

// Loop only over screen share tracks.
<TrackLoop tracks={screenShareTracks}>
  <ParticipantTile />
</TrackLoop>;

