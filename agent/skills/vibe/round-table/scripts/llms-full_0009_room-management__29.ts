import { ServerError } from 'livekit-server-sdk';

try {
  await api.room.createRoom({ name: 'myroom' });
} catch (e) {
  if (e instanceof ServerError) {
    console.error(e.code, e.message);
  }
}

