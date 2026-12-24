import { useEffect } from 'react';
import { Track, TokenSource } from 'livekit-client';
import { useSession, SessionProvider, useTracks, VideoTrack } from '@livekit/components-react';

const LIVEKIT_URL = "<your LiveKit server URL>";

// Create the TokenSource
// 
// If your TokenSource.custom relies on other dependencies other than `options`, be
// sure to wrap it in a `useMemo` so that the reference stays stable.
const tokenSource = TokenSource.custom(async (options) => {
  // Run your custom token generation logic, using values in `options` as inputs
  // `options` includes: roomName, participantName, agentName, deployment, etc.
  // For agent applications, if calling a standard endpoint, package agent info into roomConfig
  const participantToken = await customTokenGenerationFunction(
    options.roomName, 
    options.participantName, 
    options.agentName, // Available when using Session APIs with agentName
    /* etc */
  );

  return { serverUrl: LIVEKIT_URL, participantToken };
});

export const MyPage = () => {
  const session = useSession(tokenSource, { roomName: "room name to join" });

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

