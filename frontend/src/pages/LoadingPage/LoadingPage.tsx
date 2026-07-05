import styles from './LoadingPage.module.css';

export default function LoadingPage() {
  return (
    <main className={styles.page} aria-busy="true" aria-live="polite">
      <div className={styles.spinner} />
      <p>Loading...</p>
    </main>
  );
}
