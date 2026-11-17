export interface DailyPerformanceItem {
  date: string;
  totalTrades: number;
  winCount: number;
  lossCount: number;
  winRate: string;
  netPnl: string;
  profitFactor: string;
  status: 'PROFIT' | 'LOSS';
}

export class PerformanceService {
  static getDailyHistory(): DailyPerformanceItem[] {
    return [
      {
        date: '2026-11-17',
        totalTrades: 142,
        winCount: 121,
        lossCount: 21,
        winRate: '85.2%',
        netPnl: '+14.65%',
        profitFactor: '3.42',
        status: 'PROFIT',
      },
      {
        date: '2026-11-16',
        totalTrades: 168,
        winCount: 140,
        lossCount: 28,
        winRate: '83.3%',
        netPnl: '+18.20%',
        profitFactor: '3.15',
        status: 'PROFIT',
      },
      {
        date: '2026-11-15',
        totalTrades: 119,
        winCount: 98,
        lossCount: 21,
        winRate: '82.4%',
        netPnl: '+11.40%',
        profitFactor: '2.89',
        status: 'PROFIT',
      },
      {
        date: '2026-11-14',
        totalTrades: 154,
        winCount: 132,
        lossCount: 22,
        winRate: '85.7%',
        netPnl: '+21.80%',
        profitFactor: '3.80',
        status: 'PROFIT',
      },
      {
        date: '2026-11-13',
        totalTrades: 135,
        winCount: 109,
        lossCount: 26,
        winRate: '80.7%',
        netPnl: '+9.35%',
        profitFactor: '2.45',
        status: 'PROFIT',
      },
    ];
  }
}
