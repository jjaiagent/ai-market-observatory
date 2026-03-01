interface Props {
  signal: string
}

const COLORS: Record<string, string> = {
  BUY: 'bg-buy text-white',
  SELL: 'bg-sell text-white',
  HOLD: 'bg-hold text-gray-900',
}

export function SignalBadge({ signal }: Props) {
  return (
    <span className={`px-2 py-0.5 rounded text-xs font-bold ${COLORS[signal] ?? 'bg-gray-700'}`}>
      {signal}
    </span>
  )
}
