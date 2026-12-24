import { llm } from '@livekit/agents';

const initialCtx = new llm.ChatContext();
initialCtx.addMessage({
  role: 'user',
  content: [
    'Here is a picture of me',
    llm.createImageContent({ image: 'https://example.com/image.jpg' }),
  ],
});

