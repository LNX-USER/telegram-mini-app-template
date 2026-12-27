import { expect, test } from 'vitest';

import { en } from './en';
import { ru } from './ru';

test.each([
  [1, 'монета'],
  [2, 'монеты'],
  [5, 'монет'],
  [11, 'монет'],
  [21, 'монета'],
])('Russian: %i %s', (n, word) => {
  expect(ru.coins(n)).toBe(word);
});

test.each([
  [1, 'coin'],
  [2, 'coins'],
  [21, 'coins'],
])('English: %i %s', (n, word) => {
  expect(en.coins(n)).toBe(word);
});
