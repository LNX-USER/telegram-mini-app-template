import { useCallback, useEffect, useState } from 'react';

import { api, ApiError } from './client';

interface State<T> {
  data: T | null;
  error: ApiError | null;
}

/** Loads one address. `reload` keeps the old data on the screen meanwhile. */
export function useResource<T>(path: string) {
  const [state, setState] = useState<State<T>>({ data: null, error: null });

  const reload = useCallback(async () => {
    try {
      setState({ data: await api.get<T>(path), error: null });
    } catch (error) {
      if (!(error instanceof ApiError)) throw error;
      setState((old) => ({ ...old, error }));
    }
  }, [path]);

  useEffect(() => {
    void reload();
  }, [reload]);

  return { ...state, reload };
}
