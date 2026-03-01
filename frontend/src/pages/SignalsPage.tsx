import { useEffect, useState } from 'react'
import { getLatestSignals, triggerRun, SignalEntry } from '../api/client'
import { SignalBadge } from '../components/SignalBadge'
import { ConfidenceBar } from '../components/ConfidenceBar'

export function SignalsPage() {
  const [signals, setSignals] = useState<SignalEntry[]>([])
  const [runDate, setRunDate] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [triggering, setTriggering] = useState(false)

  useEffect(() => {
    getLatestSignals().then(r => {
      setSignals(r.data.signals)
      setRunDate(r.data.run_date)
      setLoading(false)
    })
  }, [])

  const handleTrigger = async () => {
    setTriggering(true)
    await triggerRun()
    setTimeout(() => setTriggering(false), 3000)
  }

  if (loading) return <div className="p-8 text-gray-400">Loading signals...</div>

  return (
    <div className="p-6">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-white">Today's Signals</h1>
          {runDate && <p className="text-sm text-gray-400 mt-1">Last run: {runDate}</p>}
        </div>
        <button
          onClick={handleTrigger}
          disabled={triggering}
          className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 rounded text-sm font-medium transition"
        >
          {triggering ? 'Triggering...' : 'Run Analysis Now'}
        </button>
      </div>

      {signals.length === 0 ? (
        <div className="text-gray-500 text-center py-20">
          No analysis data yet. Click "Run Analysis Now" to start.
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-gray-400 border-b border-gray-800">
                <th className="text-left py-3 pr-4">Ticker</th>
                <th className="text-left py-3 pr-4">Retail AI</th>
                <th className="text-left py-3 pr-8 w-32">Confidence</th>
                <th className="text-left py-3 pr-4">Institutional AI</th>
                <th className="text-left py-3 pr-8 w-32">Confidence</th>
                <th className="text-left py-3">Status</th>
              </tr>
            </thead>
            <tbody>
              {signals.map(s => (
                <tr key={s.ticker} className="border-b border-gray-800/50 hover:bg-gray-900 group">
                  <td className="py-3 pr-4 font-bold text-white">{s.ticker}</td>
                  <td className="py-3 pr-4">
                    <div className="flex flex-col gap-1">
                      <SignalBadge signal={s.retail.signal} />
                      <span className="text-xs text-gray-500 max-w-xs truncate">{s.retail.reasoning}</span>
                    </div>
                  </td>
                  <td className="py-3 pr-8">
                    <ConfidenceBar value={s.retail.confidence} />
                  </td>
                  <td className="py-3 pr-4">
                    <div className="flex flex-col gap-1">
                      <SignalBadge signal={s.institutional.signal} />
                      <span className="text-xs text-gray-500 max-w-xs truncate">{s.institutional.reasoning}</span>
                    </div>
                  </td>
                  <td className="py-3 pr-8">
                    <ConfidenceBar value={s.institutional.confidence} />
                  </td>
                  <td className="py-3">
                    {s.divergent ? (
                      <span className="px-2 py-0.5 rounded bg-diverge/20 text-diverge text-xs font-bold border border-diverge/30">
                        DIVERGENCE
                      </span>
                    ) : (
                      <span className="text-xs text-gray-600">—</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
