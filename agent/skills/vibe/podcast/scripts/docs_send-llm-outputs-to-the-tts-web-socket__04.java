import com.deepgram.DeepgramClient;
import com.deepgram.resources.speak.v1.websocket.V1WebSocketClient;
import com.deepgram.resources.speak.v1.types.SpeakV1Text;
import com.deepgram.resources.speak.v1.types.SpeakV1Flush;
import com.deepgram.resources.speak.v1.types.SpeakV1FlushType;

import com.openai.OpenAIClient;
import com.openai.models.*;

import java.io.ByteArrayOutputStream;
import java.util.List;
import java.util.concurrent.TimeUnit;

public class ChatGptToTtsWs {
    public static void main(String[] args) throws Exception {
        // OpenAI client (reads OPENAI_API_KEY from env)
        OpenAIClient openai = OpenAIClient.builder().build();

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

        // Stream ChatGPT response and forward each chunk to Deepgram TTS
        openai.chat().completions().createStreaming(
            ChatCompletionCreateParams.builder()
                .model("gpt-4o-mini")
                .addMessage(ChatCompletionSystemMessageParam.builder()
                    .content("You are ChatGPT, an AI assistant. Make your responses concise.")
                    .build())
                .addMessage(ChatCompletionUserMessageParam.builder()
                    .content(question)
                    .build())
                .build()
        ).stream()
         .flatMap(chunk -> chunk.choices().stream())
         .forEach(choice -> {
             String content = choice.delta().content().orElse("");
             if (!content.isEmpty()) {
                 System.out.print(content);
                 wsClient.sendText(
                     SpeakV1Text.builder().text(content).build()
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
