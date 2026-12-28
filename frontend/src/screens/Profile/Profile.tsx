import { useEffect } from 'react';

import type { Product } from '@api/types';
import { useResource } from '@api/useResource';
import { Coin } from '@components/Coin/Coin';
import { CountUp } from '@components/CountUp/CountUp';
import { useSession } from '@session/context';

import { Avatar } from './Avatar';
import { History } from './History';
import { Invite } from './Invite';
import { LanguageSwitch } from './LanguageSwitch';
import styles from './Profile.module.css';

/** The one product that shows up outside the shop. */
const CROWN = 'crown';

export function Profile() {
  const { user, refreshUser } = useSession();
  const { data: products } = useResource<Product[]>('products/');
  const crowned = products?.some(({ slug, owned }) => slug === CROWN && owned) ?? false;

  // A refund or a friend may have changed the balance since the last answer.
  useEffect(() => void refreshUser(), [refreshUser]);

  return (
    <div className={styles.profile}>
      <header className={styles.header}>
        <Avatar user={user} crowned={crowned} />
        <div className={styles.about}>
          <h1>{user.first_name || user.username}</h1>
          <p className={styles.balance}>
            <Coin />
            <CountUp value={user.balance} />
          </p>
        </div>
      </header>
      <Invite />
      <LanguageSwitch />
      {/* Every change of the balance is a new line, so the list starts over. */}
      <History key={user.balance} />
    </div>
  );
}
