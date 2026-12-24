const stt = new inference.STT({
    model: 'assemblyai/assemblyai-stt-3-7-realtime-agent',
    modelOptions: {
        speaker_labels: true,
    },
});

