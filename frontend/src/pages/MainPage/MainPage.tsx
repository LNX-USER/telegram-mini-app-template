import { useAuth } from '@/providers';
import { triggerHaptic } from '@/utils/hapticUtils';

import styles from './MainPage.module.css';

export default function MainPage() {
  const { user, signOut } = useAuth();

  const handleSignOut = () => {
    triggerHaptic({ type: 'selection_change' });
    signOut();
  };

  return (
    <section className={styles.page}>
      <h1>Telegram Mini App</h1>
      <dl className={styles.details}>
        <div>
          <dt>User</dt>
          <dd>{user?.username || 'unknown'}</dd>
        </div>
        <div>
          <dt>Telegram ID</dt>
          <dd>{user?.telegram_id}</dd>
        </div>
        <div>
          <dt>Referral code</dt>
          <dd>{user?.referral_code || '-'}</dd>
        </div>
      </dl>
      <button type="button" onClick={handleSignOut}>
        Sign out
      </button>
    </section>
  );
}
