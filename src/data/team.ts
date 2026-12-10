// Sample shift data: there is no staffing system behind it.
import { CURRENT_AGENT } from '@/config';

export const SPECIALISTS = [
  { initials: CURRENT_AGENT.initials, name: CURRENT_AGENT.name, desk: 'Collections', status: 'Available' },
  { initials: 'RL', name: 'Rosa Lindqvist', desk: 'Restructuring', status: 'Available' },
  { initials: 'SK', name: 'Sam Kowalski', desk: 'Vulnerable borrowers', status: 'On call' },
];
