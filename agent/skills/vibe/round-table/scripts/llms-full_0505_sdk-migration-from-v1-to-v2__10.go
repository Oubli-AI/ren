// legacy v1
publications := participant.Tracks()
cameraPublication := participant.GetTrack(livekit.TrackSource_CAMERA)

// new in v2
publications := participant.TrackPublications()
cameraPublication := participant.GetTrackPublication(livekit.TrackSource_CAMERA)

