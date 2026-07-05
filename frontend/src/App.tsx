import AppLayout from '@/layouts/AppLayout';
import MainPage from '@/pages/MainPage/MainPage';
import { AuthGate, TelegramProvider } from '@/providers';

export default function App() {
  return (
    <TelegramProvider>
      <AuthGate>
        <AppLayout>
          <MainPage />
        </AppLayout>
      </AuthGate>
    </TelegramProvider>
  );
}
