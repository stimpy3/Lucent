/** The rate the models were trained on. The browser resamples the microphone to it. */
export const SAMPLE_RATE = 16000;

// Collects the microphone's tiny blocks into tenth-of-a-second pieces off the main thread.
const WORKLET = `
registerProcessor('lucent-tap', class extends AudioWorkletProcessor {
  constructor() { super(); this.buffer = new Float32Array(${SAMPLE_RATE / 10}); this.n = 0; }
  process([input]) {
    const x = input[0];
    if (x) for (const v of x) {
      this.buffer[this.n++] = v;
      if (this.n === this.buffer.length) { this.port.postMessage(this.buffer.slice()); this.n = 0; }
    }
    return true;
  }
});`;

/** Opens the microphone and hands over 0.1 s pieces of raw audio. Returns a function that closes it. */
export async function openMic(onChunk: (chunk: Float32Array) => void) {
  // The backend should hear what the microphone hears, so the browser's clean-up is off.
  const stream = await navigator.mediaDevices.getUserMedia({
    audio: { channelCount: 1, echoCancellation: false, noiseSuppression: false, autoGainControl: false },
  });
  const context = new AudioContext({ sampleRate: SAMPLE_RATE });
  const close = () => {
    stream.getTracks().forEach((track) => track.stop());
    void context.close();
  };
  try {
    const url = URL.createObjectURL(new Blob([WORKLET], { type: 'text/javascript' }));
    await context.audioWorklet.addModule(url);
    URL.revokeObjectURL(url);
    const tap = new AudioWorkletNode(context, 'lucent-tap');
    tap.port.onmessage = (event: MessageEvent<Float32Array>) => onChunk(event.data);
    context.createMediaStreamSource(stream).connect(tap);
    // A node only runs while it leads to the output; this one writes silence there.
    tap.connect(context.destination);
    await context.resume();
  } catch (error) {
    close();
    throw error;
  }
  return close;
}

export function concat(chunks: Float32Array[]) {
  const out = new Float32Array(chunks.reduce((n, c) => n + c.length, 0));
  let at = 0;
  for (const chunk of chunks) {
    out.set(chunk, at);
    at += chunk.length;
  }
  return out;
}
