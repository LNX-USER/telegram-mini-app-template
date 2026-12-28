import type { Product } from '@api/types';
import { Board } from '@components/Board/Board';
import { Button } from '@components/Button/Button';
import { Sheet } from '@components/Sheet/Sheet';
import { useMessages } from '@i18n/messages';
import { PaymentForm } from '@payments/PaymentForm';
import { PaymentStatus } from '@payments/PaymentStatus';
import { usePayment } from '@payments/usePayment';

import styles from './ProductSheet.module.css';

interface Props {
  product: Product;
  onPaid: () => Promise<void>;
  onClose: () => void;
}

export function ProductSheet({ product, onPaid, onClose }: Props) {
  const t = useMessages();
  const { step, error, start } = usePayment(product, onPaid);
  const finished = step === 'paid' || step === 'pending';
  const owned = product.owned && !finished;

  return (
    <Sheet label={product.title} onClose={onClose}>
      <div className={styles.window}>
        <img src={product.image} alt="" />
        <Board />
      </div>
      <div className={styles.body}>
        <h2>{product.title}</h2>
        <p>{product.text}</p>
        {owned && <strong>{t.shop.owned}</strong>}
        <PaymentStatus step={step} error={error} />
        {finished || owned ? (
          <Button onClick={onClose}>{t.close}</Button>
        ) : (
          <PaymentForm
            product={product}
            busy={step === 'waiting'}
            onPay={(method, delivery) => void start(method, delivery)}
          />
        )}
      </div>
    </Sheet>
  );
}
