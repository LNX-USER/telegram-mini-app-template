import { expect, test } from 'vitest';

import type { Order } from '@api/types';

import { isFinished, isUnderWay, stateOf } from './order';

const order = (status: Order['status'], step: Order['step']) =>
  ({ status, step }) as Order;

test.each([
  [order('pending', null), 'pending', false, false],
  [order('paid', 'making'), 'making', true, false],
  [order('paid', 'on_the_way'), 'on_the_way', true, false],
  [order('paid', 'delivered'), 'delivered', false, true],
  [order('paid', null), 'digital', false, true],
  [order('refunding', null), 'refunding', false, false],
  [order('refunded', null), 'refunded', false, true],
])('%o is %s', (given, state, underWay, finished) => {
  expect(stateOf(given)).toBe(state);
  expect(isUnderWay(given)).toBe(underWay);
  expect(isFinished(given)).toBe(finished);
});
