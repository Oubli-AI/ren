
## Pipeline nodes and hooks

## Overview

You can fully customize your agent's behavior at multiple **nodes** in the processing path. A node is a point in the path where one process transitions to another. Some example customizations include:

- Use a custom STT, LLM, or TTS provider without a plugin.
- Generate a custom greeting when an agent enters a session.
- Modify STT output to remove filler words before sending it to the LLM.
- Modify LLM output before sending it to TTS to customize pronunciation.
- Update the user interface when an agent or user finishes speaking.

The `Agent` supports the following nodes and hooks. Some nodes are only available for STT-LLM-TTS pipeline models, and others are only available for realtime models.

Lifecycle hooks:

- `on_enter()`: Called after the agent becomes the active agent in a session.
- `on_exit()`: Called before the agent gives control to another agent in the same session.
- `on_user_turn_completed()`: Called when the user's [turn](https://docs.livekit.io/agents/logic/turns.md) has ended, before the agent's reply.
- `on_user_turn_exceeded()`: Called when the user has been speaking long enough to exceed a configured [user turn limit](https://docs.livekit.io/agents/logic/turns.md#user-turn-limit).

STT-LLM-TTS pipeline nodes:

- `stt_node()`: Transcribe input audio to text.
- `llm_node()`: Perform inference and generate a new conversation turn (or tool call).
- `tts_node()`: Synthesize speech from the LLM text output.

Realtime model nodes:

- `realtime_audio_output_node()`: Adjust output audio before publishing to the user.

Transcription node:

- `transcription_node()`: Access transcription timestamps, or adjust pipeline or realtime model transcription before sending to the user.

The following diagrams show the processing path for STT-LLM-TTS pipeline models and realtime models.

**STT-LLM-TTS pipeline**:

![Diagram showing voice pipeline agent processing path.](/images/agents/voice-pipeline-agent.svg)

---

**Realtime model**:

![Diagram showing realtime agent processing path.](/images/agents/realtime-agent.svg)

## How to implement

Override the method within a custom `Agent` subclass, or pass hooks to `Agent.create`, to customize the behavior of your agent at a specific node in the processing path. `Agent.create` hooks receive a `ctx` object first and use `AsyncIterable` inputs and outputs for stream nodes. To use the default implementation, call `Agent.default.<node-name>()`. For instance, this code overrides the STT node while maintaining the default behavior.

**Python**:

```python
async def stt_node(self, audio: AsyncIterable[rtc.AudioFrame], model_settings: ModelSettings) -> Optional[AsyncIterable[stt.SpeechEvent]]:
    # insert custom before STT processing here
    events = Agent.default.stt_node(self, audio, model_settings)
    # insert custom after STT processing here
    return events

```

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';

const agent = voice.Agent.create({
  instructions: 'You are a helpful assistant.',
  sttNode(ctx, audio, modelSettings) {
    // insert custom before STT processing here
    const events = voice.Agent.default.sttNode(ctx.agent, audio, modelSettings);
    // insert custom after STT processing here
    return events;
  },
});

```

## Lifecycle hooks

The following lifecycle hooks are available for customization.

### On enter

The `on_enter` node is called when the agent becomes the active agent in a session. Each session can have only one active agent at a time, which can be read from the `session.agent` property. Change the active agent using [Workflows](https://docs.livekit.io/agents/logic/workflows.md).

For example, to greet the user:

**Python**:

```python
async def on_enter(self):
    await self.session.generate_reply(
        instructions="Greet the user with a warm welcome",
    )

```

---

**Node.js**:

```typescript
const agent = voice.Agent.create({
  onEnter(ctx) {
    ctx.session.generateReply({
      instructions: "Greet the user with a warm welcome",
    });
  },
});

```

### On exit

The `on_exit` node is called before the agent gives control to another agent in the same session as part of a [workflow](https://docs.livekit.io/agents/logic/workflows.md). Use it to save data, say goodbye, or perform other actions and cleanup.

For example, to say goodbye:

**Python**:

```python
async def on_exit(self):
    await self.session.generate_reply(
        instructions="Tell the user a friendly goodbye before you exit.",
    )

```

---

**Node.js**:

```typescript
const agent = voice.Agent.create({
  onExit(ctx) {
    ctx.session.generateReply({
      instructions: "Tell the user a friendly goodbye before you exit.",
    });
  },
});

```

### On user turn completed

The `on_user_turn_completed` node is called when the user's [turn](https://docs.livekit.io/agents/logic/turns.md) has ended, before the agent's reply. Override this method to modify the content of the turn, cancel the agent's reply, or perform other actions.

> ℹ️ **Realtime model turn detection**
> 
> To use the `on_user_turn_completed` node with a [realtime model](https://docs.livekit.io/agents/models/realtime.md), you must configure [turn detection](https://docs.livekit.io/agents/logic/turns.md) to occur in your agent instead of within the realtime model.

The node receives the following parameters:

- `turn_ctx`: The full [`ChatContext`](https://docs.livekit.io/agents/logic/chat-context.md), up to but not including the user's latest message.
- `new_message`: The user's latest message, representing their current turn.

After the node is complete, the `new_message` is added to the chat context.

One common use of this node is [retrieval-augmented generation (RAG)](https://docs.livekit.io/agents/build/external-data.md). You can retrieve context relevant to the newest message and inject it into the chat context for the LLM.

**Python**:

```python
from livekit.agents import ChatContext, ChatMessage

async def on_user_turn_completed(
    self, turn_ctx: ChatContext, new_message: ChatMessage,
) -> None:
    rag_content = await my_rag_lookup(new_message.text_content)
    turn_ctx.add_message(
        role="assistant",
        content=f"Additional information relevant to the user's next message: {rag_content}"
    )

```

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';

const agent = voice.Agent.create({
  instructions: 'You are a helpful assistant.',
  async onUserTurnCompleted(ctx, chatCtx, newMessage) {
    const ragContent = await myRagLookup(newMessage.textContent);
    chatCtx.addMessage({
      role: 'assistant',
      content: `Additional information relevant to the user's next message: ${ragContent}`,
    });
  },
});

```

Additional messages added in this way are not persisted beyond the current turn. To permanently add messages to the chat history, use the `update_chat_ctx` method:

**Python**:

```python
async def on_user_turn_completed(
    self, turn_ctx: ChatContext, new_message: ChatMessage,
) -> None:
    rag_content = await my_rag_lookup(new_message.text_content)
    turn_ctx.add_message(role="assistant", content=rag_content)
    await self.update_chat_ctx(turn_ctx)

```

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';

const agent = voice.Agent.create({
  instructions: 'You are a helpful assistant.',
  async onUserTurnCompleted(ctx, chatCtx, newMessage) {
    const ragContent = await myRagLookup(newMessage.textContent);
    chatCtx.addMessage({
      role: 'assistant',
      content: `Additional information relevant to the user's next message: ${ragContent}`,
    });
    await ctx.agent.updateChatCtx(chatCtx);
  },
});

```

You can also edit the `new_message` object to modify the user's message before it's added to the chat context. For example, you can remove offensive content or add additional context. These changes are persisted to the chat history going forward.

**Python**:

```python
async def on_user_turn_completed(
    self, turn_ctx: ChatContext, new_message: ChatMessage,
) -> None:
    new_message.content = ["... modified message ..."]

```

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';

const agent = voice.Agent.create({
  instructions: 'You are a helpful assistant.',
  onUserTurnCompleted(ctx, chatCtx, newMessage) {
    newMessage.content = ['... modified message ...'];
  },
});

```

To abort generation entirely — for example, in a push-to-talk interface — you can do the following:

**Python**:

```python
async def on_user_turn_completed(
    self, turn_ctx: ChatContext, new_message: ChatMessage,
) -> None:
    if not new_message.text_content:
        # for example, raise StopResponse to stop the agent from generating a reply
        raise StopResponse()

```

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';

const agent = voice.Agent.create({
  instructions: 'You are a helpful assistant.',
  onUserTurnCompleted(ctx, chatCtx, newMessage) {
    if (!newMessage.textContent) {
      // raise StopResponse to stop the agent from generating a reply
      throw new voice.StopResponse();
    }
  },
});

