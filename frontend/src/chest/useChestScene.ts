import { useEffect, useRef, useState } from 'react';

import { haptic } from '@telegram/webApp';

import type { ChestScene } from './scene';

/** Loads Three.js apart from the app. `scene` is null until then, or for good without WebGL. */
export function useChestScene() {
  const canvas = useRef<HTMLCanvasElement>(null);
  const [scene, setScene] = useState<ChestScene | null>(null);

  useEffect(() => {
    let gone = false;
    let created: ChestScene | undefined;

    async function load(element: HTMLCanvasElement) {
      const { ChestScene } = await import('./scene');
      if (gone) return;
      created = new ChestScene(element, { onKnock: haptic.knock });
      setScene(created);
    }
    if (canvas.current) {
      load(canvas.current).catch((error: unknown) => {
        console.warn('The chest stays a picture:', error);
      });
    }

    return () => {
      gone = true;
      created?.destroy();
    };
  }, []);

  return { canvas, scene };
}
