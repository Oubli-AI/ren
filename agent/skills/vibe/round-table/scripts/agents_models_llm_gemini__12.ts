import { readFile } from 'node:fs/promises';
import { GoogleGenAI } from '@google/genai';
import { voice } from '@livekit/agents';
import * as google from '@livekit/agents-plugin-google';

// Load the large static context you want to reuse across requests.
const knowledgeBase = await readFile('knowledge_base.md', 'utf-8');

// Create the cache once.
// The create() method returns a CachedContent object. Pass its server-assigned `name`
// (such as "cachedContents/abc123") to the plugin.
const client = new GoogleGenAI({});
const cache = await client.caches.create({
  model: 'gemini-3.5-flash',
  config: {
    systemInstruction: 'You are a support agent. Answer using the knowledge base.',
    contents: [knowledgeBase],
    ttl: '3600s', // cache expires one hour after creation
  },
});

const session = new voice.AgentSession({
  llm: new google.LLM({ model: 'gemini-3.5-flash', cachedContent: cache.name }),
  // ... tts, stt, vad, turnHandling, etc.
});

