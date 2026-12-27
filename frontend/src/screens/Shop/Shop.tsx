import { AnimatePresence } from 'motion/react';
import { useNavigate, useParams } from 'react-router';

import type { Product } from '@api/types';
import { useResource } from '@api/useResource';
import { Notice } from '@components/Notice/Notice';
import { useMessages } from '@i18n/messages';

import { ProductSheet } from './ProductSheet';
import { Shelf } from './Shelf';
import styles from './Shop.module.css';

const PER_SHELF = 2;
const EMPTY_SHELVES: Product[][] = [[], []];

export function Shop() {
  const t = useMessages();
  const navigate = useNavigate();
  const { slug } = useParams();
  const { data: products, error, reload } = useResource<Product[]>('products/');
  const chosen = products?.find((product) => product.slug === slug);

  if (error && !products) return <Notice error={error} onRetry={() => void reload()} />;
  return (
    <div className={styles.shop} aria-busy={!products}>
      <h1>{t.shop.title}</h1>
      {products?.length === 0 && <p>{t.shop.empty}</p>}
      {(products?.length ? shelves(products) : EMPTY_SHELVES).map((row, i) => (
        <Shelf key={i} products={row} />
      ))}
      <AnimatePresence>
        {chosen && (
          <ProductSheet
            key={chosen.slug}
            product={chosen}
            onPaid={reload}
            onClose={() => void navigate('/shop')}
          />
        )}
      </AnimatePresence>
    </div>
  );
}

function shelves(products: Product[]): Product[][] {
  const count = Math.ceil(products.length / PER_SHELF);
  return Array.from({ length: count }, (_, i) =>
    products.slice(i * PER_SHELF, (i + 1) * PER_SHELF),
  );
}
