export interface Agent {
  id: string
  hostname: string
  ip_address: string | null
  version: string | null
  last_seen: string | null
  created_at: string
  status: 'online' | 'offline'
  collect_requested: boolean
}

export interface Printer {
  id: string
  agent_id: string | null
  printer_name: string
  model: string | null
  driver: string | null
  port: string | null
  hostname: string | null
  username: string | null
  status: string
  toner_level: number | null
  total_pages: number | null
  last_job_time: string | null
  discovered_via: string
  ip_address: string | null
  error_message: string | null
  discovered_at: string
  updated_at: string
}

export interface PrinterHistory {
  id: string
  printer_id: string
  total_pages: number | null
  toner_level: number | null
  recorded_at: string
}

export interface ScanJob {
  id: string
  started_at: string
  finished_at: string | null
  status: string
  printers_found: number
  agents_responded: number
  initiated_by: string | null
  progress: number
  message: string | null
}

export interface Report {
  id: string
  filename: string
  format: string
  generated_at: string
  period_start: string | null
  period_end: string | null
  filters: Record<string, unknown> | null
}

export interface Settings {
  snmp_network_range: string
  snmp_community: string
  retention_days: number
  heartbeat_interval_seconds: number
  notification_email: string
}

export interface DashboardData {
  kpi: {
    total_printers: number
    online_printers: number
    offline_printers: number
    error_printers: number
    total_pages_period: number
    total_agents: number
    online_agents: number
  }
  top_printers: Array<{
    id: string
    printer_name: string
    hostname: string | null
    total_pages: number
  }>
  daily_prints: Array<{ date: string; pages: number }>
  recent_events: Array<{
    type: string
    message: string
    timestamp: string
  }>
}

export interface PrinterFilters {
  name?: string
  hostname?: string
  username?: string
  status?: string
  has_errors?: boolean
}

export interface ReportGenerateRequest {
  period_start: string
  period_end: string
  username?: string
  department?: string
  printer_name?: string
  formats: string[]
}
