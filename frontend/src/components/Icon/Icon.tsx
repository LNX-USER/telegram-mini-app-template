import styles from './Icon.module.css';

const PATHS = {
  chest:
    'M3 11a6 6 0 0 1 6-6h6a6 6 0 0 1 6 6v1h-6v-1.5H9V12H3v-1Zm0 3h6v2h6v-2h6v4a1.5 1.5 0 0 1-1.5 1.5h-15A1.5 1.5 0 0 1 3 18v-4Zm8-2h2v2.5h-2V12Z',
  shop: 'M12.6 3H19a2 2 0 0 1 2 2v6.4a2 2 0 0 1-.6 1.4l-7.8 7.8a2 2 0 0 1-2.8 0l-6.4-6.4a2 2 0 0 1 0-2.8l7.8-7.8a2 2 0 0 1 1.4-.6ZM16.5 9a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3Z',
  profile:
    'M12 12a4.5 4.5 0 1 0 0-9 4.5 4.5 0 0 0 0 9Zm0 2c-5 0-8.5 2.6-8.5 5.500A1.500 1.500 0 0 0 5 21h14a1.500 1.500 0 0 0 1.500-1.500C20.500 16.600 17 14 12 14Z',
  stars:
    'M12 2.500l2.800 6 6.500.8-4.800 4.500 1.300 6.500L12 17.100l-5.800 3.200 1.300-6.500L2.700 9.300l6.500-.8 2.800-6Z',
  ton: 'M5 4h14a2 2 0 0 1 1.700 3L13 20.300a1.200 1.200 0 0 1-2 0L3.300 7A2 2 0 0 1 5 4Zm.8 2.500 5 8.700V6.500h-5Zm7.400 0v8.700l5-8.700h-5Z',
  check:
    'M9.500 18.500 3.500 12.500l2.100-2.100 3.900 3.900 8.900-8.900 2.100 2.100-11 11Z',
};

export type IconName = keyof typeof PATHS;

export const Icon = ({ name }: { name: IconName }) => (
  <svg className={styles.icon} viewBox="0 0 24 24" aria-hidden="true">
    <path d={PATHS[name]} fillRule="evenodd" />
  </svg>
);
