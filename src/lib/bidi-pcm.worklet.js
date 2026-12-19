// Loaded as a same-origin asset; no blob: script CSP exception is required.
// Batches 1600 Int16 samples (100 ms @ 16 kHz mono) and posts zero-copy Transferable buffers
// so the main thread handles 10 msg/s instead of 125 msg/s with no Float32->Array/btoa churn.
const CHUNK_SAMPLES = 1600

class RonPCM extends AudioWorkletProcessor {
  constructor() {
    super()
    this._buffer = new Int16Array(CHUNK_SAMPLES)
    this._offset = 0
  }

  process(inputs) {
    const samples = inputs[0]?.[0]
    if (!samples) return true
    for (let i = 0; i < samples.length; i++) {
      const clamped = Math.max(-1, Math.min(1, samples[i]))
      this._buffer[this._offset++] = Math.round(clamped * 32767)
      if (this._offset >= CHUNK_SAMPLES) {
        const out = this._buffer
        this.port.postMessage(out.buffer, [out.buffer])
        this._buffer = new Int16Array(CHUNK_SAMPLES)
        this._offset = 0
      }
    }
    return true
  }
}

registerProcessor('ron-pcm', RonPCM)
