// Replace the layout selection logic with a single grid
if (room.state !== ConnectionState.Disconnected) {
  main = (
    <GridLayout tracks={screenshareTracks}>
      <ParticipantTile />
    </GridLayout>
  );
}

