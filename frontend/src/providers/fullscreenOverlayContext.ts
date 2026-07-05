import { createContext, useContext } from 'react';

interface FullscreenOverlayContextValue {
  isOverlayActive: boolean;
  setOverlayActive: (active: boolean) => void;
}

export const FullscreenOverlayContext =
  createContext<FullscreenOverlayContextValue>({
    isOverlayActive: false,
    setOverlayActive: () => {},
  });

export const useFullscreenOverlay = () => useContext(FullscreenOverlayContext);
