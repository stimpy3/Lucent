/** Title and plain-words description of every pipeline stage, in the order backend/lucent/pipeline.py runs them.
 * Check these against it when the rules change. */
export const STAGES = {
  mic: {
    title: 'Microphone',
    info: 'The raw sound from this device over the last 5 seconds, resampled to 16,000 samples a second. Browser noise removal and auto volume are off, so the model hears what the mic hears. Flat tops mean clipping.',
  },
  vad: {
    title: 'Is anyone speaking?',
    info: 'Loudness of each 0.1 s piece against a threshold 6 dB above the quietest parts of the call, never below −55 dB. Under 0.2 s of voice and the second is skipped: no reading, memory and latch unchanged. Clipped or dropping audio is skipped too, and pressure stops at once. A 0.5 s quiet run ends a turn.',
  },
  tagger: {
    title: 'Sound tagger',
    info: 'A separate model for crying, sighs, coughs and similar sounds, off unless its weights are in backend/models/. A sigh or heavy breathing can make a second read distressed when distress is already raised. Crying locks the call only with the crying add-on: adult crying in 2 speaking seconds in a row.',
  },
  phone: {
    title: 'Telephone line',
    info: 'Off by default: the model hears the mic as it is. Started with LUCENT_PHONE=1, it hears the sound as a phone call would carry it (300–3400 Hz, 8 kHz, µ-law), as the training copies were. The bars are loudness from low to high pitch: recorded, then what the model gets.',
  },
  encoder: {
    title: 'Speech encoder',
    info: 'A large pretrained network reads the last 3 seconds and turns the sound into numbers describing how it was said. Only the newest second goes on, because the memory has heard the rest. One column per 0.1 s, for three of its layers. No words are transcribed.',
  },
  mix: {
    title: 'Layer mix',
    info: 'How much weight our model gives each of the three encoder layers. Learned in training, then fixed.',
  },
  projection: {
    title: 'Projection to 128 numbers',
    info: 'A small learned layer squeezes each 0.1 s of features down to 128 numbers for the memory network.',
  },
  memory: {
    title: 'Call memory (GRU)',
    info: 'Two layers of 128 numbers that carry what has been heard so far in this call. The last strip shows what the latest spoken second changed.',
  },
  outputs: {
    title: 'Emotion outputs',
    info: 'The network’s answer: probability of calm, angry and distressed, plus arousal (energy) and valence (mood) from −1 to 1.',
  },
  scaling: {
    title: 'Distressed scaling',
    info: 'The distressed probability is multiplied by a factor m and the three are renormalised. m sets how readily the call counts as distressed.',
  },
  reading: {
    title: 'Reading and red flags',
    info: 'The top state, its confidence, whether the audio was usable and any red flag. The first 2 spoken seconds are a warm-up: read, but they cannot lock the call or open pressure.',
  },
  brief: {
    title: 'Five scores',
    info: 'Rules add stressed and resigned to the model’s three. Each rule scores 0 to 1 and fires at 0.5, only while the model says calm; they are not probabilities. They compare energy, mood and loudness with this speaker’s own first 6 speaking seconds. Either blocks pressure; neither locks the call. The thresholds are not tuned.',
  },
  ladder: {
    title: 'Action ladder',
    info: 'Proposes what the bot should do next: slow down after 3 tense seconds, offer restructuring after 20, hand to a person after 40. It can only propose.',
  },
  latch: {
    title: 'Safety latch',
    info: 'The only code that can allow an action. Three bad readings (clearly distressed, or too unsure to rule it out) in the last five, about 10 seconds of poor audio, or crying, lock the call to a person for good. Pressure needs five calm, confident readings in a row, never opens for a vulnerable borrower, and is off for the rest of the call once one reading is distressed.',
  },
  action: {
    title: 'Action and tone',
    info: 'What the latch allows and the decision matrix chose. Struck-through actions are blocked.',
  },
  turn: {
    title: 'Turns',
    info: 'One state for each thing said, from the averaged readings of that turn.',
  },
  timing: {
    title: 'Time per update',
    info: 'How long this second took to process. The target is under 500 ms on a laptop CPU. Above 1000 ms the page falls behind the microphone.',
  },
} as const;

export type StageId = keyof typeof STAGES;
