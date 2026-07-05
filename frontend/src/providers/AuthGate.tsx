import {
  useCallback,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react';

import { authenticateWithTelegram } from '@/api/auth';
import LoadingPage from '@/pages/LoadingPage/LoadingPage';
import {
  AuthContext,
  type AuthContextValue,
  type AuthStatus,
} from '@/providers/authContext';
import type { User } from '@/types';

const STORAGE_KEYS = {
  user: 'miniapp:user',
  accessToken: 'miniapp:access_token',
  refreshToken: 'miniapp:refresh_token',
};

function createMockInitData(): string {
  const mockUser = {
    id: Number(import.meta.env.VITE_MOCK_TELEGRAM_USER_ID || 100000001),
    first_name: 'Template',
    username: import.meta.env.VITE_MOCK_TELEGRAM_USERNAME || 'template_user',
    language_code: 'en',
  };

  const params = new URLSearchParams({
    user: JSON.stringify(mockUser),
    auth_date: Math.floor(Date.now() / 1000).toString(),
  });
  return params.toString();
}

function getTelegramInitData(): string {
  const telegramInitData = window.Telegram?.WebApp?.initData;
  if (telegramInitData) {
    return telegramInitData;
  }

  const envInitData = import.meta.env.VITE_TELEGRAM_INIT_DATA;
  if (envInitData) {
    return envInitData;
  }

  if (
    import.meta.env.DEV ||
    import.meta.env.VITE_ALLOW_MOCK_INIT_DATA === 'true'
  ) {
    return createMockInitData();
  }

  return '';
}

function loadStoredUser(): User | null {
  try {
    const rawUser = localStorage.getItem(STORAGE_KEYS.user);
    return rawUser ? (JSON.parse(rawUser) as User) : null;
  } catch {
    return null;
  }
}

interface Props {
  children: ReactNode;
}

export default function AuthGate({ children }: Props) {
  const [status, setStatus] = useState<AuthStatus>('loading');
  const [user, setUser] = useState<User | null>(() => loadStoredUser());
  const [accessToken, setAccessToken] = useState<string | null>(() =>
    localStorage.getItem(STORAGE_KEYS.accessToken),
  );
  const [refreshToken, setRefreshToken] = useState<string | null>(() =>
    localStorage.getItem(STORAGE_KEYS.refreshToken),
  );
  const [error, setError] = useState<string | null>(null);

  const signOut = useCallback(() => {
    localStorage.removeItem(STORAGE_KEYS.user);
    localStorage.removeItem(STORAGE_KEYS.accessToken);
    localStorage.removeItem(STORAGE_KEYS.refreshToken);
    setUser(null);
    setAccessToken(null);
    setRefreshToken(null);
    setStatus('error');
    setError('Signed out.');
  }, []);

  useEffect(() => {
    let alive = true;

    async function signIn() {
      try {
        const initData = getTelegramInitData();
        if (!initData) {
          throw new Error('Telegram initData is not available.');
        }

        const auth = await authenticateWithTelegram(initData);
        if (!alive) return;

        localStorage.setItem(STORAGE_KEYS.user, JSON.stringify(auth.user));
        localStorage.setItem(STORAGE_KEYS.accessToken, auth.access_token);
        localStorage.setItem(STORAGE_KEYS.refreshToken, auth.refresh_token);

        setUser(auth.user);
        setAccessToken(auth.access_token);
        setRefreshToken(auth.refresh_token);
        setStatus('authenticated');
      } catch (authError) {
        if (!alive) return;
        setStatus('error');
        setError(
          authError instanceof Error ? authError.message : 'Authentication failed.',
        );
      }
    }

    void signIn();

    return () => {
      alive = false;
    };
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({
      status,
      user,
      accessToken,
      refreshToken,
      error,
      signOut,
    }),
    [status, user, accessToken, refreshToken, error, signOut],
  );

  if (status === 'loading') {
    return <LoadingPage />;
  }

  if (status === 'error') {
    return (
      <AuthContext.Provider value={value}>
        <main className="auth-error">
          <h1>Authentication failed</h1>
          <p>{error}</p>
        </main>
      </AuthContext.Provider>
    );
  }

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
