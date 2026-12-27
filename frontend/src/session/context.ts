import { createContext, use } from 'react';

import type { AppConfig, User } from '@api/types';

export interface Session {
  user: User;
  config: AppConfig;
  /** For answers that already carry the new balance. */
  setBalance: (balance: number) => void;
  /** Asks the server again, after a payment for example. */
  refreshUser: () => Promise<void>;
}

export const SessionContext = createContext<Session | null>(null);

export function useSession(): Session {
  const session = use(SessionContext);
  if (!session) throw new Error('useSession works only inside SessionProvider');
  return session;
}
