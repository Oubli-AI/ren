
// v1
const cameraPublication = room.localParticipant.getTrack(Track.Source.Camera);

// v2
const cameraPublication = room.localParticipant.getTrackPublication(Track.Source.Camera);


