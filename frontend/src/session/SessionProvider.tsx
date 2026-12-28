import { type ReactNode, useCallback, useEffect, useMemo } from 'react';

import type { AppConfig, User } from '@api/types';
import { useResource } from '@api/useResource';
import { Notice } from '@components/Notice/Notice';
import { Splash } from '@components/Splash/Splash';

import { SessionContext } from './context';

/** Loads the user and the settings side by side. Below it both are always there. */
export function SessionProvider({ children }: { children: ReactNode }) {
  const config = useResource<AppConfig>('config/');
  const me = useResource<User>('me/');
  const { reload: refreshUser, change: changeUser } = me;

  const setBalance = useCallback(
    (balance: number) => changeUser((user) => ({ ...user, balance })),
    [changeUser],
  );

  // Coins may change while the app is hidden: a refund, a friend, a bonus.
  useEffect(() => {
    const onReturn = () => void (document.hidden || refreshUser());
    document.addEventListener('visibilitychange', onReturn);
    return () => document.removeEventListener('visibilitychange', onReturn);
  }, [refreshUser]);

  const session = useMemo(
    () =>
      me.data &&
      config.data && {
        user: me.data,
        config: config.data,
        setBalance,
        refreshUser,
      },
    [me.data, config.data, setBalance, refreshUser],
  );

  if (session) return <SessionContext value={session}>{children}</SessionContext>;

  const failed = [me, config].filter((resource) => resource.error);
  if (failed.length === 0) return <Splash />;
  return (
    <Notice
      error={failed[0].error}
      onRetry={() => failed.forEach((resource) => void resource.reload())}
    />
  );
}
