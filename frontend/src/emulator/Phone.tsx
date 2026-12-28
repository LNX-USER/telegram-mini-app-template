import { InvoiceSheet } from './InvoiceSheet';
import type { Theme } from './host';
import { friendOf, PEOPLE } from './people';
import styles from './Phone.module.css';
import { PhoneSheet } from './PhoneSheet';
import type { Launch } from './useLaunch';
import { usePhone } from './usePhone';
import type { ApiCall } from './watchApi';

interface Props {
  launch: Launch;
  theme: Theme;
  onInvited: () => void;
  onTelegram: (name: string, data: unknown) => void;
  onApi: (call: ApiCall) => void;
}

export function Phone({ launch, theme, onInvited, onTelegram, onApi }: Props) {
  const { guest, url, failed, open } = launch;
  const { frame, state, pressBack, close, closeShare, closeInvoice } = usePhone(
    url,
    theme,
    { onTelegram, onApi },
  );
  const { back, closed, header, invoice, shared } = state;
  const friend = friendOf(guest.person);
  const reopen = () => open({ ...guest });

  function openAsFriend() {
    const startParam = new URL(shared).searchParams.get('startapp') ?? undefined;
    open({ person: friend, language: guest.language, startParam });
    onInvited();
  }

  return (
    <section className={styles.phone} aria-label="Phone">
      <header className={styles.header} style={{ background: header }}>
        {!closed && (
          <button type="button" onClick={back ? pressBack : close}>
            {back ? 'Back' : 'Close'}
          </button>
        )}
        <p>
          Your Mini App
          <span>mini app</span>
        </p>
      </header>

      <div className={styles.screen}>
        {url && !closed && (
          <iframe key={url} ref={frame} src={url} title="Your Mini App" />
        )}
        {failed && (
          <Message
            text="The backend does not answer. Start the project with python dev.py and try again."
            action="Try again"
            onAction={reopen}
          />
        )}
        {closed && (
          <Message text="The app is closed." action="Open it again" onAction={reopen} />
        )}
      </div>

      {invoice && (
        <InvoiceSheet slug={invoice} language={guest.language} onClose={closeInvoice} />
      )}
      {shared && (
        <PhoneSheet title="Send the link to" onClose={closeShare}>
          <p>
            {PEOPLE[friend].name} opens your link. If they are here for the first time,
            you get the coins.
          </p>
          <button type="button" onClick={openAsFriend}>
            Send and open as {PEOPLE[friend].name}
          </button>
        </PhoneSheet>
      )}
    </section>
  );
}

interface MessageProps {
  text: string;
  action: string;
  onAction: () => void;
}

const Message = ({ text, action, onAction }: MessageProps) => (
  <div className={styles.message}>
    <p>{text}</p>
    <button type="button" onClick={onAction}>
      {action}
    </button>
  </div>
);
