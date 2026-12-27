import { expect, test } from 'vitest';

import { clock } from './clock';

test.each([
  [0, '00:00:00'],
  [-5000, '00:00:00'],
  [59_001, '00:01:00'],
  [25_509_000, '07:05:09'],
])('%i ms is %s', (ms, text) => {
  expect(clock(ms)).toBe(text);
});
