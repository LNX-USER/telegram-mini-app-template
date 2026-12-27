import { useMessages } from '@i18n/messages';

import styles from './Splash.module.css';

export function Splash() {
  const t = useMessages();
  return (
    <div className={styles.splash} role="status" aria-label={t.loading}>
      <img src="/coin.webp" alt="" width={72} height={72} />
    </div>
  );
}
