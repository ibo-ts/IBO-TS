export interface UserProfile {
  id: string;
  email?: string;
  phone?: string;
  role: 'user' | 'admin';
  subscription_status: 'free' | 'pro' | 'vip';
  created_at: string;
}

export interface SignalItem {
  id: string;
  symbol: string;
  exchange: string;
  action: 'BUY' | 'SELL';
  entry_price: number;
  take_profit: number[];
  stop_loss: number;
  timeframe: string;
  confidence: number;
  timestamp: string;
  status: 'ACTIVE' | 'CLOSED' | 'CANCELLED';
}
