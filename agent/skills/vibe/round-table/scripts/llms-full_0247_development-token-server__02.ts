import { useEffect } from 'react';
import { Track, TokenSource } from 'livekit-client';
import { useSession, SessionProvider, useTracks, VideoTrack } from '@livekit/components-react';

// Create the TokenSource
const tokenSource = TokenSource.developmentTokenServer("<your development token server id>");

export const MyPage = () => {
  const session = useSession(tokenSource, {
    roomName: "room name to join",
    agentName: "my-agent" // Optional: for agent dispatch
  });

  // Start the session when the component mounts, and end the session when the component unmounts
  useEffect(() => {
    session.start();
    return () => {
      session.end();
    };
  }, []);

  return (
    <SessionProvider session={session}>
      <MyComponent />
    </SessionProvider>
  )
}

export const MyComponent = () => {
  // Access the session available via the context to build your app
  // ie, show a list of all camera tracks:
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

