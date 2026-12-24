function MyParticipantTile() {
  return (
    <div style={{ position: 'relative' }}>
      <TrackRefContext.Consumer>
        {(track) => isTrackReference(track) && <VideoTrack trackRef={track} />}
      </TrackRefContext.Consumer>
    </div>
  );
}

