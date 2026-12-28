import type { Order, Step } from '@api/types';

export const STEPS: Step[] = ['making', 'on_the_way', 'delivered'];

/** Paid goods that have not arrived yet. */
export const isUnderWay = ({ step }: Order) => step !== null && step !== 'delivered';

/** Nothing changes by itself any more, so there is no need to ask the server. */
export const isFinished = ({ status, step }: Order) =>
  status === 'refunded' || (status === 'paid' && (step === null || step === 'delivered'));

export type OrderState = 'pending' | 'refunding' | 'refunded' | 'digital' | Step;

/** One word for what to tell the buyer. */
export const stateOf = ({ status, step }: Order): OrderState =>
  status === 'paid' ? (step ?? 'digital') : status;
