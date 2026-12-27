import { useState } from 'react';

import type { User } from '@api/types';

import styles from './Avatar.module.css';

export function Avatar({ user, crowned }: { user: User; crowned: boolean }) {
  const [broken, setBroken] = useState(false);
  const [initial] = user.first_name || user.username || '?';
  return (
    <div className={styles.avatar}>
      {user.avatar && !broken ? (
        <img
          className={styles.photo}
          src={user.avatar}
          alt=""
          onError={() => setBroken(true)}
        />
      ) : (
        <span className={styles.initial} aria-hidden="true">
          {initial}
        </span>
      )}
      {crowned && <img className={styles.crown} src="/products/crown.webp" alt="" />}
    </div>
  );
}
