livekit::RoomOptions options;
options.dynacast = true;

livekit::Room room;
room.connect(ws_url, token, options);

