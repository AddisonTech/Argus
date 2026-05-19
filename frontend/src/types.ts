export interface RegisterReading {
  address: number
  value: number
  timestamp: string
  name: string
  unit: string
  low_limit: number
  high_limit: number
}

export interface AnomalyEvent {
  id: number
  timestamp: string
  address: number
  name: string
  method: string
  severity: 'low' | 'medium' | 'high' | 'critical'
  value: number
  baseline_mean: number
  baseline_stddev: number
  sigma_score: number
  cusum_score: number
  roc_value: number
  diagnosis: string
  recommended_action: string
}

export interface HistoryPoint {
  value: number
  timestamp: string
}
