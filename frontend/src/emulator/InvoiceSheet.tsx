import { useEffect, useEffectEvent, useState } from 'react';

import { getInvoice, type Invoice, payInvoice } from './devApi';
import type { InvoiceAnswer } from './host';
import { PhoneSheet } from './PhoneSheet';
import styles from './PhoneSheet.module.css';

interface Props {
  slug: string;
  language: string;
  onClose: (status: InvoiceAnswer) => void;
}

/** The payment window of Telegram. All three buttons are worth trying. */
export function InvoiceSheet({ slug, language, onClose }: Props) {
  const [invoice, setInvoice] = useState<Invoice | null>(null);

  const fail = useEffectEvent(() => onClose('failed'));

  useEffect(() => {
    getInvoice(slug).then(setInvoice, () => fail());
  }, [slug]);

  const confirm = () =>
    payInvoice(slug).then(
      () => onClose('paid'),
      () => onClose('failed'),
    );

  return (
    <PhoneSheet title="Test payment" onClose={() => onClose('cancelled')}>
      <p>
        {invoice ? `${invoice.title[language]}. No real Stars are spent.` : 'Loading'}
      </p>
      <button type="button" disabled={!invoice} onClick={() => void confirm()}>
        Pay {invoice?.stars} Stars
      </button>
      <button type="button" className={styles.quiet} onClick={() => onClose('failed')}>
        Let the payment fail
      </button>
      <button type="button" className={styles.quiet} onClick={() => onClose('cancelled')}>
        Cancel
      </button>
    </PhoneSheet>
  );
}
