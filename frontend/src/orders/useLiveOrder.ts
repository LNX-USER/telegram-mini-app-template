import { useEffect } from 'react';

import type { Order } from '@api/types';
import { useOnReturn } from '@api/useOnReturn';
import { useResource } from '@api/useResource';

import { isFinished } from './order';

/** A buyer looks at an unpaid order waiting for money, at a paid one for a courier. */
const PAUSE_MS = { pending: 2_000, other: 8_000 };

/** The order, asked for again while it can change and somebody is looking. */
export function useLiveOrder(code: string) {
  const resource = useResource<Order>(`orders/${code}/`);
  const { data: order, reload } = resource;
  const finished = order !== null && isFinished(order);
  const pause = order?.status === 'pending' ? PAUSE_MS.pending : PAUSE_MS.other;

  useEffect(() => {
    if (finished) return;
    const timer = setInterval(() => void (document.hidden || reload()), pause);
    return () => clearInterval(timer);
  }, [finished, pause, reload]);
  useOnReturn(reload);

  return resource;
}
