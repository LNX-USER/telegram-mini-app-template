import { useEffect } from 'react';

import { useChestScene } from '@chest/useChestScene';
import { Board } from '@components/Board/Board';
import { Button } from '@components/Button/Button';
import { Notice } from '@components/Notice/Notice';
import { errorText, useMessages } from '@i18n/messages';
import { useSession } from '@session/context';

import { Countdown } from './Countdown';
import styles from './Home.module.css';
import { Score } from './Score';
import { useDailyChest } from './useDailyChest';

export function DailyChest({ onNextDay }: { onNextDay: () => void }) {
  const { user } = useSession();
  const { canvas, scene } = useChestScene();
  const daily = useDailyChest((rarity) => scene?.open(rarity));
  const { step, prize } = daily;

  useEffect(() => {
    if (step === 'empty') scene?.showEmpty();
  }, [scene, step]);

  return (
    <div className={styles.home}>
      <Score step={step} prize={prize} balance={user.balance} />

      <div className={styles.stage}>
        <div className={styles.floor}>
          <Board />
        </div>
        {!scene && <img className={styles.placeholder} src="/chest.webp" alt="" />}
        <canvas ref={canvas} className={styles.canvas} />
      </div>

      <div className={styles.action}>
        <Action {...daily} onNextDay={onNextDay} />
      </div>
    </div>
  );
}

type ActionProps = ReturnType<typeof useDailyChest> & { onNextDay: () => void };

function Action({ step, nextAt, refusal, chest, open, onNextDay }: ActionProps) {
  const t = useMessages();

  if (step === 'empty' && nextAt) return <Countdown until={nextAt} onEnd={onNextDay} />;
  if (step === 'won') return null;
  if (!chest.data) {
    return (
      chest.error && <Notice error={chest.error} onRetry={() => void chest.reload()} />
    );
  }
  return (
    <>
      {refusal && <p role="alert">{errorText(t, refusal)}</p>}
      <Button disabled={step !== 'ready'} onClick={() => void open()}>
        {step === 'ready' ? t.home.open : t.home.opening}
      </Button>
    </>
  );
}
