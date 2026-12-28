import { Link } from 'react-router';

import type { Order, Page } from '@api/types';
import { useOnReturn } from '@api/useOnReturn';
import { useResource } from '@api/useResource';
import { useMessages } from '@i18n/messages';
import { isUnderWay, STEPS } from '@orders/order';

import styles from './UnderWay.module.css';

/** The way back to an order that is still being made or carried. */
export function UnderWay() {
  const t = useMessages();
  const { data, reload } = useResource<Page<Order>>('orders/');
  useOnReturn(reload);
  const order = data?.results.find(isUnderWay);
  if (!order?.step) return null;
  const at = STEPS.indexOf(order.step);
  return (
    <Link to={`/orders/${order.code}`} className={styles.line}>
      <img src="/art/order.svg" alt="" />
      <p>
        {t.steps[order.step]}
        <small>{t.order.number(order.number)}</small>
      </p>
      <span className={styles.progress} aria-hidden="true">
        <i />
        {STEPS.map((step, i) => (
          <i key={step} className={i > at ? styles.ahead : undefined} />
        ))}
      </span>
    </Link>
  );
}
