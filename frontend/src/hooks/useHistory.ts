import { useEffect, useState } from 'react'
import { HistoryPoint } from '../types'

export function useHistory(address: number | null, limit = 200) {
  const [history, setHistory] = useState<HistoryPoint[]>([])

  useEffect(() => {
    if (address === null) return
    setHistory([])

    const load = () => {
      fetch(`/api/registers/${address}/history?limit=${limit}`)
        .then((r) => r.json())
        .then((d) => setHistory(d.readings ?? []))
        .catch(() => {})
    }

    load()
    const id = setInterval(load, 5000)
    return () => clearInterval(id)
  }, [address, limit])

  return history
}
