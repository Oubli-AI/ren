// Main.java (Java example)
// https://github.com/deepgram/deepgram-java-sdk

import java.io.FileOutputStream;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import com.deepgram.DeepgramClient;
import com.deepgram.resources.speak.v1.types.SpeakV1Close;
import com.deepgram.resources.speak.v1.types.SpeakV1CloseType;
import com.deepgram.resources.speak.v1.types.SpeakV1Flush;
import com.deepgram.resources.speak.v1.types.SpeakV1FlushType;
import com.deepgram.resources.speak.v1.types.SpeakV1Text;
import com.deepgram.resources.speak.v1.websocket.V1WebSocketClient;

public class Main {
    public static void main(String[] args) throws Exception {
        DeepgramClient client = DeepgramClient.builder().build();
        V1WebSocketClient wsClient = client.speak().v1().v1WebSocket();
        CountDownLatch closeLatch = new CountDownLatch(1);

        FileOutputStream audioOutput = new FileOutputStream("output.wav");

        wsClient.onSpeakV1Audio(audioData -> {
            try {
                audioOutput.write(audioData.toByteArray());
            } catch (Exception e) {
                System.err.println("Error writing audio: " + e.getMessage());
            }
        });

        wsClient.onFlushed(flushed -> System.out.println("Flush complete"));
        wsClient.onDisconnected(reason -> {
            try { audioOutput.close(); } catch (Exception ignored) {}
            closeLatch.countDown();
        });

        CompletableFuture<Void> connectFuture = wsClient.connect();
        connectFuture.get(10, TimeUnit.SECONDS);

        // Send text chunks
        wsClient.sendText(SpeakV1Text.builder().text("Hello, how can I help you today?").build());

        // Flush to trigger audio generation
        wsClient.sendFlush(SpeakV1Flush.builder().type(SpeakV1FlushType.FLUSH).build());

        Thread.sleep(5000);

        wsClient.sendClose(SpeakV1Close.builder().type(SpeakV1CloseType.CLOSE).build());
        closeLatch.await(10, TimeUnit.SECONDS);
        wsClient.disconnect();

        System.out.println("Audio saved to output.wav");
    }
}
