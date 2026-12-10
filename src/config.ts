export const BRAND = {
  name: 'JP Mohan',
  product: 'AI call desk',
};

export const AI_AGENT_NAME = 'Ava';

/** The signed-in specialist (there's no auth yet). */
export const CURRENT_AGENT = {
  name: 'Jordan Pike',
  firstName: 'Jordan',
  initials: 'JP',
};

export const SETTINGS = {
  /** Escalation index (0 to 1) at which a call is handed to a person. */
  handoffThreshold: 0.75,
  handoffStyle: 'modal' as 'modal' | 'corner',
  emotionView: 'network' as 'bars' | 'network',
};

/** Where "/" redirects to. */
export const START_PATH = '/console';
