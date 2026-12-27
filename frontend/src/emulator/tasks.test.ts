import { expect, test } from 'vitest';

import { taskDoneBy } from './tasks';

const call = (method: string, path: string, answer: unknown, status = 200) =>
  taskDoneBy({ method, path, answer, status });

test('looking at the chest is not opening it', () => {
  expect(call('GET', 'chest/', { available: true })).toBeNull();
  expect(call('POST', 'chest/', { coins: 25 })).toBe('chest');
  expect(call('POST', 'chest/', { code: 'already_claimed' }, 409)).toBeNull();
});

test('an order counts once it is paid', () => {
  expect(call('GET', 'orders/a1/', { method: 'stars', status: 'pending' })).toBeNull();
  expect(call('GET', 'orders/a1/', { method: 'stars', status: 'paid' })).toBe('stars');
  expect(call('POST', 'orders/', { order: { method: 'coins', status: 'paid' } })).toBe(
    'coins',
  );
});

test('a refund is seen in the history', () => {
  expect(call('GET', 'ledger/', { results: [{ kind: 'daily' }] })).toBeNull();
  expect(call('GET', 'ledger/', { results: [{ kind: 'refund' }] })).toBe('refund');
});
