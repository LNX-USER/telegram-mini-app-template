import { Icon } from '@components/Icon/Icon';

import styles from './Checklist.module.css';
import { type TaskId, TASKS } from './tasks';

export const Checklist = ({ done }: { done: ReadonlySet<TaskId> }) => (
  <section>
    <h1>Try everything</h1>
    <p className={styles.lead}>
      This is your Mini App in a pretend Telegram. No bot, no phone, no real money. Each
      line names the file to open next.
    </p>
    <ul>
      {(Object.keys(TASKS) as TaskId[]).map((id) => (
        <li key={id} className={`${styles.task} ${done.has(id) ? styles.done : ''}`}>
          <span
            className={styles.box}
            role="img"
            aria-label={done.has(id) ? 'Done' : 'Not done yet'}
          >
            {done.has(id) && <Icon name="check" />}
          </span>
          <div>
            <p>{TASKS[id].title}</p>
            <code>{TASKS[id].file}</code>
            {id === 'refund' && (
              <p className={styles.hint}>
                <a href="/admin/shop/order/" target="_blank" rel="noopener">
                  Open the admin
                </a>
                , login 1, password admin
              </p>
            )}
          </div>
        </li>
      ))}
    </ul>
  </section>
);
