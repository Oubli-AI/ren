import pcmWorkletUrl from '@/lib/bidi-pcm.worklet.js?url'
import { micConstraints } from '@/lib/voice-settings'

export const MIC_SAMPLE_RATE = 16000
export const MAX_MIC_BUFFERED_BYTES = 256 * 1024

export interface PcmMicOptions {
  deviceId?: string | undefined
  grantedStream?: MediaStream | undefined
  getSocket: () => WebSocket | null
  shouldContinue: () => boolean
  canSend?: (() => boolean) | undefined
  onBackpressure?: (() => void) | undefined
  maxBufferedBytes?: number | undefined
}

export interface PcmMicSession {
  stream: MediaStream
  context: AudioContext
  stop: () => void
}

/**
 * Shared 16 kHz mono PCM16 microphone capture pipeline for VoiceAgent and TeachSkill.
 * Streams zero-copy Transferable Int16 ArrayBuffers from `bidi-pcm.worklet.js` directly
 * as binary WebSocket frames (no base64 encoding on the main thread).
 */
export async function startPcmMic(options: PcmMicOptions): Promise<PcmMicSession | null> {
  let media = options.grantedStream ?? null
  let context: AudioContext | null = null
  let sourceNode: MediaStreamAudioSourceNode | null = null
  let workletNode: AudioWorkletNode | null = null
  let silentGain: GainNode | null = null
  let stopped = false

  const stop = () => {
    if (stopped) return
    stopped = true
    if (workletNode) {
      workletNode.port.onmessage = null
      workletNode.disconnect()
      workletNode = null
    }
    sourceNode?.disconnect()
    sourceNode = null
    silentGain?.disconnect()
    silentGain = null
    media?.getTracks().forEach((track) => track.stop())
    media = null
    if (context) {
      void context.close()
      context = null
    }
  }

  try {
    if (!media) {
      media = await navigator.mediaDevices.getUserMedia(micConstraints(options.deviceId))
    }
    if (!options.shouldContinue()) {
      stop()
      return null
    }
    context = new AudioContext({ sampleRate: MIC_SAMPLE_RATE })
    await context.audioWorklet.addModule(pcmWorkletUrl)
    if (!options.shouldContinue() || stopped) {
      stop()
      return null
    }
    const maxBuffered = options.maxBufferedBytes ?? MAX_MIC_BUFFERED_BYTES
    workletNode = new AudioWorkletNode(context, 'ron-pcm')
    workletNode.port.onmessage = (event: MessageEvent<ArrayBuffer>) => {
      if (stopped || !options.shouldContinue()) return
      if (options.canSend && !options.canSend()) return
      const ws = options.getSocket()
      if (!ws || ws.readyState !== WebSocket.OPEN) return
      if (ws.bufferedAmount > maxBuffered) {
        options.onBackpressure?.()
        return
      }
      if (event.data instanceof ArrayBuffer) {
        ws.send(event.data)
      }
    }
    sourceNode = context.createMediaStreamSource(media)
    sourceNode.connect(workletNode)
    silentGain = context.createGain()
    silentGain.gain.value = 0
    workletNode.connect(silentGain).connect(context.destination)
    await context.resume()
    if (!options.shouldContinue() || stopped) {
      stop()
      return null
    }
    return { stream: media, context, stop }
  } catch (cause) {
    stop()
    throw cause
  }
}
