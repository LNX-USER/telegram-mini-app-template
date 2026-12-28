import { useCart } from '@cart/useCart';
import { Button } from '@components/Button/Button';
import { useBack } from '@components/Layout/useBack';
import { Poster } from '@components/Poster/Poster';
import { useMessages } from '@i18n/messages';
import { useFrame } from '@telegram/hooks';

import { CheckoutForm } from './CheckoutForm';

export function Checkout() {
  const { lines, total } = useCart();
  return lines.length > 0 ? <CheckoutForm lines={lines} total={total} /> : <Empty />;
}

function Empty() {
  const { cart } = useMessages();
  const back = useBack();
  useFrame('field', 'field');
  return (
    <Poster title={cart.empty} text={cart.emptyText} art="empty">
      <Button onClick={back}>{cart.openMenu}</Button>
    </Poster>
  );
}
