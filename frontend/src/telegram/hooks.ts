import { useEffect, useEffectEvent, useSyncExternalStore } from 'react';

import { paintFrame, webApp } from './webApp';

function onThemeChange(notify: () => void) {
  webApp.onEvent('themeChanged', notify);
  return () => webApp.offEvent('themeChanged', notify);
}

/** Follows the theme of Telegram: sets data-theme on <html> and paints the header. */
export function useTelegramTheme() {
  const theme = useSyncExternalStore(onThemeChange, () => webApp.colorScheme);
  useEffect(() => {
    const root = document.documentElement;
    root.dataset.theme = theme;
    paintFrame(getComputedStyle(root).getPropertyValue('--field').trim());
  }, [theme]);
}

/** Shows Telegram's back button while there is somewhere to go back to. */
export function useBackButton(onBack: (() => void) | null) {
  const handle = useEffectEvent(() => onBack?.());
  const shown = onBack !== null;
  useEffect(() => {
    if (!shown || !webApp.isVersionAtLeast('6.1')) return;
    const click = () => handle();
    webApp.BackButton.onClick(click);
    webApp.BackButton.show();
    return () => {
      webApp.BackButton.offClick(click);
      webApp.BackButton.hide();
    };
  }, [shown]);
}
