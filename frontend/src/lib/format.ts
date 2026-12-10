/** 382 → "6:22" */
export function formatDuration(totalSeconds: number): string {
  const seconds = Math.floor(totalSeconds);
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`;
}

export function firstName(fullName: string): string {
  return fullName.split(' ')[0];
}

/** 18600 → "₹18,600" */
export function rupees(amount: number): string {
  return `₹${amount.toLocaleString('en-IN')}`;
}
