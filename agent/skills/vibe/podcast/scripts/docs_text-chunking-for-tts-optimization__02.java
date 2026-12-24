import com.deepgram.DeepgramClient;
import com.deepgram.resources.speak.v1.audio.requests.SpeakV1Request;
import com.deepgram.resources.speak.v1.audio.types.AudioGenerateRequestModel;

import java.io.InputStream;
import java.io.FileOutputStream;
import java.util.ArrayList;
import java.util.List;

public class ChunkByMaxCharacters {
    static final int MAX_CHUNK_SIZE = 200;

    static final String INPUT_TEXT = "Our story begins in a peaceful woodland kingdom where a lively squirrel named Frolic made his abode high up within a cedar tree's embrace. He was not a usual woodland creature, for he was blessed with an insatiable curiosity and a heart for adventure. Nearby, a glistening river snaked through the landscape, home to a wonder named Splash - a silver-scaled flying fish whose ability to break free from his water-haven intrigued the woodland onlookers. This magical world moved on a rhythm of its own until an unforeseen circumstance brought Frolic and Splash together. One radiant morning, while Frolic was on his regular excursion, and Splash was making his aerial tours, an unpredictable wave playfully tossed and misplaced Splash onto the riverbank. Despite his initial astonishment, Frolic hurriedly and kindly assisted his new friend back to his watery abode. Touched by Frolic's compassion, Splash expressed his gratitude by inviting his friend to share his world. As Splash perched on Frolic's back, he tasted of the forest's bounty, felt the sun's rays filter through the colors of the trees, experienced the conversations amidst the woods, and while at it, taught the woodland how to blur the lines between earth and water.";

    static List<String> chunkText(String text, int chunkSize) {
        List<String> chunks = new ArrayList<>();
        String[] words = text.split(" ");
        StringBuilder current = new StringBuilder();
        for (String word : words) {
            if (current.length() + word.length() + 1 <= chunkSize) {
                if (current.length() > 0) current.append(" ");
                current.append(word);
            } else {
                chunks.add(current.toString().trim());
                current = new StringBuilder(word);
            }
        }
        if (current.length() > 0) chunks.add(current.toString().trim());
        return chunks;
    }

    public static void main(String[] args) throws Exception {
        DeepgramClient client = DeepgramClient.builder().build();

        List<String> textChunks = chunkText(INPUT_TEXT, MAX_CHUNK_SIZE);

        for (int i = 0; i < textChunks.size(); i++) {
            String chunk = textChunks.get(i);
            System.out.println("Processing chunk " + (i + 1) + "..." + chunk);
            String filename = "chunk_" + (i + 1) + ".mp3";

            InputStream audioStream = client.speak().v1().audio().generate(
                SpeakV1Request.builder()
                    .text(chunk)
                    .model(AudioGenerateRequestModel.AURA2THALIA_EN)
                    .build()
            );

            try (FileOutputStream fos = new FileOutputStream(filename)) {
                audioStream.transferTo(fos);
            }
            System.out.println("Audio saved to " + filename);
        }
    }
}
