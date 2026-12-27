import { useState } from 'react';

import { api, ApiError } from '@api/client';
import type { Chest, Prize, Rarity } from '@api/types';
import { useResource } from '@api/useResource';
import { useSession } from '@session/context';
import { haptic } from '@telegram/webApp';

const PRIZE_ON_SCREEN_MS = 2200;

type Step = 'ready' | 'opening' | 'won' | 'empty';

export function useDailyChest(play: (rarity: Rarity) => Promise<void> | undefined) {
  const { setBalance } = useSession();
  const chest = useResource<Chest>('chest/');
  const [step, setStep] = useState<Step>('ready');
  const [prize, setPrize] = useState<Prize | null>(null);
  const [refusal, setRefusal] = useState<ApiError | null>(null);

  async function open() {
    setStep('opening');
    setRefusal(null);
    try {
      // The coins are already on the account here, the rest is only a show.
      const won = await api.post<Prize>('chest/');
      setPrize(won);
      setBalance(won.balance);
      await play(won.rarity);
      haptic.success();
      setStep('won');
      setTimeout(() => setStep('empty'), PRIZE_ON_SCREEN_MS);
    } catch (error) {
      if (!(error instanceof ApiError)) throw error;
      haptic.error();
      setRefusal(error);
      setStep('ready');
      if (error.code === 'already_claimed') void chest.reload();
    }
  }

  return {
    step: step === 'ready' && chest.data?.available === false ? 'empty' : step,
    nextAt: prize?.next_at ?? chest.data?.next_at,
    prize,
    refusal,
    loading: chest,
    open,
  };
}
