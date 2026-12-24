import { RemoteVideoTrack, RoomEvent } from 'livekit-client';

const videoContainer = document.getElementById('robot-video');

room.on(RoomEvent.TrackSubscribed, (track, publication) => {
  if (!(track instanceof RemoteVideoTrack) || !videoContainer) {
    return;
  }

  const videoElement = track.attach();
  videoElement.dataset.trackName = publication.trackName;
  videoContainer.appendChild(videoElement);
});

room.on(RoomEvent.TrackUnsubscribed, (track) => {
  track.detach().forEach((element) => element.remove());
});

