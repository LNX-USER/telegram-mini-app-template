import { CHAIN, TonConnectUI, UserRejectsError } from '@tonconnect/ui';

import type { Transfer } from '@api/types';

let ui: TonConnectUI | undefined;

const connector = () =>
  (ui ??= new TonConnectUI({
    manifestUrl: `${location.origin}/api/tonconnect-manifest.json`,
  }));

async function connect(tonConnect: TonConnectUI): Promise<boolean> {
  await tonConnect.connectionRestored;
  if (tonConnect.connected) return true;
  await tonConnect.openModal();
  return new Promise((resolve) => {
    const stop = tonConnect.onModalStateChange((state) => {
      if (state.status !== 'closed') return;
      stop();
      resolve(tonConnect.connected);
    });
  });
}

/** Asks the wallet to pay. False only when the user surely did not. */
export async function sendTransfer(transfer: Transfer): Promise<boolean> {
  const tonConnect = connector();
  if (!(await connect(tonConnect))) return false;
  try {
    await tonConnect.sendTransaction({
      validUntil: Math.floor(Date.now() / 1000) + 600,
      network: transfer.network === 'testnet' ? CHAIN.TESTNET : CHAIN.MAINNET,
      messages: [
        { address: transfer.address, amount: transfer.amount, payload: transfer.payload },
      ],
    });
  } catch (error) {
    // After any other error the money may still be on its way: the server will tell.
    if (error instanceof UserRejectsError) return false;
  }
  return true;
}
