import {
  animate,
  motion,
  useMotionValue,
  useReducedMotion,
  useTransform,
} from 'motion/react';
import { useEffect } from 'react';

import { useNumber } from '@i18n/messages';

interface Props {
  value: number;
  /** Where to start on the first render. Without it the number just stands there. */
  from?: number;
}

export function CountUp({ value, from = value }: Props) {
  const format = useNumber();
  const calm = useReducedMotion();
  const current = useMotionValue(from);
  const text = useTransform(current, (n) => format(Math.round(n)));

  useEffect(() => {
    const run = animate(current, value, { duration: calm ? 0 : 0.9, ease: 'easeOut' });
    return () => run.stop();
  }, [current, value, calm]);

  return <motion.span>{text}</motion.span>;
}