```

You can check the user's turn with a decision model before the agent replies. To do this, use a [decision guardrail](https://docs.livekit.io/agents/logic/decisions.md#guardrails). The `on_user_turn` guardrail checks (`onUserTurn` in Node.js) run after the `on_user_turn_completed` node (`onUserTurnCompleted` in Node.js).

#### Fast pre-response

Use the `on_user_turn_completed` node to speak a short filler phrase, such as "let me think about that", while the main reply is still generating. A smaller, faster model produces the filler. Calling `say` without awaiting the speech handle it returns lets the two run concurrently, which reduces the perceived gap between the user's turn and the agent's response.

To implement this, override `on_user_turn_completed` to build a trimmed context for the fast model, then call `say` with `add_to_chat_ctx=False` so the filler stays out of the main reply's history:

**Python**:

```python
from livekit.agents import Agent, ChatContext, ChatMessage, inference, llm

class PreResponseAgent(Agent):
    def __init__(self):
        super().__init__(
            instructions="You are a helpful assistant.",
            llm=inference.LLM("openai/gpt-6-sol"),
        )
        # A smaller, faster model generates the filler phrase
        self._fast_llm = inference.LLM("openai/gpt-6-luna")
        self._fast_llm_prompt = llm.ChatMessage(
            role="system",
            content=[
                "Generate a short instant response to the user's message with 5 to 10 words.",
                "Do not answer the question directly. Examples: let me think about that, "
                "wait a moment, that's a good question.",
            ],
        )

    async def on_user_turn_completed(
        self, turn_ctx: ChatContext, new_message: ChatMessage,
    ) -> None:
        # Trim the context: drop instructions and tool-call history, keep only recent items
        fast_ctx = turn_ctx.copy(
            exclude_instructions=True,
            exclude_function_call=True,
        ).truncate(max_items=3)
        fast_ctx.items.insert(0, self._fast_llm_prompt)
        fast_ctx.items.append(new_message)

        # Speak the filler without awaiting, so the main reply generates concurrently
        self.session.say(
            self._fast_llm.chat(chat_ctx=fast_ctx).to_str_iterable(),
            add_to_chat_ctx=False,
        )

```

---

**Node.js**:

```typescript
import { inference, llm, toStream, voice } from '@livekit/agents';

const FAST_LLM_PROMPT =
  "Generate a short instant response to the user's message with 5 to 10 words. " +
  'Do not answer the question directly. Examples: let me think about that, ' +
  "wait a moment, that's a good question.";

// A smaller, faster model generates the filler phrase
const fastLLM = new inference.LLM({ model: 'openai/gpt-6-luna' });

const agent = voice.Agent.create({
  instructions: 'You are a helpful assistant.',
  llm: new inference.LLM({ model: 'openai/gpt-6-sol' }),
  onUserTurnCompleted(ctx, turnCtx, newMessage) {
    // Trim the context: drop instructions and tool-call history, keep only recent items
    const fastCtx = turnCtx
      .copy({ excludeInstructions: true, excludeFunctionCall: true })
      .truncate(3);
    fastCtx.items.unshift(llm.ChatMessage.create({ role: 'system', content: FAST_LLM_PROMPT }));
    fastCtx.items.push(newMessage);

    // Stream the filler text from the fast model
    async function* fillerText() {
      for await (const chunk of fastLLM.chat({ chatCtx: fastCtx })) {
        if (chunk.delta?.content) yield chunk.delta.content;
      }
    }

    // Speak the filler without awaiting, so the main reply generates concurrently
    // say() takes a ReadableStream, so wrap the async generator with toStream()
    ctx.session.say(toStream(fillerText()), { addToChatCtx: false });
  },
});

```

### On user turn exceeded

The `on_user_turn_exceeded` node is called when the user has been speaking long enough to trip a configured [user turn limit](https://docs.livekit.io/agents/logic/turns.md#user-turn-limit). The node lets the agent step in when a caller keeps talking past the configured `max_words` or `max_duration` threshold. The node is only invoked when at least one threshold is set in `turn_handling.user_turn_limit`.

The node receives a `UserTurnExceededEvent` with the following fields:

- `transcript`: Transcript from the current uncommitted user turn. Previous turns in the accumulation window are already in the chat context.
- `accumulated_transcript`: Full transcript since the user started speaking in the current accumulation window. In Node.js, this field is `accumulatedTranscript`.
- `accumulated_word_count`: Total word count across the accumulation window. In Node.js, this field is `accumulatedWordCount`.
- `duration`: Wall-clock duration of the accumulation window. Python uses seconds and Node.js uses milliseconds.

The default implementation calls `session.generate_reply` with `allow_interruptions=False` and `tool_choice="none"` to respond with a short reply. The user cannot interrupt the default reply.

Override the node to customize the behavior. For example, to deliver a prewritten response with `say` instead of generating a new reply:

**Python**:

```python
from livekit.agents import Agent, UserTurnExceededEvent

class MyAgent(Agent):
    async def on_user_turn_exceeded(self, ev: UserTurnExceededEvent) -> None:
        await self.session.say("Sorry to jump in. Can I help with anything specific?")

```

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';

class MyAgent extends voice.Agent {
  async onUserTurnExceeded(ev: voice.UserTurnExceededEvent): Promise<void> {
    await this.session.say('Sorry to jump in. Can I help with anything specific?');
  }
}

```

The framework skips the `on_user_turn_exceeded` callback if the agent enters the `speaking` state before the threshold fires. This happens when the user pauses long enough for end-of-utterance detection to end their turn naturally and the agent's normal reply starts playing.

## STT-LLM-TTS pipeline nodes

The following nodes are available for STT-LLM-TTS pipeline models.

### STT node

The `stt_node` transcribes audio frames into speech events, converting user audio input into text for the LLM. By default, this node uses the Speech-To-Text (STT) capability from the current agent. If the STT implementation doesn't support streaming natively, a Voice Activity Detection (VAD) mechanism wraps the STT.

You can override this node to implement:

- Custom pre-processing of audio frames
- Additional buffering mechanisms
- Alternative STT strategies
- Post-processing of the transcribed text

To use the default implementation, call `Agent.default.stt_node()`.

This example adds a noise filtering step:

**Python**:

```python
from livekit import rtc
from livekit.agents import ModelSettings, stt, Agent
from typing import AsyncIterable, Optional

async def stt_node(
    self, audio: AsyncIterable[rtc.AudioFrame], model_settings: ModelSettings
) -> Optional[AsyncIterable[stt.SpeechEvent]]:
    async def filtered_audio():
        async for frame in audio:
            # insert custom audio preprocessing here
            yield frame

    async for event in Agent.default.stt_node(self, filtered_audio(), model_settings):
        # insert custom text postprocessing here
        yield event

```

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';

const agent = voice.Agent.create({
  instructions: 'You are a helpful assistant.',
  async *sttNode(ctx, audio, modelSettings) {
    // Create a transformed audio stream
    async function* filteredAudio() {
      for await (const frame of audio) {
        // insert custom audio preprocessing here
        yield frame;
      }
    }

    const events = await voice.Agent.default.sttNode(
      ctx.agent,
      filteredAudio(),
      modelSettings,
    );
    if (!events) return;

    for await (const event of events) {
      // insert custom text postprocessing here
      yield event;
    }
  },
});

```

### LLM node

The `llm_node` is responsible for performing inference based on the current chat context and creating the agent's response or tool calls. It may yield plain text (as `str`) for straightforward text generation, or `llm.ChatChunk` objects that can include text and optional tool calls. `ChatChunk` is helpful for capturing more complex outputs such as function calls, usage statistics, or other metadata.

You can override this node to:

- Customize how the LLM is used
- Modify the chat context prior to inference
- Adjust how tool invocations and responses are handled
- Implement a custom LLM provider without a plugin

To use the default implementation, call `Agent.default.llm_node()`.

**Python**:

```python
from livekit.agents import ModelSettings, llm, FunctionTool, Agent
from typing import AsyncIterable

