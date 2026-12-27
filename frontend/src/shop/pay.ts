import { api } from '@api/client';
import type { Checkout, Method, Order, Product } from '@api/types';
import { openInvoice } from '@telegram/webApp';

export type PayResult = 'paid' | 'pending' | 'cancelled' | 'failed';

interface Request {
  product: Product;
  method: Method;
  delivery?: string;
  emulator: boolean;
}

const wait = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

/** The server learns about the money from Telegram or from the chain, never from the app. */
async function confirm(code: string, tries: number, pause: number): Promise<PayResult> {
  for (let i = 0; i < tries; i++) {
    // A failed check means only that we do not know yet.
    const order = await api.get<Order>(`orders/${code}/`).catch(() => null);
    if (order?.status === 'paid') return 'paid';
    await wait(pause);
  }
  return 'pending';
}

export async function pay({
  product,
  method,
  delivery,
  emulator,
}: Request): Promise<PayResult> {
  const { order, invoice_link, transfer } = await api.post<Checkout>('orders/', {
    product: product.slug,
    method,
    delivery,
  });
  if (order.status === 'paid') return 'paid';

  if (invoice_link) {
    const status = await openInvoice(invoice_link);
    return status === 'paid' || status === 'pending'
      ? confirm(order.code, 15, 1000)
      : status;
  }
  if (transfer) {
    if (emulator) {
      await api.post(`dev/transfers/${order.code}/`);
    } else {
      // The wallet library is large, so it is loaded only when somebody pays with it.
      const { sendTransfer } = await import('./wallet');
      if (!(await sendTransfer(transfer))) return 'cancelled';
    }
    return confirm(order.code, 24, 5000);
  }
  return 'failed';
}
