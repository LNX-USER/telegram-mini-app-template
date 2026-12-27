import { Link } from 'react-router';

import type { Product } from '@api/types';
import { Board } from '@components/Board/Board';
import { haptic } from '@telegram/webApp';

import { PriceTag } from './PriceTag';
import styles from './Shelf.module.css';

export const Shelf = ({ products }: { products: Product[] }) => (
  <section className={styles.shelf}>
    <Board />
    <ul className={styles.products}>
      {products.map((product) => (
        <li key={product.slug}>
          <Link
            to={`/shop/${product.slug}`}
            className={styles.product}
            onClick={haptic.tap}
          >
            <img src={product.image} alt="" />
            <PriceTag product={product} />
            <span className={styles.title}>{product.title}</span>
          </Link>
        </li>
      ))}
    </ul>
  </section>
);
