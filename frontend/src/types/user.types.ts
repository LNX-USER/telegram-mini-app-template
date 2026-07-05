export interface User {
  telegram_id: number;
  username: string;
  avatar?: string;
  wallet?: string | null;
  balance?: string;
  referral_code?: string;
}

export interface AuthResponse {
  access_token: string;
  refresh_token: string;
  user: User;
}
