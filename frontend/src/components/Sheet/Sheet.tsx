import { motion, useDragControls } from 'motion/react';
import { type ReactNode, useEffect, useRef } from 'react';
import { createPortal } from 'react-dom';

import styles from './Sheet.module.css';

interface Props {
  label: string;
  onClose: () => void;
  children: ReactNode;
}

const SPRING = { type: 'spring', stiffness: 420, damping: 38 } as const;

/**
 * Slides up over the app. Render it inside AnimatePresence.
 *
 * Not a <dialog>: a modal one makes the rest of the page dead, and the wallet
 * window of TON Connect must open above the sheet.
 */
export function Sheet({ label, onClose, children }: Props) {
  const panel = useRef<HTMLDivElement>(null);
  const drag = useDragControls();

  useEffect(() => {
    const app = document.getElementById('root')!;
    const before = document.activeElement;
    app.inert = true;
    panel.current?.focus({ preventScroll: true });
    return () => {
      app.inert = false;
      if (before instanceof HTMLElement) before.focus({ preventScroll: true });
    };
  }, []);

  return createPortal(
    <div className={styles.layer}>
      <motion.div
        className={styles.scrim}
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        onClick={onClose}
      />
      <motion.div
        ref={panel}
        className={styles.panel}
        role="dialog"
        aria-modal="true"
        aria-label={label}
        tabIndex={-1}
        initial={{ y: '100%' }}
        animate={{ y: 0 }}
        exit={{ y: '100%' }}
        transition={SPRING}
        drag="y"
        dragControls={drag}
        dragListener={false}
        dragConstraints={{ top: 0, bottom: 0 }}
        dragElastic={{ top: 0, bottom: 1 }}
        onDragEnd={(_, { offset, velocity }) => {
          if (offset.y > 120 || velocity.y > 500) onClose();
        }}
        onKeyDown={(event) => event.key === 'Escape' && onClose()}
      >
        <div className={styles.grip} onPointerDown={(event) => drag.start(event)} />
        {children}
      </motion.div>
    </div>,
    document.body,
  );
}