async def llm_node(
    self,
    chat_ctx: llm.ChatContext,
    tools: list[FunctionTool],
    model_settings: ModelSettings
) -> AsyncIterable[llm.ChatChunk]:
    # Insert custom preprocessing here
    async for chunk in Agent.default.llm_node(self, chat_ctx, tools, model_settings):
        # Insert custom postprocessing here
        yield chunk

```

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';

const agent = voice.Agent.create({
  instructions: 'You are a helpful assistant.',
  async *llmNode(ctx, chatCtx, toolCtx, modelSettings) {
    // Insert custom preprocessing here
    const stream = await voice.Agent.default.llmNode(
      ctx.agent,
      chatCtx,
      toolCtx,
      modelSettings,
    );
    if (!stream) return;

    for await (const chunk of stream) {
      // Insert custom postprocessing here
      yield chunk;
    }
  },
});

```

#### Send an early response to TTS

By default, the agent waits for the LLM node to finish before sending its output to the TTS node. Sometimes you want to flush part of a response to TTS right away — for example, a filler phrase like "One moment" while a slow tool call completes in the background.

To do this, emit a `FlushSentinel` from your LLM node. `FlushSentinel` is a marker that acts as a segment boundary. In Python it's a class you instantiate (`FlushSentinel()`); in Node.js it's a symbol you yield directly (`FlushSentinel`). When the pipeline encounters one in the stream, it immediately sends all text produced so far to the TTS node for synthesis without waiting for the node to finish. Any text produced after the sentinel begins a new speech segment.

> ℹ️ **Each segment plays out independently**
> 
> A `FlushSentinel` creates a hard playout boundary. Each section of the reply is synthesized in a separate TTS pass, played as a separate audio segment, and emitted as a separate transcript segment. Segments are synthesized sequentially, with the next segment starting while the previous one is still playing. Without a `FlushSentinel`, the entire reply is a single segment.

In this example, the LLM node checks whether the model responded with only a `get_weather` tool call and no accompanying text. Without the filler, the user would hear silence until the tool finishes. The flush sends a spoken acknowledgment to TTS immediately while the tool result is still being processed:

**Python**:

```python
import asyncio
from collections.abc import AsyncIterable

from livekit.agents import Agent, FlushSentinel, ModelSettings, llm

async def llm_node(
    self,
    chat_ctx: llm.ChatContext,
    tools: list[llm.FunctionTool],
    model_settings: ModelSettings,
) -> AsyncIterable[llm.ChatChunk | FlushSentinel]:
    called_tools: list[llm.FunctionToolCall] = []
    has_text_message = False
    async for chunk in Agent.default.llm_node(self, chat_ctx, tools, model_settings):
        if isinstance(chunk, llm.ChatChunk) and chunk.delta:
            if chunk.delta.content:
                has_text_message = True
            if chunk.delta.tool_calls:
                called_tools.extend(chunk.delta.tool_calls)
        yield chunk

    # If the model only called get_weather (with no text of its own), speak a
    # filler phrase right away instead of waiting for the tool result.
    tool_names = [tool.name for tool in called_tools]
    if not has_text_message and "get_weather" in tool_names:
        yield "One moment while I look that up. "
        # Send the filler phrase to TTS immediately, ending the current
        # segment and starting a new one.
        yield FlushSentinel()

        # Simulate additional processing, then speak the rest.
        await asyncio.sleep(3)
        yield "Okay, I found what you were looking for. "

```

---

**Node.js**:

```typescript
import { FlushSentinel, delay, voice } from '@livekit/agents';

const agent = voice.Agent.create({
  instructions: 'You are a helpful assistant.',
  async *llmNode(ctx, chatCtx, toolCtx, modelSettings) {
    const stream = await voice.Agent.default.llmNode(ctx.agent, chatCtx, toolCtx, modelSettings);
    if (!stream) return;

    const calledTools: string[] = [];
    let hasTextMessage = false;
    for await (const chunk of stream) {
      if (typeof chunk !== 'string' && chunk !== FlushSentinel && chunk.delta) {
        if (chunk.delta.content) hasTextMessage = true;
        if (chunk.delta.toolCalls) {
          calledTools.push(...chunk.delta.toolCalls.map((toolCall) => toolCall.name));
        }
      }
      yield chunk;
    }

    // If the model only called getWeather (with no text of its own), speak a
    // filler phrase right away instead of waiting for the tool result.
    if (!hasTextMessage && calledTools.includes('getWeather')) {
      yield 'One moment while I look that up. ';
      // Send the filler phrase to TTS immediately, ending the current
      // segment and starting a new one.
      yield FlushSentinel;

      // Simulate additional processing, then speak the rest.
      await delay(3000);
      yield 'Okay, I found what you were looking for. ';
    }
  },
});

```

Although the reply plays out as separate segments, the agent records it as a single assistant message in the conversation history. Interruptions are handled per segment: if the user interrupts, segments that already finished playing are kept, and the segment in progress is truncated at the point of interruption. The whole reply remains one `SpeechHandle`, so the `speech_created` event fires once regardless of how many segments the reply contains.

> 🔀 **Behavior change: Flushed replies**
> 
> Per-segment playout was introduced in `livekit-agents` 1.6.0 (Python) and `@livekit/agents` 1.4.6 (Node.js). In earlier versions, a flushed reply played as one continuous audio stream with a single transcript segment.

### TTS node

The `tts_node` synthesizes audio from text segments, converting the LLM output into speech. By default, this node uses the Text-To-Speech capability from the agent. If the TTS implementation doesn't support streaming natively, it uses a sentence tokenizer to split text for incremental synthesis.

You can override this node to:

