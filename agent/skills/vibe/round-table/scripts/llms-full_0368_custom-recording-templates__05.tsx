return (
  <div className="lk-focus-layout">
    <FocusLayout trackRef={mainTrack as TrackReference} />

    <CarouselLayout tracks={remainingTracks}>
      <ParticipantTile />
    </CarouselLayout>
  </div>
);

