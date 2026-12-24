const cameraTracks = useTracks([Track.Source.Camera]);

<TrackLoop tracks={cameraTracks}>
  <MyParticipantTile />
</TrackLoop>;

