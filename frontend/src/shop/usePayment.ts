import { useState } from 'react';

import type { Method, Product } from '@api/types';
import { useSession } from '@session/context';
import { haptic } from '@telegram/webApp';

import { pay, type PayResult } from './pay';

export type PaymentStep = 'choosing' | 'waiting' | 'refused' | PayResult;

interface Payment {
  step: PaymentStep;
  /** Why the server refused. */
  error?: unknown;
}

export function usePayment(product: Product, onPaid: () => Promise<void>) {
  const { config, refreshUser } = useSession();
  const [payment, setPayment] = useState<Payment>({ step: 'choosing' });

  async function start(method: Method, delivery?: string) {
    setPayment({ step: 'waiting' });
    try {
      const step = await pay({ product, method, delivery, emulator: config.emulator });
      if (step === 'paid') {
        haptic.success();
        await Promise.all([refreshUser(), onPaid()]);
      }
      setPayment({ step });
    } catch (error) {
      haptic.error();
      setPayment({ step: 'refused', error });
    }
  }

  return { ...payment, start };
}
