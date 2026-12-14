// The browser's half of talking over Ava (src/lib/dev/mic.ts). Run: npm test. Node's own runner, no dependencies.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { concat, KEPT_PIECES, SAMPLE_RATE, stopDetector } from '../src/lib/dev/mic.ts';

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
