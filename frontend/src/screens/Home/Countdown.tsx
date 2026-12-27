import { useEffect, useEffectEvent, useState } from 'react';

import { useMessages } from '@i18n/messages';

import { clock } from './clock';
import styles from './Home.module.css';

/** A phone with a wrong clock must not ask the server in a loop. */
const SHORTEST_WAIT_MS = 30_000;

export function Countdown({ until, onEnd }: { until: string; onEnd: () => void }) {
  const t = useMessages();
  const end = Date.parse(until);
  const [now, setNow] = useState(Date.now);
  const finish = useEffectEvent(onEnd);

  useEffect(() => {
    const tick = setInterval(() => setNow(Date.now()), 1000);
    const wait = Math.max(end - Date.now(), SHORTEST_WAIT_MS);
    const alarm = setTimeout(() => finish(), wait);
    return () => {
      clearInterval(tick);
      clearTimeout(alarm);
    };
  }, [end]);

  return (
    <div className={styles.countdown}>
      <p>{t.home.nextIn}</p>
      <time dateTime={until}>{clock(end - now)}</time>
    </div>
  );
}
