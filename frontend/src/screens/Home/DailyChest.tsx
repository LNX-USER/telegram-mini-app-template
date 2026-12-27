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
  const t = useMessages();
  const { user } = useSession();
  const { canvas, scene } = useChestScene();
  const { step, nextAt, prize, refusal, loading, open } = useDailyChest((rarity) =>
    scene?.open(rarity),
  );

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
        {step === 'empty' && nextAt ? (
          <Countdown until={nextAt} onEnd={onNextDay} />
        ) : loading.error && !loading.data ? (
          <Notice error={loading.error} onRetry={() => void loading.reload()} />
        ) : (
          <>
            {refusal && <p role="alert">{errorText(t, refusal)}</p>}
            {loading.data && step !== 'won' && (
              <Button disabled={step !== 'ready'} onClick={() => void open()}>
                {step === 'ready' ? t.home.open : t.home.opening}
              </Button>
            )}
          </>
        )}
      </div>
    </div>
  );
}
