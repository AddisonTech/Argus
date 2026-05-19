import { useState } from 'react'
import { ChevronDown, ChevronRight } from 'lucide-react'
import { AnomalyEvent } from '../types'

const SEVERITY_COLOR: Record<string, string> = {
  low: '#94a3b8',
  medium: '#f59e0b',
  high: '#f97316',
  critical: '#ef4444',
}

const SEVERITY_BG: Record<string, string> = {
  low: 'rgba(148,163,184,0.08)',
  medium: 'rgba(245,158,11,0.08)',
  high: 'rgba(249,115,22,0.08)',
  critical: 'rgba(239,68,68,0.1)',
}

interface Props {
  anomaly: AnomalyEvent
}

export function AnomalyCard({ anomaly }: Props) {
  const [expanded, setExpanded] = useState(false)
  const color = SEVERITY_COLOR[anomaly.severity] ?? '#94a3b8'
  const bg = SEVERITY_BG[anomaly.severity] ?? 'rgba(255,255,255,0.04)'

  const time = new Date(anomaly.timestamp).toLocaleTimeString([], {
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  })

  return (
    <div style={{
      background: bg,
      border: `1px solid ${color}33`,
      borderRadius: '8px',
      overflow: 'hidden',
      fontFamily: "'JetBrains Mono', monospace",
    }}>
      <button
        onClick={() => setExpanded((v) => !v)}
        style={{
          all: 'unset',
          cursor: 'pointer',
          display: 'flex',
          alignItems: 'center',
          gap: '0.6rem',
          width: '100%',
          padding: '0.65rem 0.85rem',
          boxSizing: 'border-box',
        }}
      >
        {expanded ? <ChevronDown size={13} color={color} /> : <ChevronRight size={13} color={color} />}

        <span style={{
          fontSize: '0.65rem',
          textTransform: 'uppercase',
          letterSpacing: '0.1em',
          color,
          fontWeight: 700,
          minWidth: '52px',
        }}>
          {anomaly.severity}
        </span>

        <span style={{ fontSize: '0.78rem', color: '#f1f5f9', flex: 1 }}>
          {anomaly.name}
        </span>

        <span style={{ fontSize: '0.72rem', color: '#22d3ee', marginLeft: '0.5rem' }}>
          {anomaly.value.toLocaleString(undefined, { maximumFractionDigits: 1 })}
        </span>

        <span style={{ fontSize: '0.68rem', color: 'rgba(255,255,255,0.25)', marginLeft: '0.75rem' }}>
          {time}
        </span>
      </button>

      {expanded && (
        <div style={{ padding: '0 0.85rem 0.85rem', borderTop: '1px solid rgba(255,255,255,0.05)' }}>
          <div style={{ display: 'flex', gap: '1.5rem', marginBottom: '0.75rem', marginTop: '0.65rem', flexWrap: 'wrap' }}>
            <Stat label="method" value={anomaly.method} />
            <Stat label="sigma" value={anomaly.sigma_score.toFixed(2)} />
            <Stat label="cusum" value={anomaly.cusum_score.toFixed(2)} />
            <Stat label="baseline" value={`${anomaly.baseline_mean.toFixed(1)} ± ${anomaly.baseline_stddev.toFixed(1)}`} />
          </div>

          {anomaly.diagnosis && (
            <div style={{ marginBottom: '0.6rem' }}>
              <div style={{ fontSize: '0.62rem', color: 'rgba(255,255,255,0.3)', textTransform: 'uppercase', letterSpacing: '0.08em', marginBottom: '0.3rem' }}>diagnosis</div>
              <div style={{ fontSize: '0.78rem', color: '#e2e8f0', lineHeight: 1.6, fontFamily: 'sans-serif' }}>
                {anomaly.diagnosis}
              </div>
            </div>
          )}

          {anomaly.recommended_action && (
            <div>
              <div style={{ fontSize: '0.62rem', color: 'rgba(255,255,255,0.3)', textTransform: 'uppercase', letterSpacing: '0.08em', marginBottom: '0.3rem' }}>action</div>
              <div style={{ fontSize: '0.78rem', color: color, lineHeight: 1.5, fontFamily: 'sans-serif' }}>
                {anomaly.recommended_action}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <div style={{ fontSize: '0.6rem', color: 'rgba(255,255,255,0.25)', textTransform: 'uppercase', letterSpacing: '0.08em' }}>{label}</div>
      <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>{value}</div>
    </div>
  )
}
