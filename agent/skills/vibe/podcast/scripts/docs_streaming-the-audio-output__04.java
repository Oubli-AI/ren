import com.deepgram.DeepgramClient;
import com.deepgram.resources.speak.v1.audio.requests.SpeakV1Request;
import com.deepgram.resources.speak.v1.audio.types.AudioGenerateRequestModel;
import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;

DeepgramClient client = DeepgramClient.builder().build();

InputStream audioStream = client.speak().v1().audio().generate(
    SpeakV1Request.builder()
        .text("Hello, how can I help you today? My name is Emily and I'm very glad to meet you. What do you think of this new text-to-speech API?")
        .model(AudioGenerateRequestModel.AURA2THALIA_EN)
        .build()
);

// Stream audio to file as bytes arrive
Files.copy(audioStream, Path.of("output.mp3"), StandardCopyOption.REPLACE_EXISTING);
System.out.println("Audio download complete");
