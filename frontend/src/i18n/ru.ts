import type { Messages } from './en';

const plural = new Intl.PluralRules('ru');
const forms: Record<string, string> = { one: 'монета', few: 'монеты', many: 'монет' };
const coins = (n: number) => forms[plural.select(n)] ?? 'монеты';

export const ru: Messages = {
  locale: 'ru',
  tabs: { home: 'Сундук', shop: 'Магазин', profile: 'Профиль' },
  coins,
  balance: 'Баланс',
  home: {
    open: 'Открыть сундук',
    opening: 'Открываем',
    won: (n) => `${n} ${coins(n)} твои`,
    nextIn: 'Новый сундук через',
  },
  shop: {
    title: 'Магазин',
    empty: 'Пока ничего не продаётся. Добавь товары в админке.',
    owned: 'Твоё',
  },
  payment: {
    payStars: (n) => `Оплатить ${n} Stars`,
    payCoins: (n) => `Отдать ${n} ${coins(n)}`,
    payTon: (price) => `Оплатить ${price} TON`,
    delivery: 'Куда отправить',
    deliveryHint: 'Имя, адрес, телефон',
    waiting: 'Ждём оплату',
    paid: 'Готово, это твоё',
    pending: 'Платёж в пути. Он появится в профиле.',
    cancelled: 'Оплата отменена. Деньги не списаны.',
  },
  profile: {
    invite: 'Позвать друга',
    inviteText: 'Открой со мной бесплатный сундук',
    inviteHint: 'Получишь монеты, когда друг откроет приложение',
    history: 'История',
    noHistory: 'Открой сундук, и здесь появятся первые монеты.',
    more: 'Показать ещё',
    language: 'Язык',
  },
  entries: {
    purchase: 'Покупка монет',
    spend: 'Покупка',
    refund: 'Возврат',
    daily: 'Сундук дня',
    referral: 'Друг пришёл',
    adjustment: 'От поддержки',
  },
  errors: {
    offline: 'Нет связи. Проверь интернет и попробуй ещё раз.',
    unknown: 'У нас что-то сломалось. Попробуй через минуту.',
    try_later: 'Оплата сейчас недоступна. Попробуй через минуту.',
    throttled: 'Слишком много попыток. Подожди минуту.',
    not_enough_coins: 'Не хватает монет. Открой сундук или купи набор.',
    already_owned: 'У тебя это уже есть.',
    already_claimed: 'Сегодняшний сундук уже открыт.',
    delivery_required: 'Напиши, куда отправить.',
    method_not_allowed: 'Так это оплатить нельзя.',
    init_data_expired: 'Приложение открыто слишком долго. Закрой его и открой снова.',
    init_data_invalid:
      'Telegram не подтвердил, кто ты. Закрой приложение и открой снова.',
    blocked: 'Аккаунт заблокирован. Напиши в поддержку.',
    payment_failed: 'Оплата не прошла. Деньги не списаны.',
  },
  retry: 'Попробовать ещё раз',
  close: 'Закрыть',
  loading: 'Загружаем',
  outside: {
    title: 'Открой в Telegram',
    text: 'Приложение работает внутри мессенджера.',
    button: 'Открыть бота',
  },
};