- Provide different text chunking behavior
- Implement a custom TTS engine
- [Add custom pronunciation rules](https://docs.livekit.io/agents/multimodality/audio/customization.md#pronunciation)
- [Adjust the volume of the audio output](https://docs.livekit.io/agents/multimodality/audio/customization.md#volume)
- Apply any other specialized audio processing

To use the default implementation, call `Agent.default.tts_node()`.

**Python**:

```python
from livekit import rtc
from livekit.agents import ModelSettings, Agent
from typing import AsyncIterable

async def tts_node(
    self, text: AsyncIterable[str], model_settings: ModelSettings
) -> AsyncIterable[rtc.AudioFrame]:
    # Insert custom text processing here
    async for frame in Agent.default.tts_node(self, text, model_settings):
        # Insert custom audio processing here
        yield frame

```

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';
import type { AudioFrame } from '@livekit/rtc-node';

const agent = voice.Agent.create({
  instructions: 'You are a helpful assistant.',
  async *ttsNode(ctx, text, modelSettings) {
    const audioStream = await voice.Agent.default.ttsNode(
      ctx.agent,
      text,
      modelSettings,
    );
    if (!audioStream) return;

    for await (const frame of audioStream) {
      // Insert custom audio processing here
      yield frame;
    }
  },
});

```

#### Speeding up output audio

You can modify the agent's output audio before its playout by adding a processor to the `tts_node`. For example, you can speed up the agent's speech by time-stretching the audio without changing its pitch. The same processor also works for the realtime audio output node when using a realtime model.

The following example time stretches the audio by a configurable speed factor. A speed factor greater than `1.0` speeds up the speech, while a value less than `1.0` slows it down.

**Python**:

> ℹ️ **Install librosa**
> 
> This example uses [`librosa`](https://librosa.org/) for time stretching. Install it with `pip install librosa`.

The frames are buffered into 100 ms chunks with `AudioByteStream` before processing:

```python
from collections.abc import AsyncIterable

import librosa
import numpy as np

from livekit import rtc
from livekit.agents import Agent, ModelSettings, utils


class MyAgent(Agent):
    def __init__(self, *, speed_factor: float = 1.2) -> None:
        super().__init__(
            instructions="You are a helpful voice AI assistant.",
        )
        self.speed_factor = speed_factor

    async def tts_node(self, text: AsyncIterable[str], model_settings: ModelSettings):
        return self._process_audio_stream(
            Agent.default.tts_node(self, text, model_settings)
        )

    async def realtime_audio_output_node(
        self, audio: AsyncIterable[rtc.AudioFrame], model_settings: ModelSettings
    ) -> AsyncIterable[rtc.AudioFrame]:
        return self._process_audio_stream(
            Agent.default.realtime_audio_output_node(self, audio, model_settings)
        )

    async def _process_audio_stream(
        self, audio: AsyncIterable[rtc.AudioFrame]
    ) -> AsyncIterable[rtc.AudioFrame]:
        stream: utils.audio.AudioByteStream | None = None
        async for frame in audio:
            if stream is None:
                stream = utils.audio.AudioByteStream(
                    sample_rate=frame.sample_rate,
                    num_channels=frame.num_channels,
                    samples_per_channel=frame.sample_rate // 10,  # 100ms
                )
            for f in stream.push(frame.data):
                yield self._process_audio(f)

        for f in stream.flush():
            yield self._process_audio(f)

    def _process_audio(self, frame: rtc.AudioFrame) -> rtc.AudioFrame:
        # time-stretch without pitch change
        audio_data = np.frombuffer(frame.data, dtype=np.int16)
        stretched = librosa.effects.time_stretch(
            audio_data.astype(np.float32) / np.iinfo(np.int16).max,
            rate=self.speed_factor,
        )
        stretched = (stretched * np.iinfo(np.int16).max).astype(np.int16)
        return rtc.AudioFrame(
            data=stretched.tobytes(),
            sample_rate=frame.sample_rate,
            num_channels=frame.num_channels,
            samples_per_channel=stretched.shape[-1],
        )

```

---

**Node.js**:

> ℹ️ **Install soundtouchjs**
> 
> This example uses [`soundtouchjs`](https://www.npmjs.com/package/soundtouchjs) for time stretching. Install it with `pnpm add soundtouchjs`.

`SoundTouch` buffers audio internally and emits stretched frames as they become ready. It processes interleaved stereo floats, so each mono frame is converted to floats for processing and back to 16-bit PCM afterward:

```typescript
import { voice } from '@livekit/agents';
import { AudioFrame } from '@livekit/rtc-node';
import { SoundTouch } from 'soundtouchjs';

function createAgent(speedFactor = 1.2) {
  async function* processAudioStream(source: AsyncIterable<AudioFrame>): AsyncIterable<AudioFrame> {
    const soundTouch = new SoundTouch();
    soundTouch.tempo = speedFactor;
    let sampleRate = 24000;
    let channels = 1;

    // pull every stretched frame SoundTouch has buffered so far
    function* drain() {
      const output = soundTouch.outputBuffer;
      while (output.frameCount > 0) {
        const frames = output.frameCount;
        const interleaved = new Float32Array(frames * 2);
        output.receiveSamples(interleaved, frames);

        const data = new Int16Array(frames);
        for (let f = 0; f < frames; f++) {
          const sample = Math.max(-1, Math.min(1, interleaved[f * 2]));
          data[f] = Math.round(sample * 0x7fff);
        }
        yield new AudioFrame(data, sampleRate, channels, frames);
      }
    }

    for await (const frame of source) {
      sampleRate = frame.sampleRate;
      channels = frame.channels;

      // duplicate the mono channel into interleaved stereo floats
      const samples = frame.samplesPerChannel;
      const stereo = new Float32Array(samples * 2);
      for (let f = 0; f < samples; f++) {
        const sample = frame.data[f] / 0x8000;
        stereo[f * 2] = sample;
        stereo[f * 2 + 1] = sample;
      }

      soundTouch.inputBuffer.putSamples(stereo, 0, samples);
      soundTouch.process();
      yield* drain();
    }

    soundTouch.process();
    yield* drain();
  }

  return voice.Agent.create({
    instructions: 'You are a helpful voice AI assistant.',
    async ttsNode(ctx, text, modelSettings) {
      const source = await voice.Agent.default.ttsNode(ctx.agent, text, modelSettings);
      return source ? processAudioStream(source) : null;
    },
    async realtimeAudioOutputNode(ctx, audio, modelSettings) {
      const source = await voice.Agent.default.realtimeAudioOutputNode(
        ctx.agent,
        audio,
        modelSettings,
      );
      return source ? processAudioStream(source) : null;
    },
  });
}

```

## Realtime model nodes

The following nodes are available for realtime models.

### Realtime audio output node

The `realtime_audio_output_node` is called when a realtime model outputs speech. This allows you to modify the audio output before it's sent to the user. For example, you can [adjust the volume of the audio output](https://docs.livekit.io/agents/multimodality/audio/customization.md#volume).

To use the default implementation, call `Agent.default.realtime_audio_output_node()`.

**Python**:

```python
from livekit.agents import ModelSettings, rtc, Agent
from typing import AsyncIterable

async def realtime_audio_output_node(
    self, audio: AsyncIterable[rtc.AudioFrame], model_settings: ModelSettings
) -> AsyncIterable[rtc.AudioFrame]:
    # Insert custom audio preprocessing here
    async for frame in Agent.default.realtime_audio_output_node(self, audio, model_settings):
        # Insert custom audio postprocessing here
        yield frame

```

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';

const agent = voice.Agent.create({
  instructions: 'You are a helpful assistant.',
  async *realtimeAudioOutputNode(ctx, audio, modelSettings) {
    // Insert custom audio preprocessing here
    const outputStream = await voice.Agent.default.realtimeAudioOutputNode(
      ctx.agent,
      audio,
      modelSettings,
    );

    if (!outputStream) return;

    for await (const frame of outputStream) {
      // Insert custom audio postprocessing here
      yield frame;
    }
  },
});

```

## Transcription node

The `transcription_node` is part of the forwarding path for [agent transcriptions](https://docs.livekit.io/agents/build/text.md#transcriptions) and can be used to adjust or post-process text coming from an LLM (or any other source) into a final transcribed form. It may also be used to access [transcription timestamps](https://docs.livekit.io/agents/build/text.md#tts-aligned-transcriptions) for TTS-aligned transcriptions.

By default, the node simply passes the transcription to the task that forwards it to the designated output. You can override this node to:

- Clean up formatting
- Fix punctuation
- Strip unwanted characters
- Perform any other text transformations
- Access [transcription timestamps](https://docs.livekit.io/agents/build/text.md#tts-aligned-transcriptions) for TTS-aligned transcriptions

To use the default implementation, call `Agent.default.transcription_node()`.

**Python**:

```python
from livekit.agents import ModelSettings
from typing import AsyncIterable

async def transcription_node(self, text: AsyncIterable[str], model_settings: ModelSettings) -> AsyncIterable[str]:
    async for delta in text:
        yield delta.replace("😘", "")

```

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';

const agent = voice.Agent.create({
  instructions: 'You are a helpful assistant.',
  async *transcriptionNode(ctx, text, modelSettings) {
    for await (const chunk of text) {
      // chunk may be a plain string or a TimedString (for TTS-aligned transcriptions)
      yield typeof chunk === 'string' ? chunk.replace('😘', '') : chunk;
    }
  },
});

```

## Examples

The following examples demonstrate advanced usage of nodes and hooks:

- **[Restaurant Agent](https://docs.livekit.io/reference/recipes/restaurant-agent.md)**: A restaurant front-of-house agent demonstrates the `on_enter` and `on_exit` lifecycle hooks.

- **[LLM Output Replacement](https://docs.livekit.io/reference/recipes/replacing_llm_output.md)**: Remove chain-of-thought reasoning from the LLM stream so it doesn't reach TTS or chat history.

- **[LLM Content Filter](https://docs.livekit.io/reference/recipes/llm_powered_content_filter.md)**: Implement content filtering in the `llm_node`.

---

#### Turn detection & interruptions

---

## Turns overview

## Overview

Turn detection is the process of determining when a user begins or ends their "turn" in a conversation. This lets the agent know when to start listening and when to respond.

Most turn detection techniques rely on voice activity detection (VAD) to detect periods of silence in user input. The agent applies heuristics to the VAD data to perform phrase endpointing, which determines the end of a sentence or thought. The agent can use endpoints alone or apply a model that understands the meaning of speech to determine when a turn is complete.

Effective turn detection and interruption management is essential to great voice AI experiences.

This page covers user-side detection and interruption handling. Turn-taking is also affected by features that live in other parts of the agent pipeline (preemptive generation, voice isolation, and agent-side speech scheduling) that don't fit cleanly into either category. For a recommended starting config that combines all of these, plus a troubleshooting matrix, see [Turn-taking tuning](https://docs.livekit.io/agents/logic/turns/tuning.md).

## Turn detection

Turn detection determines when the user has finished speaking (so the agent can respond) and when the user starts speaking mid-response (so the agent can yield).

LiveKit supports multiple detection strategies and optional features that work together to make turn-taking feel natural:

- **Detection modes**: Choose how the session determines when a user turn is complete. For most agents, use LiveKit's [turn detector model](#turn-detector-model). It's the default, and it handles the widest range of conversations. The other modes are for specific situations:

  | Mode | When to use it |
  | --- | --- |
  | [Turn detector model](#turn-detector-model) | **Recommended for most agents, and the default.** Predicts end of turn from both the meaning of speech and its acoustic properties, on top of VAD. |
  | [Realtime models](#realtime-models) | When using a realtime LLM (for example, the OpenAI Realtime API or Gemini Live API), rely on its built-in server-side detection or pair it with the turn detector model. |
  | [VAD only](#vad-only) | When you need minimal latency, or support for a spoken language the turn detector model doesn't cover. |
  | [STT endpointing](#stt-endpointing) | When you're already using an STT with its own turn detection (for example, AssemblyAI or Deepgram Flux). |
  | [Manual turn control](#manual) | For push-to-talk or fully explicit control over turn boundaries. |
- **Supporting features**: Regardless of detection mode, you can tune behavior with additional turn handling options. The following features are available in addition to turn detection modes to make turn-taking feel natural:

  | Feature | Description |
  | --- | --- |
  | [Endpointing delay](#endpointing-configuration) | Controls how long the agent waits after speech (or after an STT end-of-utterance signal) before treating the turn as complete. Use fixed `min_delay` and `max_delay`, or dynamic endpointing (Python only) to adapt the delay based on session pause statistics. |
  | [Adaptive interruption handling](#adaptive-interruption-handling) | Controls how the agent detects and reacts when the user speaks while the agent is talking. Adaptive interruption handling can distinguish true interruptions from conversational backchanneling. |
  | [VAD](https://docs.livekit.io/agents/logic/turns/vad.md) | Use VAD in addition to turn detection modes to improve end-of-turn timing and interruption responsiveness. |
  | [Noise cancellation](#noise-cancellation) | Enhanced noise cancellation improves the quality of turn detection and speech-to-text (STT) for voice AI apps by reducing background noise. |

### Turn detector model

The turn detector model is the recommended way to achieve the natural behavior of an agent that listens while the user speaks and replies after they finish their thought. It's also the default: `AgentSession` enables the [multimodal turn detector](https://docs.livekit.io/agents/logic/turns/turn-detector.md#audio-turn-detector) automatically, so most agents need no turn-detection configuration at all.

It's built for the STT-LLM-TTS pipeline alongside a VAD:

- **[LiveKit turn detector](https://docs.livekit.io/agents/logic/turns/turn-detector.md)**: Audio and text models that detect end of turn from the meaning of speech.

- **[Silero VAD](https://docs.livekit.io/agents/logic/turns/vad.md)**: Silero VAD model for voice activity detection.

The following example uses the recommended [multimodal turn detector](https://docs.livekit.io/agents/logic/turns/turn-detector.md#audio-turn-detector):

**Python**:

```python
from livekit.agents import AgentSession, TurnHandlingOptions, inference

session = AgentSession(
    turn_handling=TurnHandlingOptions(
        turn_detection=inference.TurnDetector(),
    ),
    # ... stt, tts, llm, etc.
)

```

---

**Node.js**:

```typescript
import { inference, voice } from '@livekit/agents';

const session = new voice.AgentSession({
  turnHandling: {
    turnDetection: new inference.TurnDetector(),
  },
  // ... stt, tts, llm, etc.
});

```

See the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md) for a complete example.

### Realtime models

Realtime models include built-in turn detection options based on VAD and other techniques. Set the `turn_detection` parameter to `"realtime_llm"` and configure the realtime model's turn detection options directly.

You can also use the [LiveKit turn detector](https://docs.livekit.io/agents/logic/turns/turn-detector.md) with realtime models.

- **[OpenAI Realtime API turn detection](https://docs.livekit.io/agents/models/realtime/openai.md#turn-detection)**: Turn detection options for the OpenAI Realtime API.

- **[Gemini Live API turn detection](https://docs.livekit.io/agents/models/realtime/gemini.md#turn-detection)**: Turn detection options for the Gemini Live API.

#### Interruption in realtime mode

When you use a realtime model with server-side turn detection, the model decides when the user is interrupting. The agent forwards user audio to the model unchanged and reacts to the model's interruption signal directly. As a result, [InterruptionOptions](https://docs.livekit.io/reference/agents/turn-handling-options.md#interruptionoptions) mostly does not apply: `enabled` must remain `True`, `discard_audio_if_uninterruptible` still gates buffered audio, and every other field is ignored. Tune interruption on the model itself instead. For example, the OpenAI Realtime API exposes `threshold`, `prefix_padding_ms`, and `silence_duration_ms` on its server VAD `TurnDetection` object (and `eagerness` and `interrupt_response` for semantic VAD).

> 🔥 **Disabling interruptions is a hard error**
> 
> With a realtime model that has server-side turn detection enabled, the SDK rejects `turn_handling.interruption.enabled=False` at session start with a `ValueError`. To disable user interruptions for a realtime model, set the model's own `turn_detection=None` and use VAD on the `AgentSession` instead.

`discard_audio_if_uninterruptible` controls whether buffered user audio is forwarded to the realtime session while the agent is in a non-interruptible utterance.

The following telephony-friendly configuration uses server VAD with a higher threshold for noisy phone audio and a tighter silence window for quicker turn closing.

**Python**:

```python
from livekit.agents import AgentSession
from livekit.plugins.openai import realtime
from openai.types.beta.realtime.session import TurnDetection

session = AgentSession(
    llm=realtime.RealtimeModel(
        turn_detection=TurnDetection(
            type="server_vad",
            threshold=0.7,            # less sensitive (better for noisy phone audio)
            prefix_padding_ms=300,
            silence_duration_ms=400,  # tighter silence window for snappier turn closing
        ),
    ),
    # ... tts, etc.
)

```

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';
import * as openai from '@livekit/agents-plugin-openai';

const session = new voice.AgentSession({
  llm: new openai.realtime.RealtimeModel({
    turnDetection: {
      type: 'server_vad',
      threshold: 0.7,
      prefix_padding_ms: 300,
      silence_duration_ms: 400,
    },
  }),
  // ... tts, etc.
});

```

For the full set of provider-side options, see [OpenAI Realtime API turn detection](https://docs.livekit.io/agents/models/realtime/openai.md#turn-detection) or [Gemini Live API turn detection](https://docs.livekit.io/agents/models/realtime/gemini.md#turn-detection).

#### Client-side turn-taking with realtime models

Instead of relying on the model's server-side turn detection, you can let the agent handle turn-taking itself with VAD and the [turn detector](#turn-detector-model). The model still transcribes and buffers audio, but the agent decides when each turn ends, so [InterruptionOptions](https://docs.livekit.io/reference/agents/turn-handling-options.md#interruptionoptions) apply as they do for an STT-LLM-TTS pipeline. This includes [adaptive interruption handling](https://docs.livekit.io/agents/logic/turns/adaptive-interruption-handling.md), which filters conversational backchanneling without requiring an STT.

This works with realtime models that can hand turn-taking to the client, such as the OpenAI Realtime API (including Azure OpenAI). Models that keep turn-taking on their own signals, such as the Gemini Live API, don't support client-side turn-taking. To use it, turn off the model's own server-side turn detection and configure client-side turn-taking on the session with an explicit turn detector, `vad`, `manual`, or an explicit interruption `mode`.

**Python**:

```python
from livekit.agents import AgentSession, TurnHandlingOptions, inference
from livekit.plugins import silero
from livekit.plugins.openai import realtime

session = AgentSession(
    # turn off the model's server-side turn detection so the agent drives turn-taking
    llm=realtime.RealtimeModel(turn_detection=None),
    vad=silero.VAD.load(),
    turn_handling=TurnHandlingOptions(
        turn_detection=inference.TurnDetector(),
    ),
    # ... tts, etc.
)

```

---

**Node.js**:

```typescript
import { inference, voice } from '@livekit/agents';
import * as openai from '@livekit/agents-plugin-openai';
import * as silero from '@livekit/agents-plugin-silero';

const session = new voice.AgentSession({
  // turn off the model's server-side turn detection so the agent drives turn-taking
  llm: new openai.realtime.RealtimeModel({ turnDetection: null }),
  vad: await silero.VAD.load(),
  turnHandling: {
    turnDetection: new inference.TurnDetector(),
  },
  // ... tts, etc.
});

```

##### Automatic disable in Python

Available in:
- [ ] Node.js
- [x] Python

Configuring client-side turn-taking with a supported model turns off the model's server-side turn detection automatically, so `turn_detection=None` is optional.

### VAD only

Use VAD-only detection when you need minimal latency or support for a spoken language the [turn detector model](#turn-detector-model) doesn't cover. To use VAD alone, set `turn_detection="vad"`.

**Python**:

```python
session = AgentSession(
    turn_handling=TurnHandlingOptions(
        turn_detection="vad",
    ),
    # ... stt, tts, llm, etc.
)

```

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';

const session = new voice.AgentSession({
  turnHandling: {
    turnDetection: 'vad',
  },
  // ... stt, tts, llm, etc.
});

```

### STT endpointing

Some STT providers, such as [AssemblyAI](https://docs.livekit.io/agents/models/stt/assemblyai.md) and [Deepgram Flux](https://docs.livekit.io/agents/models/stt/deepgram.md), include their own turn detection. If you're already using one, you can rely on it directly instead of the [turn detector model](#turn-detector-model).

The session's bundled VAD continues to handle interruption detection, so the agent stays responsive while the STT determines turn boundaries.

To use STT endpointing, set `turn_detection="stt"` and provide an STT plugin.

**Python**:

```python
session = AgentSession(
    turn_handling=TurnHandlingOptions(
        turn_detection="stt",
    ),
    stt=assemblyai.STT(),  # AssemblyAI is the recommended STT plugin for STT-based endpointing
    # ... tts, llm, etc.
)

```

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';
import * as assemblyai from '@livekit/agents-plugin-assemblyai';

const session = new voice.AgentSession({
  stt: new assemblyai.STT(), // AssemblyAI is the recommended STT plugin for STT-based endpointing
  turnHandling: {
    turnDetection: 'stt',
  },
  // ... tts, llm, etc.
});

```

#### Additional endpointing configuration options

You can configure additional endpointing behavior using the `endpointing` key in the turn handling options. By default, the agent uses fixed endpointing and always uses the configured `min_delay` and `max_delay`. With dynamic endpointing, the agent adapts the delay within that range based on session pause statistics, so turn-taking can feel more responsive over time.

To learn more, see the [EndpointingOptions](https://docs.livekit.io/reference/agents/turn-handling-options.md#endpointingoptions) reference.

### Manual turn control

For push-to-talk or fully explicit control over turn boundaries, disable automatic turn detection by setting `turn_detection="manual"` in the turn handling options for the `AgentSession`.

You can control the user's turn with `session.interrupt()`, `session.clear_user_turn()`, and `session.commit_user_turn()` methods.

> 💡 **Manual control vs. text-only sessions**
> 
> This is different from toggling audio input/output for [text-only sessions](https://docs.livekit.io/agents/build/text.md#text-only-sessions).

For instance, you can use this to implement a push-to-talk interface. Here is a simple example using [RPC](https://docs.livekit.io/transport/data/rpc.md) methods that the frontend can call:

**Python**:

```python
session = AgentSession(
    turn_handling=TurnHandlingOptions(
        turn_detection="manual",
    ),
    # ... stt, tts, llm, etc.
)

# Disable audio input at the start
session.input.set_audio_enabled(False)

# When user starts speaking
@ctx.room.local_participant.register_rpc_method("start_turn")
async def start_turn(data: rtc.RpcInvocationData):
    session.interrupt()  # Stop any current agent speech
    session.clear_user_turn()  # Clear any previous input
    session.input.set_audio_enabled(True)  # Start listening

# When user finishes speaking
@ctx.room.local_participant.register_rpc_method("end_turn")
async def end_turn(data: rtc.RpcInvocationData):
    session.input.set_audio_enabled(False)  # Stop listening
    session.commit_user_turn()  # Process the input and generate response

# When user cancels their turn
@ctx.room.local_participant.register_rpc_method("cancel_turn")
async def cancel_turn(data: rtc.RpcInvocationData):
    session.input.set_audio_enabled(False)  # Stop listening
    session.clear_user_turn()  # Discard the input

```

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';

const session = new voice.AgentSession({
  turnHandling: {
    turnDetection: 'manual',
  },
  // ... stt, tts, llm, etc.
});

// Disable audio input at the start
session.input.setAudioEnabled(false);

// When user starts speaking
ctx.room.localParticipant.registerRpcMethod('start_turn', async (data) => {
  session.interrupt(); // Stop any current agent speech
  session.clearUserTurn(); // Clear any previous input
  session.input.setAudioEnabled(true); // Start listening
  return 'ok';
});

// When user finishes speaking
ctx.room.localParticipant.registerRpcMethod('end_turn', async (data) => {
  session.input.setAudioEnabled(false); // Stop listening
  session.commitUserTurn(); // Process the input and generate response
  return 'ok';
});

// When user cancels their turn
ctx.room.localParticipant.registerRpcMethod('cancel_turn', async (data) => {
  session.input.setAudioEnabled(false); // Stop listening
  session.clearUserTurn(); // Discard the input
  return 'ok';
});

```

These RPC methods map to the user pressing and releasing a talk button on the frontend:

- `start_turn`: interrupts the agent, clears any buffered input, and starts listening to the user.
- `end_turn`: stops listening and commits the turn so the agent generates a reply.
- `cancel_turn`: stops listening and discards the turn without a reply.

#### Capture the turn transcript

Available in:
- [ ] Node.js
- [x] Python

Both SDKs commit a turn with `commit_user_turn()`, but only the Python SDK returns the transcript. In Python, `commit_user_turn()` returns an `asyncio.Future[str]` that resolves with the user's transcript once speech-to-text (STT) completes. Await it to capture what the user said:

```python
@ctx.room.local_participant.register_rpc_method("end_turn")
async def end_turn(data: rtc.RpcInvocationData):
    session.input.set_audio_enabled(False)  # Stop listening
    transcript = await session.commit_user_turn(
        # How long to wait for the final transcript after committing the turn.
        # Increase this value if your STT is slow to return final results.
        transcript_timeout=5.0,
        # Silence appended to the STT stream to flush the buffer and force a final transcript.
        stt_flush_duration=2.0,
    )
    logger.info(f"user said: {transcript}")

```

Both `transcript_timeout` and `stt_flush_duration` default to `2.0` seconds.

#### Commit a turn without a reply

Available in:
- [ ] Node.js
- [x] Python

In Python, pass `skip_reply=True` to `commit_user_turn()` to commit and transcribe the user's turn without generating a reply. This is useful when you only need the transcript, or when your app decides separately when the agent should speak:

```python
transcript = await session.commit_user_turn(skip_reply=True)

```

#### Listen to a specific participant

Available in:
- [ ] Node.js
- [x] Python

In a room with multiple participants, route audio input to whoever started the turn so the agent only listens to that caller. Use the caller identity from the RPC invocation:

```python
@ctx.room.local_participant.register_rpc_method("start_turn")
async def start_turn(data: rtc.RpcInvocationData):
    session.interrupt()
    session.clear_user_turn()
    # Listen to the participant who started the turn.
    session.room_io.set_participant(data.caller_identity)
    session.input.set_audio_enabled(True)

```

#### Ignore empty turns

If a user commits a turn without speaking, you can stop the agent from replying by overriding the [`on_user_turn_completed`](https://docs.livekit.io/agents/logic/nodes.md#on_user_turn_completed) node and raising `StopResponse` when the transcript is empty:

**Python**:

```python
from livekit.agents.llm import ChatContext, ChatMessage, StopResponse

class MyAgent(Agent):
    async def on_user_turn_completed(
        self, turn_ctx: ChatContext, new_message: ChatMessage
    ) -> None:
        if not new_message.text_content:
            raise StopResponse()

```

---

**Node.js**:

```typescript
import { llm, voice } from '@livekit/agents';

const agent = voice.Agent.create({
  async onUserTurnCompleted(ctx, chatCtx, newMessage) {
    if (!newMessage.textContent || newMessage.textContent.length === 0) {
      throw new voice.StopResponse();
    }
  },
});

```

### Reducing background noise

[Enhanced noise cancellation](https://docs.livekit.io/transport/media/noise-cancellation.md) is available in LiveKit Cloud and improves the quality of turn detection and speech-to-text (STT) for voice AI apps. You can add background noise and voice cancellation to your agent by adding it to the [room options](https://docs.livekit.io/agents/logic/sessions.md#room-options) when you start your agent session. To learn how to enable it, see the [Voice AI quickstart](https://docs.livekit.io/agents/start/voice-ai.md).

## Interruptions

The framework pauses the agent's speech whenever it detects user speech in the input audio, ensuring the agent feels responsive. The user can interrupt the agent at any time, either by speaking (with automatic turn detection) or via the `session.interrupt()` method. When interrupted, the agent stops speaking and automatically truncates its conversation history to include only the portion of the speech that the user heard before interruption.

> ℹ️ **Disabling interruptions**
> 
> To disable interruptions for a single [scheduled speech](https://docs.livekit.io/agents/multimodality/audio.md#manual), pass `allow_interruptions=False` (Python) or `allowInterruptions: false` (Node.js) to `say()` or `generate_reply()`. To disable them for a whole session or agent, set `turn_handling.interruption.enabled` to `false`. To learn more, see [Interruption mode](#interruption-mode).

To explicitly interrupt the agent, call the `interrupt()` method on the handle or session. Speech scheduled with interruptions disabled needs an extra step, covered in [Uninterruptible speech](#uninterruptible-speech).

**Python**:

```python
handle = session.say("Hello world")
handle.interrupt()

# or from the session
session.interrupt()

```

---

**Node.js**:

```typescript
const handle = session.say('Hello world');
handle.interrupt();

// or from the session
session.interrupt();

```

> 💡 **Long-running tool calls**
> 
> See the section on tool [interruptions](https://docs.livekit.io/agents/build/tools.md#interruptions) for more information on handling interruptions during long-running tool calls.

### Uninterruptible speech

Speech is uninterruptible when interruptions are disabled for it. That happens on the individual `say()` or `generate_reply()` call, through the turn handling options on the session or the agent, or by calling `run_ctx.disallow_interruptions()` (Python) or `ctx.disallowInterruptions()` (Node.js) inside a [function tool](https://docs.livekit.io/agents/logic/tools/definition.md#interruptions).

Calling `interrupt()` on an uninterruptible handle raises an error. Pass `force` to interrupt the speech anyway:

**Python**:

```python
handle = session.say("Hello world", allow_interruptions=False)

try:
    handle.interrupt()
except RuntimeError:
    handle.interrupt(force=True)

```

---

**Node.js**:

```typescript
const handle = session.say('Hello world', { allowInterruptions: false });

try {
  handle.interrupt();
} catch {
  handle.interrupt(true);
}

```

If the speech that's currently playing is uninterruptible, calling `session.interrupt()` raises the same error. Speech waiting in the queue to play after the current speech is handled differently, as described in the following paragraph.

When speech is waiting in the queue to play after the current speech, `session.interrupt()` interrupts each queued speech in playout order and stops at the first uninterruptible one. That speech and every speech after it in the queue still play, so the conversation stays continuous. The framework logs a warning with the ID of the speech that stopped the sequence. Pass `force` to interrupt the whole queue.

If the speech already finished or was already interrupted, calling `interrupt()` returns the handle with no effect, even when the speech is uninterruptible, so repeated calls are safe.

> 🔥 **Passing force in Node.js**
> 
> The two methods take `force` with different signatures: `handle.interrupt(true)` takes a positional boolean, and `session.interrupt({ force: true })` takes an options object.
> 
> Calling `session.interrupt({ force: true })` cancels every pending speech task and clears the speech queue. Use it to stop all agent speech during shutdown. To interrupt a single uninterruptible speech and leave the queue intact, call `interrupt(true)` on that handle instead.

### Interruption mode

The interruption options control whether the agent can be interrupted and how interruptions are detected. Key settings:

- `enabled`: When `True`, the agent can be interrupted by user speech; when `False`, the agent cannot be interrupted.
- `mode`: Determines how the framework detects interruptions. Only applies when `enabled` is `True`. The following modes are available:
  - `"adaptive"`: Adaptive interruption handling. This is the default mode for agents deployed to LiveKit Cloud or running in dev mode, when the session uses an STT. To use this mode in a self-hosted agent outside of dev mode, set `mode` to `"adaptive"` explicitly, as described in [Adaptive interruption handling](https://docs.livekit.io/agents/logic/turns/adaptive-interruption-handling.md#how-to-use).
  - `"vad"`: Use [VAD](https://docs.livekit.io/agents/logic/turns/vad.md) for interruption detection. Interruption detection is based on speech start and stop cues.

The signal that detects a barge-in depends on the plugins in the session rather than on `mode`. When the session or the active agent has a [VAD](https://docs.livekit.io/agents/logic/turns/vad.md) plugin, VAD is the signal, and interim transcripts from STT don't trigger an interruption. A session running without a VAD plugin uses interim transcripts instead. Final transcripts trigger an interruption in both cases. A barge-in that VAD or interim transcripts missed still interrupts the agent when the final transcript arrives. None of these paths apply when turn detection is `"manual"` or `"realtime_llm"`.

In `"adaptive"` mode the framework gates the VAD signal. It stops treating VAD speech as an interruption shortly after the agent starts speaking, then re-enables it once the adaptive detector identifies a genuine interruption rather than a backchannel. The [`min_duration` and `min_words`](#additional-interruption-options) settings filter what counts as an interruption in either mode.

For realtime models with server-side turn detection, see [Interruption in realtime mode](#interruption-in-realtime-mode) for which of these fields are ignored.

To learn more, see the [InterruptionOptions](https://docs.livekit.io/reference/agents/turn-handling-options.md#interruptionoptions) reference.

### Adaptive interruption handling

Adaptive interruption handling enables your agent to intelligently detect when users interrupt mid-response. Rather than using fixed thresholds, adaptive interruption handling analyzes the audio signals to determine whether an interruption is intentional.

- **[Adaptive interruption handling](https://docs.livekit.io/agents/logic/turns/adaptive-interruption-handling.md)**: Use adaptive interruption handling to distinguish between true interruptions and conversational backchanneling.

### False interruptions

In some cases, the framework detects human speech audio and interrupts the agent, but the transcription comes up empty as no actual words are spoken. In these cases, the VAD-based interruption is considered a false positive. By default, the agent resumes speaking from where it left off after a false interruption. You can configure this behavior using the `resume_false_interruption` and `false_interruption_timeout` parameters.

- `false_interruption_timeout`: If an interruption is detected, but the user is silent, this is the duration of silence to wait after an interruption before emitting an `agent_false_interruption` event. Python uses seconds (for example, `2.0`); Node.js uses milliseconds (for example, `2000`).
- `resume_false_interruption`: Whether to resume the agent's speech after a false interruption is detected. If `True`, the agent continues speaking from where it left off after the `false_interruption_timeout` period has passed with no user transcription.

Set these parameters in the `interruption` key of the turn handling options. For example, the following configuration resumes the agent's speech after a false interruption is detected after 2 seconds of silence. Pass it to the `turn_handling` parameter of `AgentSession`:

**Python**:

```python
turn_handling = {
    "interruption": {
        "false_interruption_timeout": 2.0,
        "resume_false_interruption": True,
        # ... other interruption parameters
    },
}

```

---

**Node.js**:

```typescript
const session = new voice.AgentSession({
    turnHandling: {
        interruption: {
            falseInterruptionTimeout: 2000,
            resumeFalseInterruption: true,
            // ... other interruption parameters
        },
    },
    // ... other parameters
});

```

For more information on these parameters, see the [InterruptionOptions](https://docs.livekit.io/reference/agents/turn-handling-options.md#interruptionoptions) reference.

### Additional configuration options

For a complete list of interruption options, see the [InterruptionOptions](https://docs.livekit.io/reference/agents/turn-handling-options.md#interruptionoptions) reference.

The following additional parameters are available in the `interruption` options object `InterruptionOptions`:

- `discard_audio_if_uninterruptible`: When `True`, drop buffered audio if the agent is speaking and cannot be interrupted.
- `min_duration`: Minimum duration of speech (in seconds) to register as an interruption.
- `min_words`: Minimum number of words to be considered as an interruption. Only used if STT is enabled. Set to a value greater than `0` to require actual speech content before triggering interruptions.

To learn more about these parameters, see the [InterruptionOptions](https://docs.livekit.io/reference/agents/turn-handling-options.md#interruptionoptions) reference.

## User turn limit

User turn limits cap how long a user can speak before the agent interrupts. This is useful for voicebot scenarios where a caller might monopolize the turn: long-form callers, voicemail greetings, or users reading off a list. Unlike [interruptions](#interruptions), which are user-initiated, user turn limits are agent-initiated.

Configure user turn limits in the `user_turn_limit` key of the turn handling options. Set `max_words`, `max_duration`, or both. Both default to disabled, so the feature is off until you opt in. Pass the options to the `turn_handling` parameter of `AgentSession`:

**Python**:

```python
session = AgentSession(
    turn_handling={
        "user_turn_limit": {
            "max_words": 100,
            "max_duration": 30.0,
        },
    },
    # ... other parameters
)

```

---

**Node.js**:

```typescript
const session = new voice.AgentSession({
    turnHandling: {
        userTurnLimit: {
            maxWords: 100,
            maxDuration: 30_000,
        },
    },
    // ... other parameters
});

```

Python uses seconds for `max_duration`. Node.js uses milliseconds for `maxDuration`.

Word count and duration accumulate across consecutive user turns and reset only when the agent transitions to the `speaking` state. A user who pauses briefly mid-monologue can still exceed the threshold.

When a threshold is crossed, the framework calls the agent's [`on_user_turn_exceeded`](https://docs.livekit.io/agents/logic/nodes.md#on_user_turn_exceeded) hook with a `UserTurnExceededEvent`. The default implementation calls `generate_reply` with `allow_interruptions=False` and `tool_choice="none"`, producing an uninterruptible reply. Override the hook to customize the behavior:

**Python**:

```python
from livekit.agents import Agent, UserTurnExceededEvent

class MyAgent(Agent):
    async def on_user_turn_exceeded(self, ev: UserTurnExceededEvent) -> None:
        await self.session.say("Sorry to jump in. Can I help with anything specific?")

```

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';

const agent = voice.Agent.create({
  async onUserTurnExceeded(ctx, ev) {
    await ctx.session.say('Sorry to jump in. Can I help with anything specific?');
  },
});

```

> ℹ️ **Default reply cannot be interrupted**
> 
> The default `on_user_turn_exceeded` implementation calls `generate_reply` with `allow_interruptions=False`, so the user cannot cut in while the agent is delivering the cut-in reply. Override the hook if you need different interruption semantics.

The framework skips the `on_user_turn_exceeded` callback if the agent enters the `speaking` state before the threshold fires. This happens when the user pauses long enough for end-of-utterance detection to end their turn naturally and the agent's normal reply starts playing.

To learn more, see the [UserTurnLimitOptions](https://docs.livekit.io/reference/agents/turn-handling-options.md#userturnlimitoptions) reference and the [`on_user_turn_exceeded`](https://docs.livekit.io/agents/logic/nodes.md#on_user_turn_exceeded) hook docs.

## Session events

The `AgentSession` emits events for turn handling. For a list of all available events, see the [Events](https://docs.livekit.io/reference/agents/events.md) reference.

### Interruption events

The `AgentSession` exposes interruption events to monitor the flow of a conversation:

**Python**:

```python
@session.on("user_interruption_detected")
def on_interruption(ev):
    print(f"User interrupted at: {ev.timestamp}")
    print(f"Interruption probability: {ev.probability}")

@session.on("agent_false_interruption")
def on_false_interruption(ev):
    print("False interruption detected, resuming speech")

```

---

**Node.js**:

```typescript
session.on('user_interruption_detected', (ev) => {
  console.log(`User interrupted at: ${ev.timestamp}`);
  console.log(`Interruption probability: ${ev.probability}`);
});

session.on('agent_false_interruption', () => {
  console.log('False interruption detected, resuming speech');
});

```

### Turn-taking events

The `AgentSession` exposes user and agent state events to monitor the flow of a conversation:

**Python**:

```python
from livekit.agents import UserStateChangedEvent, AgentStateChangedEvent

@session.on("user_state_changed")
def on_user_state_changed(ev: UserStateChangedEvent):
    if ev.new_state == "speaking":
        print("User started speaking")
    elif ev.new_state == "listening":
        print("User stopped speaking")
    elif ev.new_state == "away":
        print("User is not present (e.g. disconnected)")

@session.on("agent_state_changed")
def on_agent_state_changed(ev: AgentStateChangedEvent):
    if ev.new_state == "initializing":
        print("Agent is starting up")
    elif ev.new_state == "idle":
        print("Agent is ready but not processing")
    elif ev.new_state == "listening":
        print("Agent is listening for user input")
    elif ev.new_state == "thinking":
        print("Agent is processing user input and generating a response")
    elif ev.new_state == "speaking":
        print("Agent started speaking")

```

---

**Node.js**:

```typescript
import { voice } from '@livekit/agents';

session.on(voice.AgentSessionEventTypes.UserStateChanged, (ev) => {
  if (ev.newState === 'speaking') {
    console.log('User started speaking');
  } else if (ev.newState === 'listening') {
    console.log('User stopped speaking');
  } else if (ev.newState === 'away') {
    console.log('User is not present (e.g. disconnected)');
  }
});

session.on(voice.AgentSessionEventTypes.AgentStateChanged, (ev) => {
  if (ev.newState === 'initializing') {
    console.log('Agent is starting up');
  } else if (ev.newState === 'idle') {
    console.log('Agent is ready but not processing');
  } else if (ev.newState === 'listening') {
    console.log('Agent is listening for user input');
  } else if (ev.newState === 'thinking') {
    console.log('Agent is processing user input and generating a response');
  } else if (ev.newState === 'speaking') {
    console.log('Agent started speaking');
  }
});

```

## Additional resources

- **[Agent speech](https://docs.livekit.io/agents/build/audio.md)**: Guide to agent speech and related methods.

- **[Pipeline nodes](https://docs.livekit.io/agents/build/nodes.md)**: Monitor input and output as it flows through the voice pipeline.

- **[Turn-taking tuning](https://docs.livekit.io/agents/logic/turns/tuning.md)**: Recommended configs and a troubleshooting guide for turn-taking knobs.

- **[Turn handling options](https://docs.livekit.io/reference/agents/turn-handling-options.md)**: Reference documentation for turn detection, endpointing, and interruption handling options for your agent session.
