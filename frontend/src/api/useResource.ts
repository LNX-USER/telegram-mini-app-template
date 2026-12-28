import { useCallback, useEffect, useRef, useState } from 'react';

import { api, ApiError } from './client';

interface State<T> {
  data: T | null;
  error: ApiError | null;
}

/** Loads one address. `reload` keeps the old data on the screen meanwhile. */
export function useResource<T>(path: string) {
  const [state, setState] = useState<State<T>>({ data: null, error: null });
  const version = useRef(0);

  const reload = useCallback(async () => {
    const started = ++version.current;
    const settle = (next: (old: State<T>) => State<T>) => {
      // Something newer is on the screen already, this answer is out of date.
      const late = started !== version.current;
      setState((old) => (late && old.data ? old : next(old)));
    };
    try {
      const data = await api.get<T>(path);
      settle(() => ({ data, error: null }));
    } catch (error) {
      if (!(error instanceof ApiError)) throw error;
      settle((old) => ({ ...old, error }));
    }
  }, [path]);

  /** For news that came with another answer, so there is no need to ask again. */
  const change = useCallback((update: (data: T) => T) => {
    version.current++;
    setState((old) => (old.data ? { ...old, data: update(old.data) } : old));
  }, []);

  useEffect(() => {
    void reload();
  }, [reload]);

  return { ...state, reload, change };
}
