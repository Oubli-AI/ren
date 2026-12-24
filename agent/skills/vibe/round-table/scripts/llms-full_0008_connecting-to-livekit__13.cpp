#include "livekit/livekit.h"

// 1. Initialize the SDK, required once per process.
livekit::initialize(livekit::LogLevel::Info);

// 2. Create the room.
livekit::Room room;

// 3. Connect to the room.
livekit::RoomOptions options;
const bool connected = room.connect(url, token, options);

