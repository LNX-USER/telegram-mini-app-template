export interface User {
  telegram_id: number;
  username: string;
  first_name: string;
  avatar: string;
  balance: number;
  referral_code: string;
}

export interface AppConfig {
  /** True on a developer machine without a bot token. */
  emulator: boolean;
  bot_username: string;
}

export type Method = 'stars' | 'coins' | 'ton';

export interface Product {
  slug: string;
  kind: 'coins' | 'item' | 'physical';
  title: string;
  text: string;
  image: string;
  coins: number;
  price_stars: number | null;
  price_coins: number | null;
  /** A decimal string, so no digit is lost. */
  price_ton: string | null;
  owned: boolean;
}

export interface Order {
  code: string;
  method: Method;
  status: 'pending' | 'paid' | 'refunding' | 'refunded';
  price: number;
  coins: number;
}

export interface Transfer {
  address: string;
  network: 'mainnet' | 'testnet';
  amount: string;
  payload: string;
}

export interface Checkout {
  order: Order;
  invoice_link?: string;
  transfer?: Transfer;
}

export type Rarity = 'common' | 'rare' | 'epic' | 'legendary';

export interface Chest {
  available: boolean;
  next_at: string;
}

export interface Prize {
  coins: number;
  rarity: Rarity;
  balance: number;
  next_at: string;
}

export interface Entry {
  id: number;
  kind: 'purchase' | 'spend' | 'refund' | 'daily' | 'referral' | 'adjustment';
  amount: number;
  balance_after: number;
  created_at: string;
}

export interface Page<T> {
  next: string | null;
  results: T[];
}
