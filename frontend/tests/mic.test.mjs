// The browser's half of talking over Ava (src/lib/dev/mic.ts). Run: npm test. Node's own runner, no dependencies.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { clipsAtStart, concat, KEPT_PIECES, SAMPLE_RATE, speakingLevel, stopDetector } from '../src/lib/dev/mic.ts';

/** One 0.1 s piece at a steady level (1 = full scale). */
const piece = (level) => new Float32Array(SAMPLE_RATE / 10).fill(level);
const LOUD = piece(0.2);
const QUIET = piece(0);
const heard = (pieces, detector = stopDetector()) => pieces.map(detector);

test('three loud pieces in a row, 0.3 s, stop her', () => {
  assert.deepEqual(heard([LOUD, LOUD, LOUD, LOUD]), [false, false, true, true]);
});

test('a click or a short word does not', () => {
  assert.equal(heard([LOUD, LOUD, QUIET, QUIET]).includes(true), false);
});

test('a gap starts the count again', () => {
  assert.deepEqual(heard([LOUD, LOUD, QUIET, LOUD, LOUD, LOUD]), [false, false, false, false, false, true]);
});

test('the level is about the phone line’s RMS of 900 in 16-bit', () => {
  assert.equal(heard(Array(5).fill(piece(850 / 32768))).includes(true), false);
  assert.equal(heard(Array(3).fill(piece(900 / 32768)))[2], true);
});

test('loudness counts whichever way the wave swings', () => {
  assert.equal(heard(Array(3).fill(piece(-0.2)))[2], true);
});

test('each line gets a detector of its own', () => {
  const first = stopDetector();
  heard([LOUD, LOUD], first);
  assert.equal(stopDetector()(LOUD), false);
});

test('0.6 s is kept before a cut, as on the phone', () => {
  assert.equal(KEPT_PIECES, 6);
});

test('the held audio is sent in the order it was heard', () => {
  const out = concat([Float32Array.of(1, 2), Float32Array.of(3), Float32Array.of()]);
  assert.deepEqual([...out], [1, 2, 3]);
  assert.equal(concat([]).length, 0);
});

/** The level a call settles on after 2 s of the borrower speaking this loud. */
function after(speaking) {
  const voice = speakingLevel();
  for (let i = 0; i < 20; i++) voice.learn(piece(speaking));
  return voice.level();
}
const stops = (level, sound) => heard(Array(3).fill(piece(sound)), stopDetector(level))[2];

test('until the borrower has been heard for a second, the default level', () => {
  const voice = speakingLevel();
  for (let i = 0; i < 9; i++) voice.learn(piece(0.2));
  assert.equal(voice.level(), 0.027);
});

test('on a sensitive mic, noise that would have stopped her no longer does', () => {
  assert.equal(stops(0.027, 0.05), true);
  assert.equal(stops(after(0.3), 0.05), false);
  assert.equal(stops(after(0.3), 0.3), true);
});

test('a soft voice still stops her', () => {
  assert.equal(stops(0.027, 0.02), false);
  assert.equal(stops(after(0.02), 0.02), true);
});

test('the level stays between half and three times the default', () => {
  assert.equal(after(0.015), 0.027 / 2);
  assert.equal(after(0.9), 0.027 * 3);
});

test('silence between words does not pull the level down', () => {
  const voice = speakingLevel();
  for (let i = 0; i < 20; i++) voice.learn(piece(0.15));
  const before = voice.level();
  for (let i = 0; i < 200; i++) voice.learn(piece(0.001));
  assert.equal(voice.level(), before);
});

test('two clipped seconds at the start ask for the mic to be turned down', () => {
  const clipped = (t) => ({ t, audio_problem: 'clipped' });
  assert.equal(clipsAtStart([clipped(2)]), false);
  assert.equal(clipsAtStart([clipped(2), clipped(3)]), true);
  assert.equal(clipsAtStart([clipped(11), clipped(12)]), false);
  assert.equal(clipsAtStart([{ t: 1, audio_problem: 'dropouts' }, { t: 2 }]), false);
});
