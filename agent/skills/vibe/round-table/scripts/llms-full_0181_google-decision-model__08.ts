import { GoogleGenAI } from '@google/genai';
import * as google from '@livekit/agents-plugin-google';

const client = new GoogleGenAI({ vertexai: true, project: 'my-project', location: 'global' });

const decisionModel = new google.DecisionModel({ model: 'gemini-decision-2', client });

