import { Button } from '@components/Button/Button';
import { useMessages } from '@i18n/messages';
import { useSession } from '@session/context';
import { share } from '@telegram/webApp';

import styles from './Profile.module.css';

export function Invite() {
  const { profile } = useMessages();
  const { user, config } = useSession();
  if (!config.bot_username) return null;

  const link = `https://t.me/${config.bot_username}?startapp=ref_${user.referral_code}`;
  return (
    <section className={styles.invite}>
      <Button onClick={() => share(link, profile.inviteText)}>{profile.invite}</Button>
      <p>{profile.inviteHint}</p>
    </section>
  );
}
