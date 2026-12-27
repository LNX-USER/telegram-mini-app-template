import type { ApiError } from '@api/client';
import { Button } from '@components/Button/Button';
import { errorText, useMessages } from '@i18n/messages';

import styles from './Notice.module.css';

interface Props {
  error: ApiError | null;
  onRetry: () => void;
}

/** Something did not load: what happened and a way out. */
export function Notice({ error, onRetry }: Props) {
  const t = useMessages();
  return (
    <div className={styles.notice} role="alert">
      <p>{errorText(t, error)}</p>
      <Button onClick={onRetry}>{t.retry}</Button>
    </div>
  );
}
