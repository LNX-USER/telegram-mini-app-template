import { NavLink } from 'react-router';

import { Icon, type IconName } from '@components/Icon/Icon';
import { useMessages } from '@i18n/messages';
import { haptic } from '@telegram/webApp';

import styles from './Tabs.module.css';

export function Tabs() {
  const { tabs } = useMessages();
  const links: { to: string; icon: IconName; text: string }[] = [
    { to: '/', icon: 'chest', text: tabs.home },
    { to: '/shop', icon: 'shop', text: tabs.shop },
    { to: '/profile', icon: 'profile', text: tabs.profile },
  ];
  return (
    <nav className={styles.tabs}>
      {links.map(({ to, icon, text }) => (
        <NavLink key={to} to={to} className={styles.tab} onClick={haptic.select}>
          <Icon name={icon} />
          {text}
        </NavLink>
      ))}
    </nav>
  );
}
