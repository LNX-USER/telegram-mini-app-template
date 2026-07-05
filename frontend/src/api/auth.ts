import type { AuthResponse } from '@/types';

const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api/users'
).replace(/\/$/, '');

export async function authenticateWithTelegram(
  initData: string,
): Promise<AuthResponse> {
  const response = await fetch(`${API_BASE_URL}/auth/`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ initData }),
  });

  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || `Auth request failed with ${response.status}`);
  }

  return response.json() as Promise<AuthResponse>;
}
