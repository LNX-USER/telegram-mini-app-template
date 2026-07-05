import type { PropsWithChildren } from 'react';

export default function AppLayout({ children }: PropsWithChildren) {
  return <main className="app-shell">{children}</main>;
}
