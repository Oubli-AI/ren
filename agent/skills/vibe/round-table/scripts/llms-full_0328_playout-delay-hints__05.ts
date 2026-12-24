const room = await api.room.createRoom({
  name: 'my-robot',
  minPlayoutDelay: 0,
  maxPlayoutDelay: 10,
});

