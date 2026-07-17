import axios from 'axios'
import type {
  Agent,
  DashboardData,
  Printer,
  PrinterFilters,
  PrinterHistory,
  Report,
  ReportGenerateRequest,
  ScanJob,
  Settings,
} from '@/types'

const api = axios.create({
  baseURL: '/api',
  headers: { 'Content-Type': 'application/json' },
})

// Dashboard
export const fetchDashboard = () =>
  api.get<DashboardData>('/dashboard').then((r) => r.data)

// Принтеры
export const fetchPrinters = (filters?: PrinterFilters) =>
  api.get<Printer[]>('/printers', { params: filters }).then((r) => r.data)

export const fetchPrinter = (id: string) =>
  api.get<Printer>(`/printers/${id}`).then((r) => r.data)

export const fetchPrinterHistory = (id: string) =>
  api.get<PrinterHistory[]>(`/printers/${id}/history`).then((r) => r.data)

export const exportPrintersCsv = () =>
  api.get('/printers/export/csv', { responseType: 'blob' }).then((r) => r.data)

// Агенты
export const fetchAgents = () =>
  api.get<Agent[]>('/agents').then((r) => r.data)

export const pingAgent = (id: string) =>
  api.post<{ message: string }>(`/agents/${id}/ping`).then((r) => r.data)

export const triggerCollect = (agentIds?: string[]) =>
  api.post<{ message: string }>('/agents/collect', {
    agent_ids: agentIds ?? null,
  }).then((r) => r.data)

// Сканирование
export const startScan = () =>
  api.post<ScanJob>('/scan', { initiated_by: 'web-ui' }).then((r) => r.data)

export const fetchScanJob = (id: string) =>
  api.get<ScanJob>(`/scan/${id}`).then((r) => r.data)

export const fetchScanJobs = () =>
  api.get<ScanJob[]>('/scan/jobs').then((r) => r.data)

// Отчёты
export const generateReport = (data: ReportGenerateRequest) =>
  api.post<Report[]>('/reports/generate', data).then((r) => r.data)

export const fetchReports = () =>
  api.get<Report[]>('/reports').then((r) => r.data)

export const downloadReport = (id: string) =>
  api.get(`/reports/${id}/download`, { responseType: 'blob' }).then((r) => r.data)

// Настройки
export const fetchSettings = () =>
  api.get<Settings>('/settings').then((r) => r.data)

export const updateSettings = (data: Partial<Settings>) =>
  api.put<Settings>('/settings', data).then((r) => r.data)
