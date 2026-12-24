import com.deepgram.DeepgramClient;
import com.deepgram.resources.speak.v1.audio.requests.SpeakV1Request;
import com.deepgram.resources.speak.v1.audio.types.AudioGenerateRequestContainer;
import com.deepgram.resources.speak.v1.audio.types.AudioGenerateRequestEncoding;
import com.deepgram.resources.speak.v1.audio.types.AudioGenerateRequestModel;

import java.io.InputStream;
import java.util.ArrayList;
import java.util.List;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import javax.sound.sampled.*;

public class ChunkAndStreamAudio {
    static final String INPUT_TEXT = "Our story begins in a peaceful woodland kingdom where a lively squirrel named Frolic made his abode high up within a cedar tree's embrace. He was not a usual woodland creature, for he was blessed with an insatiable curiosity and a heart for adventure. Nearby, a glistening river snaked through the landscape, home to a wonder named Splash - a silver-scaled flying fish whose ability to break free from his water-haven intrigued the woodland onlookers.";

    static List<String> chunkTextBySentence(String text) {
        List<String> chunks = new ArrayList<>();
        Matcher matcher = Pattern.compile("(?<=[.!?])\\s+").matcher(text);
        List<Integer> indices = new ArrayList<>();
        while (matcher.find()) indices.add(matcher.start());

        int start = 0;
        for (int idx : indices) {
            chunks.add(text.substring(start, idx + 1).trim());
            start = idx + 1;
        }
        String remaining = text.substring(start).trim();
        if (!remaining.isEmpty()) chunks.add(remaining);
        return chunks;
    }

    public static void main(String[] args) throws Exception {
        DeepgramClient client = DeepgramClient.builder().build();

        List<String> chunks = chunkTextBySentence(INPUT_TEXT);

        for (String chunk : chunks) {
            // Request audio as linear16 for streaming playback
            InputStream audioStream = client.speak().v1().audio().generate(
                SpeakV1Request.builder()
                    .text(chunk)
                    .model(AudioGenerateRequestModel.AURA2THALIA_EN)
                    .encoding(AudioGenerateRequestEncoding.LINEAR16)
                    .container(AudioGenerateRequestContainer.NONE)
                    .sampleRate(48000.0)
                    .build()
            );

            // Stream the audio bytes to playback as they arrive
            System.out.println("Playing chunk: " + chunk.substring(0, Math.min(50, chunk.length())) + "...");

            // Play audio using javax.sound (assumes linear16 PCM, 48kHz, mono)
            AudioFormat format = new AudioFormat(48000, 16, 1, true, false);
            DataLine.Info info = new DataLine.Info(SourceDataLine.class, format);
            SourceDataLine line = (SourceDataLine) AudioSystem.getLine(info);
            line.open(format);
            line.start();
            byte[] audioBytes = new byte[4096];
            int bytesRead;
            while ((bytesRead = audioStream.read(audioBytes)) != -1) {
                line.write(audioBytes, 0, bytesRead);
            }
            line.drain();
            line.close();
        }
    }
}
