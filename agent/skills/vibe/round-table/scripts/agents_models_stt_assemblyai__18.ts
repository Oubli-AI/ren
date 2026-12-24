const stream = stt.stream();
for await (const event of stream) {
    // sessionId is set before any speech events arrive
    console.log(stream.sessionId);  // e.g. "676d673c-83fc-4d8a-bd95-bfe23b1c5a50"
    console.log(stream.expiresAt);  // e.g. 1773775624
}

