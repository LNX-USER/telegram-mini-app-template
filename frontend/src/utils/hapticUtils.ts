type ImpactStyle = 'light' | 'medium' | 'heavy' | 'rigid' | 'soft';
type NotificationType = 'error' | 'success' | 'warning';

export type HapticPayload =
  | {
      type: 'impact';
      impact_style?: ImpactStyle;
    }
  | {
      type: 'notification';
      notification_type?: NotificationType;
    }
  | {
      type: 'selection_change';
    };

export const triggerHaptic = (
  payload: HapticPayload = { type: 'impact' },
): void => {
  try {
    const webapp = window.Telegram?.WebApp;
    const hf = webapp?.HapticFeedback;

    if (hf) {
      switch (payload.type) {
        case 'impact':
          hf.impactOccurred?.(payload.impact_style ?? 'medium');
          return;

        case 'notification':
          hf.notificationOccurred?.(payload.notification_type ?? 'success');
          return;

        case 'selection_change':
          hf.selectionChanged?.();
          return;
      }
    }

    if (window.TelegramWebviewProxy?.postEvent) {
      window.TelegramWebviewProxy.postEvent(
        'web_app_trigger_haptic_feedback',
        payload,
      );
      return;
    }

    navigator.vibrate?.(12);
  } catch {
    // Haptics are optional and should never break the app flow.
  }
};
