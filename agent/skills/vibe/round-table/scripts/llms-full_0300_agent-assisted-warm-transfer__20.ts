import { LiveKitAPI } from 'livekit-server-sdk';

const api = new LiveKitAPI();

await api.room.moveParticipant(consultRoomName, managerIdentity, customerRoomName);

