% ffmpeg -re -i <input definition> -c:v libx264 -b:v 3M -preset veryfast -profile:v high -c:a libfdk_aac -b:a 128k -f flv "<url from the stream info>/<stream key>"

