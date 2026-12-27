import { Icon } from '@components/Icon/Icon';
import { errorText, type Messages, useMessages } from '@i18n/messages';
import type { PaymentStep } from '@shop/usePayment';

import styles from './PaymentStatus.module.css';

const TEXTS: Record<PaymentStep, (t: Messages, error: unknown) => string | null> = {
  choosing: () => null,
  waiting: (t) => t.shop.waiting,
  paid: (t) => t.shop.paid,
  pending: (t) => t.shop.pending,
  cancelled: (t) => t.shop.cancelled,
  failed: (t) => t.errors.payment_failed,
  refused: errorText,
};

interface Props {
  step: PaymentStep;
  error: unknown;
}

export function PaymentStatus({ step, error }: Props) {
  const text = TEXTS[step](useMessages(), error);
  return (
    // Always on the page: a live region that appears together with its text stays silent.
    <div role="status">
      {text && (
        <p className={`${styles.status} ${styles[step] ?? ''}`}>
          {step === 'waiting' && <span className={styles.spinner} />}
          {step === 'paid' && <Icon name="check" />}
          {text}
        </p>
      )}
    </div>
  );
}
