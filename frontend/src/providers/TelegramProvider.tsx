import { useEffect, type ReactNode } from 'react';

interface Props {
  children: ReactNode;
}

export default function TelegramProvider({ children }: Props) {
  useEffect(() => {
    const tg = window.Telegram?.WebApp;
    if (!tg) return;

    try {
      tg.ready();
      tg.enableClosingConfirmation?.();
      tg.disableVerticalSwipes?.();
      tg.lockOrientation?.();

      const isMobile =
        /Android|webOS|iPhone|iPad|iPod|BlackBerry|IEMobile|Opera Mini/i.test(
          navigator.userAgent,
        );

      if (isMobile) {
        if (typeof tg.requestFullscreen === 'function') tg.requestFullscreen();
        setTimeout(() => {
          if (typeof tg.expand === 'function') tg.expand();
        }, 100);
      }
    } catch (e) {
      console.warn('[TelegramProvider] init failed', e);
    }
  }, []);

  return <>{children}</>;
}
