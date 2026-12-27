import { useState } from 'react';

import type { Method, Product } from '@api/types';
import { Button } from '@components/Button/Button';
import { useMessages, useNumber } from '@i18n/messages';
import { MethodIcon } from '@shop/MethodIcon';
import { type Price, pricesOf } from '@shop/prices';

import styles from './PaymentForm.module.css';

interface Props {
  product: Product;
  busy: boolean;
  onPay: (method: Method, delivery?: string) => void;
}

export function PaymentForm({ product, busy, onPay }: Props) {
  const { shop } = useMessages();
  const format = useNumber();
  const [delivery, setDelivery] = useState('');
  const physical = product.kind === 'physical';

  const labels: Record<Method, (price: Price) => string> = {
    stars: ({ amount }) => shop.payStars(amount),
    coins: ({ amount }) => shop.payCoins(amount),
    ton: ({ amount }) => shop.payTon(format(amount)),
  };

  return (
    <div className={styles.form}>
      {physical && (
        <label className={styles.delivery}>
          {shop.delivery}
          <textarea
            rows={2}
            maxLength={500}
            autoComplete="shipping street-address"
            placeholder={shop.deliveryHint}
            value={delivery}
            disabled={busy}
            onChange={(event) => setDelivery(event.target.value)}
          />
        </label>
      )}
      {pricesOf(product).map((price, i) => (
        <Button
          key={price.method}
          look={i ? 'quiet' : 'action'}
          disabled={busy}
          onClick={() => onPay(price.method, physical ? delivery : undefined)}
        >
          <MethodIcon method={price.method} />
          {labels[price.method](price)}
        </Button>
      ))}
    </div>
  );
}
