import { useEffect, useState } from 'react';

import { Button } from '@components/Button/Button';
import { useMessages } from '@i18n/messages';
import { watchHomeScreen, webApp } from '@telegram/webApp';

/** An icon of the app among the other apps of the phone. */
export function HomeScreen() {
  const { profile } = useMessages();
  const [canAdd, setCanAdd] = useState(false);
  useEffect(() => watchHomeScreen(setCanAdd), []);
  if (!canAdd) return null;
  return (
    <Button look="quiet" onClick={() => webApp.addToHomeScreen()}>
      {profile.homeScreen}
    </Button>
  );
}
