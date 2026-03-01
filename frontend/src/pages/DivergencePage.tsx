import { useEffect, useState } from 'react'
import { getDivergences, DivergenceEntry } from '../api/client'
import { SignalBadge } from '../components/SignalBadge'

export function DivergencePage() {
  const [divergences, setDivergences] = useState<DivergenceEntry[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    getDivergences().then(r => {
      setDivergences(r.data.divergences)
      setLoading(false)
    })
  }, [])

  if (loading) return <div className="p-8 text-gray-400">Loading divergence data...</div>

  return (
    <div className="p-6">
      <h1 className="text-2xl font-bold text-white mb-2">Divergence Log</h1>
      <p className="text-sm text-gray-400 mb-2">
        Events where Retail AI and Institutional AI disagreed.
        <span className="text-purple-400 ml-2">
          {divergences.length} divergence{divergences.length !== 1 ? 's' : ''} recorded.
        </span>
      </p>

      <div className="bg-gray-900/50 border border-gray-800 rounded-lg p-3 mb-6 text-sm text-gray-400">
        <strong className="text-gray-200">Hypothesis:</strong> When divergence is high, does institutional AI outperform?
        This log accumulates evidence over time.
      </div>

      {divergences.length === 0 ? (
        <div className="text-gray-500 text-center py-20">
          No divergences recorded yet. Divergences appear after multiple daily runs.
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-gray-400 border-b border-gray-800">
                <th className="text-left py-3 pr-4">Date</th>
                <th className="text-left py-3 pr-4">Ticker</th>
                <th className="text-left py-3 pr-4">Retail Says</th>
                <th className="text-left py-3 pr-4">Institutional Says</th>
                <th className="text-left py-3">Institutional Reasoning</th>
              </tr>
            </thead>
            <tbody>
              {divergences.map((d, i) => (
                <tr key={i} className="border-b border-gray-800/50 hover:bg-gray-900">
                  <td className="py-3 pr-4 text-gray-400 whitespace-nowrap">{d.date}</td>
                  <td className="py-3 pr-4 font-bold text-white">{d.ticker}</td>
                  <td className="py-3 pr-4">
                    <SignalBadge signal={d.retail_signal} />
                    <span className="text-xs text-gray-500 ml-1">{d.retail_confidence}%</span>
                  </td>
                  <td className="py-3 pr-4">
                    <SignalBadge signal={d.institutional_signal} />
                    <span className="text-xs text-gray-500 ml-1">{d.institutional_confidence}%</span>
                  </td>
                  <td className="py-3 text-gray-400 text-xs max-w-sm">{d.institutional_reasoning}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
