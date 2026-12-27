import type { Checkout, Entry, Method, Order, Page } from '@api/types';

import type { ApiCall } from './watchApi';

export const TASKS = {
  chest: { title: 'Open the daily chest', file: 'backend/rewards/services.py' },
  stars: {
    title: 'Buy 600 coins with test Stars',
    file: 'backend/shop/services/stars.py',
  },
  coins: { title: 'Buy the crown with coins', file: 'backend/shop/services/orders.py' },
  ton: { title: 'Order the T-shirt for TON', file: 'backend/shop/services/ton.py' },
  invite: {
    title: 'Invite a friend from the profile',
    file: 'backend/users/services.py',
  },
  theme: { title: 'Switch the theme', file: 'frontend/src/telegram/hooks.ts' },
  refund: {
    title: 'Refund the Stars, then look at the history',
    file: 'backend/shop/admin.py',
  },
};

export type TaskId = keyof typeof TASKS;

const TASK_OF_METHOD: Record<Method, TaskId> = {
  stars: 'stars',
  coins: 'coins',
  ton: 'ton',
};

/** Which task an answer of the server proves to be done. */
export function taskDoneBy({ method, path, status, answer }: ApiCall): TaskId | null {
  if (status >= 400 || typeof answer !== 'object' || !answer) return null;
  if (path === 'chest/' && method === 'POST') return 'chest';
  if (path === 'ledger/') {
    const { results } = answer as Page<Entry>;
    return results.some((entry) => entry.kind === 'refund') ? 'refund' : null;
  }
  if (path.startsWith('orders/')) {
    const order = 'order' in answer ? (answer as Checkout).order : (answer as Order);
    return order.status === 'paid' ? TASK_OF_METHOD[order.method] : null;
  }
  return null;
}
