// Main.java (Java example)
// https://github.com/deepgram/deepgram-java-sdk

import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import com.deepgram.DeepgramClient;
import com.deepgram.resources.speak.v1.audio.requests.SpeakV1Request;

public class Main {
    public static void main(String[] args) throws Exception {
        // Create a client using DEEPGRAM_API_KEY from the environment
        DeepgramClient client = DeepgramClient.builder().build();

        // Generate speech audio
        InputStream audioStream = client.speak().v1().audio().generate(
            SpeakV1Request.builder()
                .text("Hello, how can I help you today?")
                .build()
        );

        // Save to file
        Files.copy(audioStream, Path.of("output.mp3"), StandardCopyOption.REPLACE_EXISTING);
        System.out.println("Audio saved to output.mp3");
    }
}
