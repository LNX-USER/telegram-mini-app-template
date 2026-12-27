import { useState } from 'react';

import { DailyChest } from './DailyChest';

/** A new key gives the next day a closed chest and a clean state. */
export function Home() {
  const [day, setDay] = useState(0);
  return <DailyChest key={day} onNextDay={() => setDay(day + 1)} />;
}
