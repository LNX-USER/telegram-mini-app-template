import { MotionConfig } from 'motion/react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router';

import { Layout } from '@components/Layout/Layout';
import { Home } from '@screens/Home/Home';
import { Profile } from '@screens/Profile/Profile';
import { Shop } from '@screens/Shop/Shop';
import { SessionProvider } from '@session/SessionProvider';
import { useTelegramTheme } from '@telegram/hooks';

export function App() {
  useTelegramTheme();
  return (
    <MotionConfig reducedMotion="user">
      <SessionProvider>
        <BrowserRouter>
          <Routes>
            <Route element={<Layout />}>
              <Route index element={<Home />} />
              <Route path="shop/:slug?" element={<Shop />} />
              <Route path="profile" element={<Profile />} />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Route>
          </Routes>
        </BrowserRouter>
      </SessionProvider>
    </MotionConfig>
  );
}
