import styles from './EventLog.module.css';
import type { LogLine } from './useLog';

export const EventLog = ({ lines }: { lines: LogLine[] }) => (
  <section className={styles.log}>
    <h2>Live log</h2>
    <p>What the app asks Telegram and the backend.</p>
    <ol>
      {lines.map(({ id, to, text }) => (
        <li key={id}>
          <span>{to}</span>
          <code>{text}</code>
        </li>
      ))}
    </ol>
  </section>
);
