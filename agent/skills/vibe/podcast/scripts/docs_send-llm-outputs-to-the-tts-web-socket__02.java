import com.deepgram.DeepgramClient;
import com.deepgram.resources.speak.v1.websocket.V1WebSocketClient;
import com.deepgram.resources.speak.v1.types.SpeakV1Text;
import com.deepgram.resources.speak.v1.types.SpeakV1Flush;
import com.deepgram.resources.speak.v1.types.SpeakV1FlushType;

import java.io.ByteArrayOutputStream;
import java.util.List;
import java.util.concurrent.TimeUnit;

public class SimpleTextToSpeechWs {
    public static void main(String[] args) throws Exception {
        DeepgramClient client = DeepgramClient.builder().build();
        V1WebSocketClient wsClient = client.speak().v1().v1WebSocket();

        ByteArrayOutputStream audioBuffer = new ByteArrayOutputStream();

        // Handle incoming audio data
        wsClient.onSpeakV1Audio(audioData -> {
            byte[] bytes = audioData.toByteArray();
            audioBuffer.write(bytes, 0, bytes.length);
            System.out.println("Received " + bytes.length + " bytes of audio");
        });

        wsClient.onFlushed(flushed ->
            System.out.println("Flushed received")
        );

        // Connect to the WebSocket
        wsClient.connect().get(10, TimeUnit.SECONDS);
        System.out.println("Connected to Deepgram TTS WebSocket");

        List<String> story = List.of(
            "The sun had just begun to rise over the sleepy town of Millfield.",
            "Emily a young woman in her mid-twenties was already awake and bustling about."
        );

        // Send each text segment
        for (String text : story) {
            System.out.println("Sending: " + text);
            wsClient.sendText(SpeakV1Text.builder().text(text).build());
        }

        // Flush to receive remaining audio
        System.out.println("Flushing...");
        wsClient.sendFlush(
            SpeakV1Flush.builder().type(SpeakV1FlushType.FLUSH).build()
        );

        // Wait for audio to arrive, then close
        Thread.sleep(5000);
        wsClient.close();
    }
}
