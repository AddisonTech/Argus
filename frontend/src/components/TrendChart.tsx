import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { HistoryPoint, RegisterReading } from '../types'

interface Props {
  register: RegisterReading
  history: HistoryPoint[]
}

function shortTime(ts: string) {
  return new Date(ts).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })
}

function controlLimits(history: HistoryPoint[]) {
  if (history.length < 3) return { mean: null, upper: null, lower: null }
  const vals = history.map((h) => h.value)
  const mean = vals.reduce((a, b) => a + b, 0) / vals.length
  const variance = vals.reduce((a, b) => a + (b - mean) ** 2, 0) / Math.max(vals.length - 1, 1)
  const std = Math.sqrt(variance)
  return { mean, upper: mean + 3 * std, lower: mean - 3 * std }
}

export function TrendChart({ register, history }: Props) {
  const data = history.map((h) => ({ time: shortTime(h.timestamp), value: h.value }))
  const { mean, upper, lower } = controlLimits(history)
  const domain = [register.low_limit, register.high_limit] as [number, number]

  return (
    <div style={{
      background: '#0c0c1a',
      border: '1px solid rgba(255,255,255,0.07)',
      borderRadius: '10px',
      padding: '1.25rem 1rem 0.75rem',
    }}>
      <div style={{
        fontFamily: "'JetBrains Mono', monospace",
        fontSize: '0.75rem',
        color: 'rgba(255,255,255,0.4)',
        marginBottom: '0.75rem',
        display: 'flex',
        justifyContent: 'space-between',
      }}>
        <span style={{ color: '#f1f5f9', fontWeight: 600 }}>
          {register.name}
          {register.unit && <span style={{ color: 'rgba(255,255,255,0.35)', marginLeft: '0.4rem' }}>{register.unit}</span>}
        </span>
        <span>{history.length} readings</span>
      </div>

      <ResponsiveContainer width="100%" height={220}>
        <LineChart data={data} margin={{ top: 4, right: 8, bottom: 0, left: -10 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
          <XAxis
            dataKey="time"
            tick={{ fill: 'rgba(255,255,255,0.25)', fontSize: 10, fontFamily: 'monospace' }}
            tickLine={false}
            interval="preserveStartEnd"
          />
          <YAxis
            domain={domain}
            tick={{ fill: 'rgba(255,255,255,0.25)', fontSize: 10, fontFamily: 'monospace' }}
            tickLine={false}
            axisLine={false}
            width={45}
          />
          <Tooltip
            contentStyle={{ background: '#0c0c1a', border: '1px solid rgba(255,255,255,0.12)', borderRadius: 6, fontFamily: 'monospace', fontSize: 12 }}
            labelStyle={{ color: 'rgba(255,255,255,0.5)' }}
            itemStyle={{ color: '#22d3ee' }}
          />

          {/* Hard limits */}
          <ReferenceLine y={register.high_limit} stroke="rgba(239,68,68,0.4)" strokeDasharray="4 4" label={{ value: 'high', fill: 'rgba(239,68,68,0.5)', fontSize: 10 }} />
          <ReferenceLine y={register.low_limit} stroke="rgba(239,68,68,0.4)" strokeDasharray="4 4" label={{ value: 'low', fill: 'rgba(239,68,68,0.5)', fontSize: 10 }} />

          {/* Control limits */}
          {upper !== null && <ReferenceLine y={upper} stroke="rgba(245,158,11,0.5)" strokeDasharray="2 4" />}
          {lower !== null && <ReferenceLine y={lower} stroke="rgba(245,158,11,0.5)" strokeDasharray="2 4" />}
          {mean !== null && <ReferenceLine y={mean} stroke="rgba(255,255,255,0.15)" strokeDasharray="6 3" />}

          <Line
            type="monotone"
            dataKey="value"
            stroke="#22d3ee"
            strokeWidth={1.5}
            dot={false}
            activeDot={{ r: 4, fill: '#22d3ee' }}
            isAnimationActive={false}
          />
        </LineChart>
      </ResponsiveContainer>

      <div style={{ display: 'flex', gap: '1.25rem', marginTop: '0.5rem', fontFamily: 'monospace', fontSize: '0.68rem', color: 'rgba(255,255,255,0.3)' }}>
        <span style={{ color: 'rgba(245,158,11,0.7)' }}>-- 3σ control limits</span>
        <span style={{ color: 'rgba(239,68,68,0.6)' }}>-- hard limits</span>
        <span style={{ color: 'rgba(255,255,255,0.2)' }}>-- baseline mean</span>
      </div>
    </div>
  )
}
