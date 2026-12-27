import { useCallback, useState } from 'react';

export interface LogLine {
  id: number;
  to: 'Telegram' | 'API';
  text: string;
}

const LENGTH = 60;

/** The newest line comes first. */
export function useLog() {
  const [lines, setLines] = useState<LogLine[]>([]);
  const write = useCallback(
    (to: LogLine['to'], text: string) =>
      setLines((old) =>
        [{ id: (old[0]?.id ?? 0) + 1, to, text }, ...old].slice(0, LENGTH),
      ),
    [],
  );
  return { lines, write };
}
