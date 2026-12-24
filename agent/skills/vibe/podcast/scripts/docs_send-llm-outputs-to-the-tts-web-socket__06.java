import com.deepgram.DeepgramClient;
import com.deepgram.resources.speak.v1.websocket.V1WebSocketClient;
import com.deepgram.resources.speak.v1.types.SpeakV1Text;
import com.deepgram.resources.speak.v1.types.SpeakV1Flush;
import com.deepgram.resources.speak.v1.types.SpeakV1FlushType;

import com.anthropic.AnthropicClient;
import com.anthropic.models.*;

import java.io.ByteArrayOutputStream;
import java.util.concurrent.TimeUnit;

public class AnthropicToTtsWs {
    public static void main(String[] args) throws Exception {
        // Anthropic client (reads ANTHROPIC_API_KEY from env)
        AnthropicClient anthropic = AnthropicClient.builder().build();

        // Deepgram TTS WebSocket client (reads DEEPGRAM_API_KEY from env)
        DeepgramClient deepgram = DeepgramClient.builder().build();
        V1WebSocketClient wsClient = deepgram.speak().v1().v1WebSocket();

        ByteArrayOutputStream audioBuffer = new ByteArrayOutputStream();

        wsClient.onSpeakV1Audio(audioData -> {
            byte[] bytes = audioData.toByteArray();
            audioBuffer.write(bytes, 0, bytes.length);
        });

        wsClient.onFlushed(flushed ->
            System.out.println("Flushed received")
        );

        wsClient.connect().get(10, TimeUnit.SECONDS);
        System.out.println("Connected to Deepgram TTS WebSocket");

        String question = "Tell me a story about a dragon.";

        // Stream Claude response and forward each chunk to Deepgram TTS
        anthropic.messages().createStreaming(
            MessageCreateParams.builder()
                .model("claude-opus-4-6")
                .maxTokens(1024)
                .addUserMessage(question)
                .build()
        ).stream()
         .filter(event -> event instanceof ContentBlockDeltaEvent)
         .map(event -> (ContentBlockDeltaEvent) event)
         .forEach(event -> {
             String text = event.delta().text();
             if (text != null && !text.isEmpty()) {
                 System.out.print(text);
                 wsClient.sendText(
                     SpeakV1Text.builder().text(text).build()
                 );
             }
         });

        // Flush remaining audio
        wsClient.sendFlush(
            SpeakV1Flush.builder().type(SpeakV1FlushType.FLUSH).build()
        );

        Thread.sleep(5000);
        wsClient.close();
    }
}
