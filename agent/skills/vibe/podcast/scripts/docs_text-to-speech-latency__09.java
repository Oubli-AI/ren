import com.deepgram.DeepgramClient;
import com.deepgram.resources.speak.v1.audio.requests.SpeakV1Request;
import com.deepgram.resources.speak.v1.audio.types.AudioGenerateRequestModel;

import java.io.InputStream;
import java.io.FileOutputStream;

// Wait for the entire audio response before playing
DeepgramClient client = DeepgramClient.builder().build();

InputStream audioStream = client.speak().v1().audio().generate(
    SpeakV1Request.builder()
        .text("Hello world!")
        .model(AudioGenerateRequestModel.AURA2THALIA_EN)
        .build()
);

// Save the complete audio file
try (FileOutputStream fos = new FileOutputStream("out.mp3")) {
    audioStream.transferTo(fos);
}
