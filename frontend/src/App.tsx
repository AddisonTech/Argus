import { useState } from 'react'
import { useArgus } from './hooks/useArgus'
import { useHistory } from './hooks/useHistory'
import { StatusBar } from './components/StatusBar'
import { RegisterCard } from './components/RegisterCard'
import { TrendChart } from './components/TrendChart'
import { AnomalyCard } from './components/AnomalyCard'

export default function App() {
  const { registers, anomalies, connected } = useArgus()
  const [selectedAddress, setSelectedAddress] = useState<number | null>(null)
  const history = useHistory(selectedAddress)

  const regList = Object.values(registers).sort((a, b) => a.address - b.address)
  const selectedReg = selectedAddress !== null ? registers[selectedAddress] : null

  const latestAnomalyPerReg: Record<number, (typeof anomalies)[0]> = {}
  for (const a of [...anomalies].reverse()) {
    latestAnomalyPerReg[a.address] = a
  }

  return (
    <div style={{
      display: 'flex',
      flexDirection: 'column',
      height: '100vh',
      background: '#06060f',
      color: '#f1f5f9',
      fontFamily: "'Inter', 'Segoe UI', sans-serif",
      overflow: 'hidden',
    }}>
      <StatusBar
        connected={connected}
        registerCount={regList.length}
        anomalyCount={anomalies.length}
      />

      <div style={{ display: 'flex', flex: 1, overflow: 'hidden' }}>
        {/* Sidebar -- register list */}
        <aside style={{
          width: '220px',
          flexShrink: 0,
          borderRight: '1px solid rgba(255,255,255,0.07)',
          overflowY: 'auto',
          padding: '1rem 0.75rem',
          display: 'flex',
          flexDirection: 'column',
          gap: '0.5rem',
        }}>
          <div style={{ fontSize: '0.65rem', color: 'rgba(255,255,255,0.25)', textTransform: 'uppercase', letterSpacing: '0.1em', marginBottom: '0.25rem', paddingLeft: '0.25rem' }}>
            Registers
          </div>
          {regList.length === 0 && (
            <div style={{ fontSize: '0.75rem', color: 'rgba(255,255,255,0.2)', padding: '0.5rem 0.25rem' }}>
              waiting for data...
            </div>
          )}
          {regList.map((reg) => (
            <RegisterCard
              key={reg.address}
              register={reg}
              latestAnomaly={latestAnomalyPerReg[reg.address]}
              selected={reg.address === selectedAddress}
              onClick={() => setSelectedAddress(reg.address === selectedAddress ? null : reg.address)}
            />
          ))}
        </aside>

        {/* Main content */}
        <main style={{ flex: 1, overflowY: 'auto', padding: '1.25rem', display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
          {selectedReg ? (
            <TrendChart register={selectedReg} history={history} />
          ) : (
            <div style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fill, minmax(180px, 1fr))',
              gap: '0.75rem',
            }}>
              {regList.map((reg) => (
                <RegisterCard
                  key={reg.address}
                  register={reg}
                  latestAnomaly={latestAnomalyPerReg[reg.address]}
                  selected={false}
                  onClick={() => setSelectedAddress(reg.address)}
                />
              ))}
              {regList.length === 0 && (
                <div style={{
                  gridColumn: '1 / -1',
                  textAlign: 'center',
                  padding: '4rem 2rem',
                  color: 'rgba(255,255,255,0.2)',
                  fontFamily: 'monospace',
                  fontSize: '0.85rem',
                }}>
                  No registers yet. Make sure ModBridge is running and config.yaml is set up.
                </div>
              )}
            </div>
          )}

          {/* Anomaly feed */}
          <div>
            <div style={{ fontSize: '0.65rem', color: 'rgba(255,255,255,0.25)', textTransform: 'uppercase', letterSpacing: '0.1em', marginBottom: '0.6rem', fontFamily: 'monospace' }}>
              Anomaly feed
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem' }}>
              {anomalies.length === 0 && (
                <div style={{ fontSize: '0.78rem', color: 'rgba(255,255,255,0.2)', fontFamily: 'monospace' }}>
                  No anomalies detected.
                </div>
              )}
              {anomalies.slice(0, 30).map((a) => (
                <AnomalyCard key={`${a.id}-${a.timestamp}`} anomaly={a} />
              ))}
            </div>
          </div>
        </main>
      </div>
    </div>
  )
}
