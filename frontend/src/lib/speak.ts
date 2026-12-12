/** Says the text with the browser's own voice. Resolves when it ends or is cut off; `rate` 1 is normal. */
export function speak(text: string, rate = 1) {
  return new Promise<void>((resolve) => {
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = 'en-IN';
    utterance.rate = rate;
    utterance.onend = () => resolve();
    utterance.onerror = () => resolve();
    speechSynthesis.cancel();
    speechSynthesis.speak(utterance);
  });
}

export const hush = () => speechSynthesis.cancel();
