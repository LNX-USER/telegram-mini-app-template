import type { Product } from '@api/types';
import { useMessages, useNumber } from '@i18n/messages';
import { MethodIcon } from '@payments/MethodIcon';
import { pricesOf } from '@payments/prices';

import styles from './PriceTag.module.css';

export function PriceTag({ product }: { product: Product }) {
  const t = useMessages();
  const format = useNumber();
  const [price] = pricesOf(product);

  if (product.owned) return <span className={styles.owned}>{t.shop.owned}</span>;
  if (!price) return null;
  return (
    <span className={styles.tag}>
      <MethodIcon method={price.method} />
      {format(price.amount)}
    </span>
  );
}
