import type { Readings, ScriptLine, Speaker } from '@/types';

export function readings(
  anger: number,
  frustration: number,
  anxiety: number,
  confusion: number,
  calm: number,
): Readings {
  return { anger, frustration, anxiety, confusion, calm };
}

export function line(
  speaker: Speaker,
  text: string,
  lineReadings?: Readings | null,
  extra?: Pick<ScriptLine, 'by' | 'asksForHuman'>,
): ScriptLine {
  return { speaker, text, readings: lineReadings, ...extra };
}
