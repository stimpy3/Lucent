/** Title and plain-words description of every pipeline stage, in the order audio passes through. */
export const STAGES = {
  mic: {
    title: 'Microphone waveform',
    info: 'The raw sound from this device, resampled to 16,000 samples a second. Browser noise removal and auto volume are off, so the model hears what the mic hears. Flat tops mean clipping.',
  },
  phone: {
    title: 'Telephone-line processing',
    info: 'Off by default: the model hears the mic as it is. Started with LUCENT_PHONE=1, it hears the sound as a phone call would carry it (300–3400 Hz, 8 kHz, µ-law), as the training copies were. The bars are loudness from low to high pitch: recorded, then what the model gets.',
  },
  window: {
    title: 'One-second updates, three-second window',
    info: 'Every second the encoder reads the last 3 seconds. Only the newest second of its output is passed on, because the memory has already seen the rest.',
  },
  vad: {
    title: 'Is anyone speaking?',
    info: 'Loudness of each 0.1 s piece against a threshold set 6 dB above the quietest parts of the call, and never below −55 dB. Under 0.2 s of voice and the second is skipped: no reading, memory and latch unchanged. A 0.5 s quiet run ends a turn.',
  },
  tagger: {
    title: 'Sound tagger',
    info: 'A separate model that listens for crying, sighs, coughs and similar sounds. It does not change the emotion reading. Crying does not yet raise a red flag.',
  },
  encoder: {
    title: 'Speech encoder features',
    info: 'A large pretrained network turns the sound into numbers describing how it was said. One column per 0.1 s, shown for three of its internal layers. Rows are groups of neighbouring features, averaged so they fit on screen. No words are transcribed.',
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
    info: 'Two layers of 128 numbers that carry what has been heard so far in this call. The last strip shows what this second changed.',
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
    title: 'Reading sent to the safety latch',
    info: 'The top state, its confidence, whether the audio was usable and any red flag. Clipping or a dropping line marks the audio poor, which the latch counts as unsure.',
  },
  brief: {
    title: 'Five scores: rules add stressed and resigned',
    info: 'Each rule scores 0 to 1 and fires at 0.5, only while the model says calm. These two are not probabilities. The rules compare energy, mood and loudness with this speaker’s own first 6 speaking seconds. Resigned and stressed block pressure; neither locks the call. The thresholds are not tuned yet.',
  },
  ladder: {
    title: 'Action ladder',
    info: 'Proposes what the bot should do next: slow down, then offer restructuring if tension lasts. It can only propose.',
  },
  latch: {
    title: 'Safety latch',
    info: 'The only code that can allow an action. Three bad readings (distressed or unsure) in the last five, or about 10 seconds of poor audio, lock the call to a person for good. Poor audio is otherwise skipped, with no pressure while it lasts. Pressure needs five calm, confident readings in a row, and is off for the rest of the call once one reading is distressed.',
  },
  action: {
    title: 'Action',
    info: 'What the latch chose for this second. Struck-through actions are blocked.',
  },
  turn: {
    title: 'Turn state',
    info: 'One state for each thing said, from the averaged readings of that turn.',
  },
  timing: {
    title: 'Time per update',
    info: 'How long this second took to process. The target is under 500 ms on a laptop CPU. Above 1000 ms the page falls behind the microphone.',
  },
} as const;

export type StageId = keyof typeof STAGES;
