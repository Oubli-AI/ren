package main

import (
	"bytes"
	"fmt"
	"io"
	"net/http"
	"os"
)

const (
	deepgramURL    = "https://api.deepgram.com/v1/speak?model=aura-2-thalia-en"
	deepgramAPIKey = "DEEPGRAM_API_KEY"
	textPayload    = `{"text": "Hello, how can I help you today? My name is Emily and I'm very glad to meet you. What do you think of this new text-to-speech API?"}`
	outputFilename = "output.mp3"
)

func main() {
	// Create or truncate the output file
	file, err := os.Create(outputFilename)
	if err != nil {
		fmt.Println("Error creating file:", err)
		return
	}
	defer file.Close()

	// Make a POST request to Deepgram API and stream the response
	req, err := http.NewRequest("POST", deepgramURL, bytes.NewBuffer([]byte(textPayload)))
	if err != nil {
		fmt.Println("Error creating request:", err)
		return
	}
	req.Header.Set("Authorization", "Token "+deepgramAPIKey)
	req.Header.Set("Content-Type", "application/json")

	client := &http.Client{}
	resp, err := client.Do(req)
	if err != nil {
		fmt.Println("Error making request:", err)
		return
	}
	defer resp.Body.Close()

	// Copy the response body to the output file as it arrives
	_, err = io.Copy(file, resp.Body)
	if err != nil {
		fmt.Println("Error copying response body to file:", err)
		return
	}

	fmt.Println("Audio streaming and writing completed.")
}
