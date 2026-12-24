import com.deepgram.DeepgramClient;
import com.deepgram.resources.speak.v2.audio.requests.SpeakV2Request;
import com.deepgram.resources.speak.v2.audio.types.AudioGenerateRequestEncoding;

import java.io.InputStream;
import java.io.FileOutputStream;

DeepgramClient client = DeepgramClient.builder().build();

// Inline IPA replacements with escaped curly braces
String text = "Take \\{\"word\": \"Azathioprine\", \"pronounce\": \"æzəˈθaɪəpɹiːn\"\\} twice daily with \\{\"word\": \"dupilumab\", \"pronounce\": \"duːˈpɪljuːmæb\"\\}.";

InputStream audioStream = client.speak().v2().audio().generate(
    SpeakV2Request.builder()
        .model("flux-haley-en")
        .text(text)
        .encoding(AudioGenerateRequestEncoding.MP3)
        .build()
);

try (FileOutputStream fos = new FileOutputStream("medical_instructions.mp3")) {
    audioStream.transferTo(fos);
}
