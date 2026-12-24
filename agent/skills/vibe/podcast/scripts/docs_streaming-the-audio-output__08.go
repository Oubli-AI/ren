package main

import (
	"bytes"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"os"
	"regexp"
)

const (
	DeepgramURL    = "https://api.deepgram.com/v1/speak?model=aura-2-thalia-en"
	DeepgramApiKey = "DEEPGRAM_API_KEY"
	InputText      = "Our story begins in a peaceful woodland kingdom where a lively squirrel named Frolic made his abode high up within a cedar tree's embrace. He was not a usual woodland creature, for he was blessed with an insatiable curiosity and a heart for adventure. Nearby, a glistening river snaked through the landscape, home to a wonder named Splash - a silver-scaled flying fish whose ability to break free from his water-haven intrigued the woodland onlookers. This magical world moved on a rhythm of its own until an unforeseen circumstance brought Frolic and Splash together. One radiant morning, while Frolic was on his regular excursion, and Splash was making his aerial tours, an unpredictable wave playfully tossed and misplaced Splash onto the riverbank. Despite his initial astonishment, Frolic hurriedly and kindly assisted his new friend back to his watery abode. Touched by Frolic's compassion, Splash expressed his gratitude by inviting his friend to share his world. As Splash perched on Frolic's back, he tasted of the forest's bounty, felt the sun’s rays filter through the colors of the trees, experienced the conversations amidst the woods, and while at it, taught the woodland how to blur the lines between earth and water."
	OutputFile     = "output.mp3"
)

// Segment the input text into sentences:
func segmentTextBySentence(text string) []string {
	re := regexp.MustCompile(`[^.!?]+[.!?]`)
	return re.FindAllString(text, -1)
}

func synthesizeAudio(text string, outputFile *os.File) error {
	payload, err := json.Marshal(map[string]string{"text": text})
	if err != nil {
		return err
	}

	req, err := http.NewRequest("POST", DeepgramURL, bytes.NewBuffer(payload))
	if err != nil {
		return err
	}
	req.Header.Set("Authorization", "Token "+DeepgramApiKey)
	req.Header.Set("Content-Type", "application/json")

	client := &http.Client{}
	resp, err := client.Do(req)
	if err != nil {
		return err
	}
	defer resp.Body.Close()

	if resp.StatusCode != http.StatusOK {
		return fmt.Errorf("received non-OK response: %s", resp.Status)
	}

	// Stream the audio data from the response body directly to the output file
	_, err = io.Copy(outputFile, resp.Body)
	if err != nil {
		return err
	}

	return nil
}

func main() {
	segments := segmentTextBySentence(InputText)

	outputFile, err := os.Create(OutputFile)
	if err != nil {
		fmt.Println("Error creating output file:", err)
		return
	}
	defer outputFile.Close()

	// Process each segment in order and stream audio data to the output file
	for _, segment := range segments {
		err := synthesizeAudio(segment, outputFile)
		if err != nil {
			fmt.Println("Error synthesizing audio:", err)
			continue
		}
		fmt.Println("Audio stream finished for segment:", segment)
	}

	fmt.Println("Audio file creation completed.")
}
