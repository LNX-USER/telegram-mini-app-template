import { Icon } from '@components/Icon/Icon';
import { errorText, type Messages, useMessages } from '@i18n/messages';

import styles from './PaymentStatus.module.css';
import type { PaymentStep } from './usePayment';

const TEXTS: Record<PaymentStep, (t: Messages, error: unknown) => string | null> = {
  choosing: () => null,
  waiting: (t) => t.payment.waiting,
  paid: (t) => t.payment.paid,
  pending: (t) => t.payment.pending,
  cancelled: (t) => t.payment.cancelled,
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
