--fail-with-body \
--silent \
|| (jq . your_output_file.mp3 && rm your_output_file.mp3)
