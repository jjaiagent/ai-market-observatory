import { useEffect, useState } from 'react'
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, Legend, ResponsiveContainer
} from 'recharts'
import { getPortfolioComparison, PortfolioSummary } from '../api/client'

const PORTFOLIO_COLORS: Record<string, string> = {
  retail_ai: '#60a5fa',
  institutional_ai: '#34d399',
  spy: '#f59e0b',
  random: '#9ca3af',
  momentum: '#f472b6',
}

const LABELS: Record<string, string> = {
  retail_ai: 'Retail AI',
  institutional_ai: 'Institutional AI',
  spy: 'S&P 500 (SPY)',
  random: 'Random',
  momentum: 'Momentum',
}

function buildChartData(portfolios: PortfolioSummary[]) {
  const dateMap: Record<string, Record<string, number>> = {}
  for (const p of portfolios) {
    for (const snap of p.snapshots) {
      if (!dateMap[snap.date]) dateMap[snap.date] = {}
      const pct = ((snap.total_value - 100_000) / 100_000) * 100
      dateMap[snap.date][p.name] = Math.round(pct * 100) / 100
    }
  }
  return Object.entries(dateMap)
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([date, values]) => ({ date, ...values }))
}

export function PortfolioRacePage() {
  const [portfolios, setPortfolios] = useState<PortfolioSummary[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    getPortfolioComparison().then(r => {
      setPortfolios(r.data.portfolios)
      setLoading(false)
    })
  }, [])

  if (loading) return <div className="p-8 text-gray-400">Loading portfolio data...</div>

  const chartData = buildChartData(portfolios)

  return (
    <div className="p-6">
      <h1 className="text-2xl font-bold text-white mb-2">Portfolio Race</h1>
      <p className="text-sm text-gray-400 mb-6">Cumulative return % from inception ($100k each)</p>

      {/* Summary cards */}
      <div className="grid grid-cols-5 gap-3 mb-8">
        {portfolios.map(p => (
          <div key={p.name} className="bg-gray-900 border border-gray-800 rounded-lg p-4">
            <div className="text-xs text-gray-400 mb-1">{LABELS[p.name] ?? p.name}</div>
            <div className={`text-xl font-bold ${p.pnl_pct >= 0 ? 'text-green-400' : 'text-red-400'}`}>
              {p.pnl_pct >= 0 ? '+' : ''}{p.pnl_pct}%
            </div>
            <div className="text-xs text-gray-500 mt-1">${p.current_value.toLocaleString()}</div>
          </div>
        ))}
      </div>

      {/* Line chart */}
      {chartData.length === 0 ? (
        <div className="text-gray-500 text-center py-20">
          No portfolio history yet. Run the daily pipeline to accumulate data.
        </div>
      ) : (
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <ResponsiveContainer width="100%" height={400}>
            <LineChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="date" tick={{ fill: '#9ca3af', fontSize: 11 }} />
              <YAxis
                tickFormatter={(v) => `${v}%`}
                tick={{ fill: '#9ca3af', fontSize: 11 }}
              />
              <Tooltip
                formatter={(value: number) => [`${value}%`]}
                contentStyle={{ backgroundColor: '#111827', border: '1px solid #374151' }}
                labelStyle={{ color: '#e5e7eb' }}
              />
              <Legend />
              {portfolios.map(p => (
                <Line
                  key={p.name}
                  type="monotone"
                  dataKey={p.name}
                  name={LABELS[p.name] ?? p.name}
                  stroke={PORTFOLIO_COLORS[p.name] ?? '#6b7280'}
                  dot={false}
                  strokeWidth={2}
                />
              ))}
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  )
}
