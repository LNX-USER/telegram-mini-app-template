import { useCallback, useEffect, useState } from 'react';

import { api, ApiError } from './client';
import type { Page } from './types';

interface State<T> {
  items: T[] | null;
  /** The query of the page after the last one, null at the end of the list. */
  next: string | null;
  error: ApiError | null;
}

/** A list with a "show more" button. `more` also tries again after an error. */
export function usePages<T>(path: string) {
  const [state, setState] = useState<State<T>>({ items: null, next: '', error: null });
  const [loading, setLoading] = useState(false);

  const load = useCallback(
    async (query: string) => {
      setLoading(true);
      try {
        const { next, results } = await api.get<Page<T>>(path + query);
        setState((old) => ({
          items: query ? [...(old.items ?? []), ...results] : results,
          next: next && new URL(next, location.origin).search,
          error: null,
        }));
      } catch (error) {
        if (!(error instanceof ApiError)) throw error;
        setState((old) => ({ ...old, error }));
      }
      setLoading(false);
    },
    [path],
  );

  useEffect(() => {
    void load('');
  }, [load]);

  const more = () => load(state.next ?? '');
  return { ...state, loading, more };
}
