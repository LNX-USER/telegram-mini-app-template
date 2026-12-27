import type { Entry } from '@api/types';
import { usePages } from '@api/usePages';
import { Button } from '@components/Button/Button';
import { Notice } from '@components/Notice/Notice';
import { useMessages, useNumber } from '@i18n/messages';

import styles from './History.module.css';

export function History() {
  const { profile } = useMessages();
  const { items, next, error, loading, more } = usePages<Entry>('ledger/');
  return (
    <section className={styles.history} aria-busy={loading}>
      <h2>{profile.history}</h2>
      {items?.length === 0 && <p>{profile.noHistory}</p>}
      <ul>
        {items?.map((entry) => (
          <Line key={entry.id} entry={entry} />
        ))}
      </ul>
      {error ? (
        <Notice error={error} onRetry={() => void more()} />
      ) : (
        items &&
        next && (
          <Button look="quiet" disabled={loading} onClick={() => void more()}>
            {profile.more}
          </Button>
        )
      )}
    </section>
  );
}

function Line({ entry }: { entry: Entry }) {
  const t = useMessages();
  const format = useNumber();
  const day = new Date(entry.created_at);
  return (
    <li className={styles.line}>
      <span>
        {t.entries[entry.kind]}
        <time dateTime={entry.created_at}>
          {day.toLocaleDateString(t.locale, { day: 'numeric', month: 'long' })}
        </time>
      </span>
      <span className={entry.amount > 0 ? styles.plus : styles.minus}>
        {entry.amount > 0 ? '+' : '−'}
        {format(Math.abs(entry.amount))}
      </span>
    </li>
  );
}
