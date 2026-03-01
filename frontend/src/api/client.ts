import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

export interface SignalEntry {
  ticker: string
  retail: { signal: string; confidence: number; reasoning: string }
  institutional: { signal: string; confidence: number; reasoning: string; key_risks: string | null }
  divergent: boolean
}

export interface PortfolioSummary {
  name: string
  cash_balance: number
  current_value: number
  pnl_pct: number
  snapshots: { date: string; total_value: number }[]
}

export interface DivergenceEntry {
  date: string
  ticker: string
  retail_signal: string
  retail_confidence: number
  institutional_signal: string
  institutional_confidence: number
  institutional_reasoning: string
}

export const getLatestSignals = () =>
  api.get<{ signals: SignalEntry[]; run_date: string | null }>('/signals/latest')

export const getPortfolioComparison = () =>
  api.get<{ portfolios: PortfolioSummary[] }>('/portfolio/comparison')

export const getDivergences = () =>
  api.get<{ divergences: DivergenceEntry[] }>('/divergence')

export const getSignalHistory = (ticker?: string) =>
  api.get('/signals/history', { params: ticker ? { ticker } : {} })

export const triggerRun = () => api.post('/run/trigger')
