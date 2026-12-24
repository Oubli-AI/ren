import { TavusAPI } from '@livekit/agents-plugin-tavus';

const tavus = new TavusAPI(); // reads TAVUS_API_KEY
const palId = await tavus.createPal({ defaultFaceId: '<face-id>' });

