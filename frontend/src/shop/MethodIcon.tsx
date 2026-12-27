import type { Method } from '@api/types';
import { Coin } from '@components/Coin/Coin';
import { Icon } from '@components/Icon/Icon';

export const MethodIcon = ({ method }: { method: Method }) =>
  method === 'coins' ? <Coin /> : <Icon name={method} />;
