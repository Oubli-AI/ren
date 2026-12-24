import { Track } from 'livekit-client';
import { SessionProvider, useTracks, VideoTrack } from '@livekit/components-react';

export const MyPage = () => {
  return (
    <SessionProvider session={/* ... */}>
      <MyComponent />
    </SessionProvider>
  )
}

export const MyComponent = () => {
  const cameraTracks = useTracks([Track.Source.Camera], {onlySubscribed: true});
  return (
    <>
      {cameraTracks.map((trackReference) => {
        return (
          <VideoTrack key={trackReference.publication.trackSid} trackRef={trackReference} />
        )
      })}
    </>
  )
}

