import com.deepgram.DeepgramClient;
import com.deepgram.resources.speak.v1.audio.requests.SpeakV1Request;
import com.deepgram.resources.speak.v1.audio.types.AudioGenerateRequestModel;

import java.io.InputStream;
import java.io.FileOutputStream;
import java.util.ArrayList;
import java.util.List;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

public class DynamicChunking {
    static final String INPUT_TEXT = "Our story begins in a peaceful woodland kingdom where a lively squirrel named Frolic made his abode high up within a cedar tree's embrace. He was not a usual woodland creature, for he was blessed with an insatiable curiosity and a heart for adventure. Nearby, a glistening river snaked through the landscape, home to a wonder named Splash - a silver-scaled flying fish whose ability to break free from his water-haven intrigued the woodland onlookers. This magical world moved on a rhythm of its own until an unforeseen circumstance brought Frolic and Splash together. One radiant morning, while Frolic was on his regular excursion, and Splash was making his aerial tours, an unpredictable wave playfully tossed and misplaced Splash onto the riverbank. Despite his initial astonishment, Frolic hurriedly and kindly assisted his new friend back to his watery abode. Touched by Frolic's compassion, Splash expressed his gratitude by inviting his friend to share his world. As Splash perched on Frolic's back, he tasted of the forest's bounty, felt the sun's rays filter through the colors of the trees, experienced the conversations amidst the woods, and while at it, taught the woodland how to blur the lines between earth and water.";

    static final Pattern CLAUSE_BOUNDARIES = Pattern.compile(
        "\\.|\\?|!|;|, (and|but|or|nor|for|yet|so)"
    );
    static final int MAX_CHUNK_LENGTH = 100;

    static List<String> chunkTextDynamically(String text) {
        List<String> chunks = new ArrayList<>();
        Matcher matcher = CLAUSE_BOUNDARIES.matcher(text);
        List<Integer> indices = new ArrayList<>();
        while (matcher.find()) indices.add(matcher.start());

        int start = 0;
        for (int idx : indices) {
            String chunk = text.substring(start, idx + 1).trim();
            if (chunk.length() <= MAX_CHUNK_LENGTH) {
                chunks.add(chunk);
            } else {
                // Split by comma if subchunks have at least 3 words
                String[] subchunks = chunk.split(",");
                StringBuilder temp = new StringBuilder();
                for (String sub : subchunks) {
                    if (temp.length() + sub.length() <= MAX_CHUNK_LENGTH) {
                        temp.append(sub).append(",");
                    } else {
                        if (temp.toString().trim().split("\\s+").length >= 3) {
                            chunks.add(temp.toString().trim());
                        }
                        temp = new StringBuilder(sub + ",");
                    }
                }
                if (temp.length() > 0
                    && temp.toString().trim().split("\\s+").length >= 3) {
                    chunks.add(temp.toString().trim());
                }
            }
            start = idx + 1;
        }

        String remaining = text.substring(start).trim();
        if (!remaining.isEmpty()) {
            for (int i = 0; i < remaining.length(); i += MAX_CHUNK_LENGTH) {
                chunks.add(remaining.substring(
                    i, Math.min(i + MAX_CHUNK_LENGTH, remaining.length())));
            }
        }
        return chunks;
    }

    public static void main(String[] args) throws Exception {
        DeepgramClient client = DeepgramClient.builder().build();

        List<String> textChunks = chunkTextDynamically(INPUT_TEXT);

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
        }
    }
}
