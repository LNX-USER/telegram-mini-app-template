import { Outlet, useLocation, useNavigate } from 'react-router';

import { useBackButton } from '@telegram/hooks';

import styles from './Layout.module.css';
import { Tabs } from './Tabs';

/** /shop/crown → /shop → /, and nowhere from there. */
function parentOf(pathname: string): string | null {
  if (pathname === '/') return null;
  return pathname.slice(0, pathname.lastIndexOf('/')) || '/';
}

export function Layout() {
  const { pathname } = useLocation();
  const parent = parentOf(pathname);
  const navigate = useNavigate();
  useBackButton(parent === null ? null : () => void navigate(parent));

  return (
    <div className={styles.layout}>
      {/* A new tab is a new element, so it starts from the top. */}
      <main key={pathname.split('/')[1]} className={styles.main}>
        <Outlet />
      </main>
      <Tabs />
    </div>
  );
}
