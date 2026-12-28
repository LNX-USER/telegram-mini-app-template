import { useRef, useState } from 'react';

import type { Order } from '@api/types';
import { errorText, useMessages } from '@i18n/messages';
import { useSession } from '@session/context';
import { haptic } from '@telegram/webApp';

import { pay, type Purchase } from './pay';

/** `onSent` runs when the money has left, also before the server has seen it. */
export function usePayment(onSent: (order: Order) => unknown) {
  const t = useMessages();
  const { config, refresh } = useSession();
  const [waiting, setWaiting] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  // The state is one render late, a double tap is faster.
  const busy = useRef(false);

  async function start(purchase: Purchase) {
    if (busy.current) return;
    busy.current = true;
    setWaiting(true);
    setProblem(null);
    try {
      const { result, order } = await pay(purchase, config.emulator);
      if (result === 'cancelled' || result === 'failed') {
        if (result === 'failed') haptic.error();
        setProblem(t.payment[result]);
      } else {
        if (result === 'paid') haptic.success();
        await refresh();
        await onSent(order);
      }
    } catch (error) {
      haptic.error();
      setProblem(errorText(t, error));
      // The menu or the bonuses may have changed since the last answer.
      void refresh();
    }
    busy.current = false;
    setWaiting(false);
  }

  return { waiting, problem, start };
}
