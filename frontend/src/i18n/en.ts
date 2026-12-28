const plural = new Intl.PluralRules('en');
const coins = (n: number): string => (plural.select(n) === 'one' ? 'coin' : 'coins');

export const en = {
  locale: 'en',
  tabs: { home: 'Chest', shop: 'Shop', profile: 'Profile' },
  coins,
  balance: 'Balance',
  home: {
    open: 'Open the chest',
    opening: 'Opening',
    won: (n: number) => `${n} ${coins(n)} are yours`,
    nextIn: 'Next chest in',
  },
  shop: {
    title: 'Shop',
    empty: 'Nothing is for sale yet. Add products in the admin panel.',
    owned: 'Yours',
  },
  payment: {
    payStars: (n: number) => `Pay ${n} Stars`,
    payCoins: (n: number) => `Pay ${n} ${coins(n)}`,
    payTon: (price: string) => `Pay ${price} TON`,
    delivery: 'Where to send it',
    deliveryHint: 'Name, address, phone',
    waiting: 'Waiting for the payment',
    paid: 'Done, it is yours',
    pending: 'The payment is on its way. It will show up in your profile.',
    cancelled: 'Payment cancelled. Nothing was charged.',
  },
  profile: {
    invite: 'Invite a friend',
    inviteText: 'Open a free chest with me',
    inviteHint: 'You get coins when they open the app',
    history: 'History',
    noHistory: 'Open the chest and your first coins will show up here.',
    more: 'Show more',
    language: 'Language',
  },
  entries: {
    purchase: 'Bought coins',
    spend: 'Purchase',
    refund: 'Refund',
    daily: 'Daily chest',
    referral: 'Friend joined',
    adjustment: 'From support',
  },
  errors: {
    offline: 'No connection. Check the internet and try again.',
    unknown: 'Something broke on our side. Try again in a minute.',
    try_later: 'Payments are not available right now. Try again in a minute.',
    throttled: 'Too many tries. Wait a minute.',
    not_enough_coins: 'Not enough coins. Open the chest or buy a pack.',
    already_owned: 'You already have this.',
    already_claimed: 'Today’s chest is already open.',
    delivery_required: 'Tell us where to send it.',
    method_not_allowed: 'This cannot be paid that way.',
    init_data_expired: 'The app was open for too long. Close it and open again.',
    init_data_invalid:
      'Telegram did not confirm who you are. Close the app and open it again.',
    blocked: 'This account is blocked. Write to support.',
    payment_failed: 'The payment did not go through. Nothing was charged.',
  },
  retry: 'Try again',
  close: 'Close',
  loading: 'Loading',
  outside: {
    title: 'Open this in Telegram',
    text: 'The app works inside the messenger.',
    button: 'Open the bot',
  },
};

export type Messages = typeof en;
