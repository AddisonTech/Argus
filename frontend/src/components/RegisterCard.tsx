import { AlertTriangle, CheckCircle } from 'lucide-react'
import { AnomalyEvent, RegisterReading } from '../types'

const SEVERITY_COLOR: Record<string, string> = {
  low: '#94a3b8',
  medium: '#f59e0b',
  high: '#f97316',
  critical: '#ef4444',
}

interface Props {
  register: RegisterReading
  latestAnomaly: AnomalyEvent | undefined
  selected: boolean
  onClick: () => void
}

export function RegisterCard({ register, latestAnomaly, selected, onClick }: Props) {
  const pct = Math.min(
    100,
    Math.max(
      0,
      ((register.value - register.low_limit) / Math.max(register.high_limit - register.low_limit, 1)) * 100,
    ),
  )

  const severity = latestAnomaly?.severity
  const borderColor = severity ? SEVERITY_COLOR[severity] : 'rgba(255,255,255,0.08)'

  return (
    <button
      onClick={onClick}
      style={{
        all: 'unset',
        cursor: 'pointer',
        display: 'flex',
        flexDirection: 'column',
        gap: '0.6rem',
        padding: '1rem',
        background: selected ? 'rgba(34,211,238,0.05)' : '#0c0c1a',
        border: `1px solid ${selected ? 'rgba(34,211,238,0.4)' : borderColor}`,
        borderRadius: '10px',
        transition: 'border-color 0.2s, background 0.2s',
        width: '100%',
        boxSizing: 'border-box',
      }}
    >
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <span style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: '0.7rem', color: 'rgba(255,255,255,0.35)', letterSpacing: '0.04em' }}>
          {register.address}
        </span>
        {severity ? (
          <AlertTriangle size={13} color={SEVERITY_COLOR[severity]} />
        ) : (
          <CheckCircle size={13} color='rgba(74,222,128,0.6)' />
        )}
      </div>

      <div>
        <div style={{ fontSize: '0.8rem', color: '#f1f5f9', fontWeight: 600, marginBottom: '0.15rem' }}>
          {register.name || `Register ${register.address}`}
        </div>
        <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: '1.25rem', color: severity ? SEVERITY_COLOR[severity] : '#22d3ee', fontWeight: 700 }}>
          {register.value.toLocaleString(undefined, { maximumFractionDigits: 1 })}
          {register.unit && (
            <span style={{ fontSize: '0.75rem', color: 'rgba(255,255,255,0.35)', marginLeft: '0.25rem', fontWeight: 400 }}>
              {register.unit}
            </span>
          )}
        </div>
      </div>

      {/* Range bar */}
      <div style={{ height: '3px', borderRadius: '2px', background: 'rgba(255,255,255,0.08)' }}>
        <div style={{
          height: '100%',
          width: `${pct}%`,
          borderRadius: '2px',
          background: severity ? SEVERITY_COLOR[severity] : '#22d3ee',
          transition: 'width 0.4s ease',
        }} />
      </div>

      {severity && (
        <div style={{
          fontSize: '0.65rem',
          color: SEVERITY_COLOR[severity],
          fontFamily: "'JetBrains Mono', monospace",
          textTransform: 'uppercase',
          letterSpacing: '0.08em',
        }}>
          {severity} -- {latestAnomaly?.method}
        </div>
      )}
    </button>
  )
}
