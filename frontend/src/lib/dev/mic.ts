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

/**
 * Opens an audio file. `play` sounds it aloud and hands it over as the microphone would: 16 kHz mono, 0.1 s
 * pieces, in real time. `onEnd` comes after the file and 2 s of silence, which closes the last turn.
 * `close` stops it, played or not.
 */
export async function openFile(file: File) {
  const context = new AudioContext({ sampleRate: SAMPLE_RATE });
  let audio: AudioBuffer;
  try {
    audio = await context.decodeAudioData(await file.arrayBuffer());
  } catch {
    void context.close();
    throw new Error(`${file.name} is not an audio file the browser can read`);
  }
  let timer: ReturnType<typeof setInterval> | undefined;
  const close = () => {
    clearInterval(timer);
    void context.close();
  };
  const play = (onChunk: (chunk: Float32Array) => void, onEnd: () => void) => {
    const samples = new Float32Array(audio.length + 2 * SAMPLE_RATE);
    for (let c = 0; c < audio.numberOfChannels; c++) {
      const channel = audio.getChannelData(c);
      for (let i = 0; i < channel.length; i++) samples[i] += channel[i] / audio.numberOfChannels;
    }
    const player = context.createBufferSource();
    player.buffer = audio;
    player.connect(context.destination);
    player.start();
    void context.resume();
    const began = context.currentTime;
    const piece = SAMPLE_RATE / 10;
    let at = 0;
    timer = setInterval(() => {
      const due = Math.min((context.currentTime - began) * SAMPLE_RATE, samples.length);
      for (; at + piece <= due; at += piece) onChunk(samples.slice(at, at + piece));
      if (at + piece > samples.length) {
        clearInterval(timer);
        onEnd();
      }
    }, 100);
  };
  return { play, close };
}

/**
 * Returns a listener for 0.1 s pieces: true once they have been loud for 0.3 s in a row, so someone is talking
 * over Ava. A click is not enough. The default level is the phone's (about -31 dBFS); speakingLevel() moves it to
 * the borrower's voice. Starting values, not tuned.
 */
export function stopDetector(level = 0.027, pieces = 3) {
  let run = 0;
  return (chunk: Float32Array) => {
    run = loudness(chunk) >= level ? run + 1 : 0;
    return run >= pieces;
  };
}

/** Tenths of a second kept while Ava speaks, so talking over her loses no first word. */
export const KEPT_PIECES = 6;

/** How loud a 0.1 s piece is (RMS, 1 = full scale). */
function loudness(chunk: Float32Array) {
  return Math.sqrt(chunk.reduce((sum, v) => sum + v * v, 0) / chunk.length);
}

/**
 * Sets the level that counts as talking over Ava from how loud this borrower speaks on this call: a third of
 * their usual speaking level (about 10 dB under it), never below half the default or above three times it. Until
 * a second of speech has been heard, the default.
 */
export function speakingLevel(base = 0.027) {
  const heard: number[] = [];
  return {
    /** A piece from while the borrower is being listened to. */
    learn(chunk: Float32Array) {
      const level = loudness(chunk);
      if (level < base / 2) return;
      heard.push(level);
      if (heard.length > 300) heard.shift(); // the last 30 s of sound
    },
    level() {
      if (heard.length < 10) return base;
      const sorted = [...heard].sort((a, b) => a - b);
      const usual = sorted[Math.floor(0.75 * (sorted.length - 1))];
      return Math.min(Math.max(usual / 3, base / 2), base * 3);
    },
  };
}

/** True when the mic clipped in two or more of the first 10 seconds: it is turned up too high. */
export function clipsAtStart(records: { t: number; audio_problem?: string }[]) {
  return records.filter((r) => r.t <= 10 && r.audio_problem === 'clipped').length >= 2;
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
