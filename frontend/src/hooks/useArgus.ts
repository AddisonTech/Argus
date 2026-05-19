import { useEffect, useRef, useState } from 'react'
import { AnomalyEvent, RegisterReading } from '../types'

const WS_URL = '/ws'
const API_BASE = '/api'

export function useArgus() {
  const [registers, setRegisters] = useState<Record<number, RegisterReading>>({})
  const [anomalies, setAnomalies] = useState<AnomalyEvent[]>([])
  const [connected, setConnected] = useState(false)
  const wsRef = useRef<WebSocket | null>(null)

  useEffect(() => {
    // Load initial anomaly history
    fetch(`${API_BASE}/anomalies?limit=50`)
      .then((r) => r.json())
      .then((d) => setAnomalies(d.anomalies ?? []))
      .catch(() => {})

    // Load current register state
    fetch(`${API_BASE}/registers`)
      .then((r) => r.json())
      .then((d) => {
        const map: Record<number, RegisterReading> = {}
        for (const reg of d.registers ?? []) map[reg.address] = reg
        setRegisters(map)
      })
      .catch(() => {})

    const connect = () => {
      const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
      const ws = new WebSocket(`${protocol}//${window.location.host}${WS_URL}`)
      wsRef.current = ws

      ws.onopen = () => setConnected(true)
      ws.onclose = () => {
        setConnected(false)
        setTimeout(connect, 3000)
      }
      ws.onerror = () => ws.close()

      ws.onmessage = (e) => {
        const msg = JSON.parse(e.data) as { type: string; data: unknown }

        if (msg.type === 'snapshot') {
          const snap = msg.data as RegisterReading[]
          setRegisters((prev) => {
            const next = { ...prev }
            for (const r of snap) next[r.address] = { ...prev[r.address], ...r }
            return next
          })
        } else if (msg.type === 'register_update') {
          const r = msg.data as RegisterReading
          setRegisters((prev) => ({
            ...prev,
            [r.address]: { ...prev[r.address], ...r },
          }))
        } else if (msg.type === 'anomaly_event') {
          const a = msg.data as AnomalyEvent
          setAnomalies((prev) => [a, ...prev].slice(0, 200))
        }
      }
    }

    connect()
    return () => wsRef.current?.close()
  }, [])

  return { registers, anomalies, connected }
}
