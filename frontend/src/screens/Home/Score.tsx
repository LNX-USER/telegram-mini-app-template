import { motion } from 'motion/react';
import type { CSSProperties } from 'react';

import type { Prize } from '@api/types';
import { Coin } from '@components/Coin/Coin';
import { CountUp } from '@components/CountUp/CountUp';
import { useMessages, useNumber } from '@i18n/messages';

import styles from './Score.module.css';
import type { Step } from './useDailyChest';

interface Props {
  step: Step;
  prize: Prize | null;
  balance: number;
}

const POP = { type: 'spring', stiffness: 500, damping: 18 } as const;

/** The big number: the balance, and for a moment the prize. */
export function Score({ step, prize, balance }: Props) {
  const t = useMessages();
  const format = useNumber();

  if (step === 'won' && prize) {
    return (
      <div className={styles.score} role="status">
        <motion.p
          className={styles.number}
          style={fitted(`+${format(prize.coins)}`)}
          initial={{ scale: 0.3 }}
          animate={{ scale: 1 }}
          transition={POP}
        >
          <Coin />+{format(prize.coins)}
        </motion.p>
        <p className={styles.caption}>{t.home.won(prize.coins)}</p>
      </div>
    );
  }

  const before = prize ? prize.balance - prize.coins : undefined;
  // The session knows the new balance at once, the screen waits for the coins to fly.
  const shown = step === 'empty' ? balance : (before ?? balance);
  return (
    <div className={styles.score}>
      <p className={styles.number} style={fitted(format(shown))}>
        <Coin />
        <CountUp value={shown} from={before} />
      </p>
      <p className={styles.caption}>{t.balance}</p>
    </div>
  );
}

/** Lets CSS pick the largest size at which a number of this length fits. */
const fitted = (text: string) => ({ '--length': text.length }) as CSSProperties;
