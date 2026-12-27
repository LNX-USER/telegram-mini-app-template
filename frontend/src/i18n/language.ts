import { useSyncExternalStore } from 'react';

import { webApp } from '@telegram/webApp';

export type Language = 'en' | 'ru';

const KEY = 'language';
const listeners = new Set<() => void>();

function initial(): Language {
  const code = localStorage.getItem(KEY) ?? webApp?.initDataUnsafe.user?.language_code;
  return code?.startsWith('ru') ? 'ru' : 'en';
}

let current = initial();
document.documentElement.lang = current;

export const language = () => current;

export function setLanguage(next: Language) {
  current = next;
  localStorage.setItem(KEY, next);
  document.documentElement.lang = next;
  listeners.forEach((notify) => notify());
}

export function useLanguage() {
  return useSyncExternalStore((notify) => {
    listeners.add(notify);
    return () => listeners.delete(notify);
  }, language);
}
