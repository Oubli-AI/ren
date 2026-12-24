const tts = new google.beta.TTS({
    model: 'gemini-3.8-flash-tts',
    voiceName: 'Aoede',
    customPronunciations: {
        pronunciations: [
            {
                phrase: 'LiveKit',
                pronunciation: 'Live Kit',
            },
            {
                phrase: 'gRPC',
                pronunciation: 'gee arr pee see',
                phoneticEncoding: 'IPA', // optional
            },
        ],
    },
});

