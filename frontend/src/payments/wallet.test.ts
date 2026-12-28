import { UserRejectsError } from '@tonconnect/ui';
import { beforeEach, expect, test, vi } from 'vitest';

import type { Transfer } from '@api/types';

import { sendTransfer } from './wallet';

const sendTransaction = vi.hoisted(() => vi.fn());

vi.mock('@tonconnect/ui', () => ({
  CHAIN: { MAINNET: '-239', TESTNET: '-3' },
  UserRejectsError: class extends Error {},
  TonConnectUI: class {
    connected = true;
    connectionRestored = Promise.resolve(true);
    sendTransaction = sendTransaction;
  },
}));

const transfer = { address: 'EQ1', amount: '5', payload: 'te6', network: 'testnet' };
const send = () => sendTransfer(transfer as Transfer);

beforeEach(() => vi.stubGlobal('location', { origin: 'https://app.example' }));

test('the wallet gets the transfer of the server', async () => {
  sendTransaction.mockResolvedValue({ boc: '' });

  expect(await send()).toBe(true);
  expect(sendTransaction.mock.lastCall![0]).toMatchObject({
    network: '-3',
    messages: [{ address: 'EQ1', amount: '5', payload: 'te6' }],
  });
});

test('a refusal in the wallet is a cancelled payment', async () => {
  sendTransaction.mockRejectedValue(new UserRejectsError());
  expect(await send()).toBe(false);
});

test('after any other error the money may be on its way', async () => {
  sendTransaction.mockRejectedValue(new Error('The bridge does not answer'));
  expect(await send()).toBe(true);
});
