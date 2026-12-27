import type { Method, Product } from '@api/types';

export interface Price {
  method: Method;
  amount: number;
}

/** Every way to pay for the product, the main one first. */
export function pricesOf(product: Product): Price[] {
  const all = [
    { method: 'coins', amount: product.price_coins },
    { method: 'stars', amount: product.price_stars },
    // Only for the screen: the server counts TON in whole nanotons.
    { method: 'ton', amount: product.price_ton && Number(product.price_ton) },
  ] as const;
  return all.filter((price): price is Price => Boolean(price.amount));
}
