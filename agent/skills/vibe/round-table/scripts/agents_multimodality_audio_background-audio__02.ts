import { voice } from '@livekit/agents';

const backgroundAudio = new voice.BackgroundAudioPlayer({
    ambientSound: {
            source: voice.BuiltinAudioClip.OFFICE_AMBIENCE,
            volume: 0.8,
    },
    thinkingSound: [
        { source: voice.BuiltinAudioClip.KEYBOARD_TYPING, volume: 0.8 },
        { source: voice.BuiltinAudioClip.KEYBOARD_TYPING2, volume: 0.7 },
    ],
});

// An audio player with a custom ambient sound played on a loop
const backgroundAudio2 = new voice.BackgroundAudioPlayer({
    ambientSound: "/path/to/my-custom-sound.mp3",
});

// An audio player for on-demand playback only
const backgroundAudio3 = new voice.BackgroundAudioPlayer();

