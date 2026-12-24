const Stage = () => {
  const tracks = useTracks([Track.Source.Camera, Track.Source.ScreenShare]);
  return (
    <SessionProvider session={/* ... */}>
      {/* Render all video */}
      {tracks.map((track) => (
        <VideoTrack key={track.sid} trackRef={track} />
      ))}
      {/* ...and all audio tracks. */}
      <RoomAudioRenderer />
    </SessionProvider>
  );
};

function ParticipantList() {
  const participants = useParticipants();
  return (
    <ParticipantLoop participants={participants}>
      <ParticipantName />
    </ParticipantLoop>
  );
}

