import com.deepgram.DeepgramClient;
import com.deepgram.resources.speak.v1.audio.requests.SpeakV1Request;
import com.deepgram.resources.speak.v1.audio.types.AudioGenerateRequestContainer;
import com.deepgram.resources.speak.v1.audio.types.AudioGenerateRequestEncoding;
import com.deepgram.resources.speak.v1.audio.types.AudioGenerateRequestModel;

import java.io.InputStream;
import javax.sound.sampled.*;

// Stream audio output as soon as the first byte arrives
DeepgramClient client = DeepgramClient.builder().build();

InputStream audioStream = client.speak().v1().audio().generate(
    SpeakV1Request.builder()
        .text("Hello world!")
        .model(AudioGenerateRequestModel.AURA2THALIA_EN)
        .encoding(AudioGenerateRequestEncoding.LINEAR16)
        .container(AudioGenerateRequestContainer.NONE)
        .sampleRate(48000.0)
        .build()
);

// Read and play chunks as they arrive
AudioFormat format = new AudioFormat(48000, 16, 1, true, false);
DataLine.Info info = new DataLine.Info(SourceDataLine.class, format);
SourceDataLine outputStream = (SourceDataLine) AudioSystem.getLine(info);
outputStream.open(format);
outputStream.start();
byte[] buffer = new byte[1024];
int bytesRead;
while ((bytesRead = audioStream.read(buffer)) != -1) {
    outputStream.write(buffer, 0, bytesRead);
}
outputStream.drain();
outputStream.close();
