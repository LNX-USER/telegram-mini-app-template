import { api } from '@api/client';
import type { Checkout, Method, Order } from '@api/types';
import { openInvoice } from '@telegram/webApp';

export interface Purchase {
  items: { slug: string; quantity: number }[];
  method: Method;
  address?: string;
  comment?: string;
}

export interface Payment {
  /** "pending" means that the money is on its way, the order will know. */
  result: 'paid' | 'pending' | 'cancelled' | 'failed';
  order: Order;
}

const PAUSE_MS = 1000;
/** A purchase in Stars opens on the same screen, so there it is worth waiting. */
const TRIES = { stars: 15, card: 3, ton: 1, bonuses: 1 };

const wait = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

/** The server learns about the money from Telegram or from the chain, never from the app. */
async function confirm(order: Order): Promise<Payment> {
  for (let i = 0; i < TRIES[order.method]; i++) {
    if (i) await wait(PAUSE_MS);
    // A failed check means only that we do not know yet.
    const fresh = await api.get<Order>(`orders/${order.code}/`).catch(() => null);
    if (fresh?.status === 'paid') return { result: 'paid', order: fresh };
  }
  return { result: 'pending', order };
}

export async function pay(purchase: Purchase, emulator: boolean): Promise<Payment> {
  const checkout = await api.post<Checkout>('orders/', purchase);
  const { order, invoice_link, transfer } = checkout;
  if (order.status === 'paid') return { result: 'paid', order };

  if (invoice_link) {
    const closed = await openInvoice(invoice_link);
    if (closed === 'cancelled' || closed === 'failed') return { result: closed, order };
    return confirm(order);
  }
  if (transfer) {
    if (emulator) {
      await api.post(`dev/transfers/${order.code}/`);
    } else {
      // The wallet library is large, so it is loaded only when somebody pays with it.
      const { sendTransfer } = await import('./wallet');
      if (!(await sendTransfer(transfer))) return { result: 'cancelled', order };
    }
    return confirm(order);
  }
  return { result: 'failed', order };
}
