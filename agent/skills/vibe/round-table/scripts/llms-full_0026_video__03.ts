function createAssistant() {
  let latestFrame: VideoFrame | null = null;
  let videoStream: VideoStream | null = null;
  const tasks: Set<Task<void>> = new Set();

  const createVideoStream = (track: Track): void => {
    // Close any existing stream (we only want one at a time)
    if (videoStream !== null) {
      videoStream.cancel();
    }

    // Create a new stream to receive frames
    videoStream = new VideoStream(track);

    const readStream = async (controller: AbortController): Promise<void> => {
      if (!videoStream) return;

      for await (const event of videoStream) {
        if (controller.signal.aborted) return;
        // Store the latest frame for use later
        latestFrame = event.frame;
      }
    };

    // Store the async task
    const task = Task.from((controller) => readStream(controller));
    task.result.finally(() => tasks.delete(task));
    tasks.add(task);
  };

  return voice.Agent.create({
    instructions: 'You are a helpful voice AI assistant.',
    onEnter() {
      const room = getJobContext().room;

      // Find the first video track (if any) from the remote participant
      const remoteParticipants = Array.from(room.remoteParticipants.values());

      if (remoteParticipants.length > 0) {
        const remoteParticipant = remoteParticipants[0]!;
        const videoTracks = Array.from(remoteParticipant.trackPublications.values())
          .filter((pub) => pub.track?.kind === TrackKind.KIND_VIDEO)
          .map((pub) => pub.track!)
          .filter((track) => track !== undefined);

        if (videoTracks.length > 0) {
          createVideoStream(videoTracks[0]!);
        }
      }

      // Watch for new video tracks not yet published
      room.on(RoomEvent.TrackSubscribed, (track: Track) => {
        if (track.kind === TrackKind.KIND_VIDEO) {
          createVideoStream(track);
        }
      });
    },
    onUserTurnCompleted(ctx, chatCtx, newMessage) {
      // Add the latest video frame, if any, to the new message
      if (latestFrame !== null) {
        newMessage.content.push(
          llm.createImageContent({
            image: latestFrame,
          }),
        );
        latestFrame = null;
      }
    },
  });
}

