import { Activity, Wifi, WifiOff } from 'lucide-react'

interface Props {
  connected: boolean
  registerCount: number
  anomalyCount: number
}

export function StatusBar({ connected, registerCount, anomalyCount }: Props) {
  return (
    <header style={{
      display: 'flex',
      alignItems: 'center',
      gap: '1.5rem',
      padding: '0 1.5rem',
      height: '52px',
      background: '#0c0c1a',
      borderBottom: '1px solid rgba(255,255,255,0.07)',
      fontFamily: "'JetBrains Mono', 'Fira Mono', monospace",
      fontSize: '0.78rem',
      flexShrink: 0,
    }}>
      <span style={{ color: '#22d3ee', fontWeight: 700, letterSpacing: '0.1em', fontSize: '0.9rem' }}>
        ARGUS
      </span>

      <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', color: connected ? '#4ade80' : '#f87171' }}>
        {connected ? <Wifi size={13} /> : <WifiOff size={13} />}
        {connected ? 'connected' : 'reconnecting'}
      </div>

      <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', color: 'rgba(255,255,255,0.4)' }}>
        <Activity size={13} />
        {registerCount} register{registerCount !== 1 ? 's' : ''}
      </div>

      {anomalyCount > 0 && (
        <div style={{
          marginLeft: 'auto',
          padding: '2px 10px',
          borderRadius: '999px',
          background: 'rgba(239,68,68,0.15)',
          border: '1px solid rgba(239,68,68,0.3)',
          color: '#f87171',
          fontSize: '0.72rem',
        }}>
          {anomalyCount} anomal{anomalyCount !== 1 ? 'ies' : 'y'}
        </div>
      )}
    </header>
  )
}
