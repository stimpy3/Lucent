let playing: HTMLAudioElement | null = null;

/** Says the text: the audio the backend sent (base64 WAV) if there is one, else the browser's own voice.
 * Resolves when it ends or is cut off; `rate` 1 is normal. */
export function speak(text: string, rate = 1, audio?: string | null) {
  return new Promise<void>((resolve) => {
    hush();
    // Browsers sometimes never report the end, which would leave the microphone muted for good.
    const limit = setTimeout(resolve, 4000 + (text.length * 120) / rate);
    const done = () => {
      clearTimeout(limit);
      resolve();
    };
    if (audio) {
      playing = new Audio(`data:audio/wav;base64,${audio}`);
      playing.playbackRate = rate;
      playing.onended = playing.onerror = playing.onpause = done;
      void playing.play().catch(done);
      return;
    }
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = /[\u0900-\u097F]/.test(text) ? 'hi-IN' : 'en-IN';
    utterance.rate = rate;
    utterance.onend = utterance.onerror = done;
    speechSynthesis.speak(utterance);
  });
}

export function hush() {
  playing?.pause();
  playing = null;
  speechSynthesis.cancel();
}
