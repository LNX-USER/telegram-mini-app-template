import { useState } from 'react';

import type { Chapter, Product } from '@api/types';
import { List, Row } from '@components/List/List';
import { Top } from '@components/Top/Top';
import { useMessages, useNumber } from '@i18n/messages';
import { usePayment } from '@payments/usePayment';
import { useFrame, useMainButton } from '@telegram/hooks';

import { ChapterRow } from './ChapterRow';
import styles from './Digital.module.css';

const TITLES_TO_SHOW = 4;

interface Props {
  product: Product;
  chapters: Chapter[];
  onBought: () => Promise<void>;
}

export function Offer({ product, chapters, onBought }: Props) {
  const t = useMessages();
  const format = useNumber();
  const [pending, setPending] = useState(false);
  const { waiting, problem, start } = usePayment((order) => {
    // Paid, or the money has gone and the server has not heard of it yet.
    setPending(order.status !== 'paid');
    return onBought();
  });
  const more = chapters.length - TITLES_TO_SHOW;

  useFrame('accent');
  useMainButton({
    text: waiting ? t.payment.waiting : t.digital.buy(format(product.price_stars ?? 0)),
    onClick: () =>
      void start({ items: [{ slug: product.slug, quantity: 1 }], method: 'stars' }),
    loading: waiting,
    disabled: waiting || pending,
  });

  return (
    <>
      <Top surface="accent">
        <img className={styles.cover} src={product.image} alt="" />
      </Top>
      <div className={styles.body}>
        <h1>{product.title}</h1>
        <p className={styles.soft}>{product.text}</p>
        <p role="alert" className={pending ? undefined : styles.problem}>
          {pending ? t.digital.pending : problem}
        </p>
        <List>
          {chapters.slice(0, TITLES_TO_SHOW).map((chapter) => (
            <ChapterRow key={chapter.title} chapter={chapter} />
          ))}
          {more > 0 && (
            <Row>
              <span className={styles.soft}>{t.digital.andMore(more)}</span>
            </Row>
          )}
        </List>
      </div>
    </>
  );
}
