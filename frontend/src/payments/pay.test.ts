import { afterEach, beforeEach, expect, test, vi } from 'vitest';

import { api, ApiError } from '@api/client';
import type { Product } from '@api/types';
import { type InvoiceStatus, openInvoice } from '@telegram/webApp';

import { pay } from './pay';

vi.mock('@telegram/webApp', () => ({ initData: '', openInvoice: vi.fn() }));
vi.mock('@i18n/language', () => ({ language: () => 'en' }));

const get = vi.spyOn(api, 'get');
const post = vi.spyOn(api, 'post');

const order = (status: string) => ({ code: 'a1', status });
const crown = { slug: 'crown' } as Product;

async function payWithStars(closedAs: InvoiceStatus) {
  post.mockResolvedValue({ order: order('pending'), invoice_link: 'https://t.me/$x' });
  vi.mocked(openInvoice).mockResolvedValue(closedAs);
  const result = pay({ product: crown, method: 'stars', emulator: false });
  await vi.runAllTimersAsync();
  return result;
}

beforeEach(() => vi.useFakeTimers());
afterEach(() => {
  vi.useRealTimers();
  vi.resetAllMocks();
});

test('coins are paid at once, without a window', async () => {
  post.mockResolvedValue({ order: order('paid') });

  expect(await pay({ product: crown, method: 'coins', emulator: false })).toBe('paid');
  expect(openInvoice).not.toHaveBeenCalled();
});

test('Stars are paid only when the server says so', async () => {
  get.mockResolvedValueOnce(order('pending')).mockResolvedValueOnce(order('paid'));

  expect(await payWithStars('paid')).toBe('paid');
  expect(get).toHaveBeenCalledTimes(2);
});

test('a closed window is a cancelled payment', async () => {
  expect(await payWithStars('cancelled')).toBe('cancelled');
  expect(get).not.toHaveBeenCalled();
});

test('a lost network does not turn a payment into a failure', async () => {
  get.mockRejectedValueOnce(new ApiError(0, 'offline')).mockResolvedValue(order('paid'));

  expect(await payWithStars('paid')).toBe('paid');
});

test('a payment nobody has confirmed yet is pending', async () => {
  get.mockResolvedValue(order('pending'));

  expect(await payWithStars('paid')).toBe('pending');
});
