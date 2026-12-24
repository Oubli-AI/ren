import com.deepgram.DeepgramClient;
import com.deepgram.resources.speak.v1.audio.requests.SpeakV1Request;
import com.deepgram.resources.speak.v1.audio.types.AudioGenerateRequestModel;
import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.util.regex.*;

DeepgramClient client = DeepgramClient.builder().build();

String inputText = "Our story begins in a peaceful woodland kingdom where a lively squirrel named Frolic made his abode high up within a cedar tree's embrace.";

// Split text by sentence boundaries
List<String> segments = new ArrayList<>();
Matcher m = Pattern.compile("[^.!?]+[.!?]").matcher(inputText);
while (m.find()) segments.add(m.group().trim());

try (OutputStream out = Files.newOutputStream(Path.of("output.mp3"))) {
    for (String segment : segments) {
        InputStream audio = client.speak().v1().audio().generate(
            SpeakV1Request.builder()
                .text(segment)
                .model(AudioGenerateRequestModel.AURA2THALIA_EN)
                .build()
        );
        audio.transferTo(out);
        System.out.println("Audio stream finished for segment: " + segment);
    }
}
System.out.println("Audio file creation completed.");
