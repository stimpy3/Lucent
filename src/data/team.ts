// Static shift and reporting figures shown on the Home page.
import { CURRENT_AGENT } from '@/config';

export const SPECIALISTS = [
  { initials: CURRENT_AGENT.initials, name: CURRENT_AGENT.name, desk: 'Card disputes', status: 'Available' },
  { initials: 'RL', name: 'Rosa Lindqvist', desk: 'Lending', status: 'Available' },
  { initials: 'SK', name: 'Sam Kowalski', desk: 'General · vulnerable customers', status: 'On call' },
  { initials: 'MC', name: 'Mei Chen', desk: 'Fraud', status: 'Available' },
  { initials: 'AB', name: 'Ade Bello', desk: 'Payments', status: 'Wrap-up' },
];

/** Handoffs per hour, starting at 08:00. */
export const HANDOFFS_BY_HOUR = [3, 5, 8, 6, 9, 7, 8];

export const HANDOFF_REASONS = [
  { label: 'Customer asked for a person', count: 17 },
  { label: 'Anger / frustration over threshold', count: 14 },
  { label: 'Ava lacked authority (credits, limits)', count: 9 },
  { label: 'Vulnerability detected (bereavement, distress)', count: 4 },
  { label: 'Suspected fraud', count: 2 },
];
