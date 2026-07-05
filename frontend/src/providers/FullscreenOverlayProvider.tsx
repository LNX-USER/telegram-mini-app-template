import {
  useState,
  useCallback,
  useMemo,
} from 'react';
import type { PropsWithChildren } from 'react';

import { FullscreenOverlayContext } from './fullscreenOverlayContext';

export const FullscreenOverlayProvider = ({ children }: PropsWithChildren) => {
  const [isOverlayActive, setIsOverlayActive] = useState(false);

  const setOverlayActive = useCallback((active: boolean) => {
    setIsOverlayActive(active);
  }, []);

  const value = useMemo(
    () => ({ isOverlayActive, setOverlayActive }),
    [isOverlayActive, setOverlayActive],
  );

  return (
    <FullscreenOverlayContext.Provider value={value}>
      {children}
    </FullscreenOverlayContext.Provider>
  );
};
