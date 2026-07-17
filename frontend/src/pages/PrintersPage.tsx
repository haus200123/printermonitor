import { useState, useEffect } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { Search, Download, RefreshCw } from 'lucide-react'
import { toast } from 'sonner'
import {
  fetchPrinters,
  startScan,
  fetchScanJob,
  exportPrintersCsv,
} from '@/api/client'
import { LoadingState, ErrorState, ProgressBar } from '@/components/ui'
import { formatDate, getStatusBadge, downloadBlob } from '@/lib/utils'
import type { PrinterFilters } from '@/types'

export default function PrintersPage() {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [filters, setFilters] = useState<PrinterFilters>({})
  const [scanJobId, setScanJobId] = useState<string | null>(null)

  const { data: printers, isLoading, error } = useQuery({
    queryKey: ['printers', filters],
    queryFn: () => fetchPrinters(filters),
  })

  const scanMutation = useMutation({
    mutationFn: startScan,
    onSuccess: (job) => {
      setScanJobId(job.id)
      toast.info('Сканирование запущено')
    },
    onError: () => toast.error('Не удалось запустить сканирование'),
  })

  const { data: scanJob } = useQuery({
    queryKey: ['scanJob', scanJobId],
    queryFn: () => fetchScanJob(scanJobId!),
    enabled: !!scanJobId,
    refetchInterval: (query) => {
      const status = query.state.data?.status
      return status === 'running' ? 2000 : false
    },
  })

  useEffect(() => {
    if (!scanJob) return
    if (scanJob.status === 'completed') {
      queryClient.invalidateQueries({ queryKey: ['printers'] })
      toast.success(`Сканирование завершено: найдено ${scanJob.printers_found} принтеров`)
      setScanJobId(null)
    } else if (scanJob.status === 'failed') {
      toast.error(`Ошибка сканирования: ${scanJob.message}`)
      setScanJobId(null)
    }
  }, [scanJob, queryClient])

  const handleExport = async () => {
    try {
      const blob = await exportPrintersCsv()
      downloadBlob(blob, 'printers.csv')
      toast.success('Экспорт завершён')
    } catch {
      toast.error('Ошибка экспорта')
    }
  }

  if (isLoading) return <LoadingState />
  if (error) return <ErrorState message="Не удалось загрузить список принтеров" />

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Принтеры</h1>
          <p className="text-muted-foreground">Все обнаруженные принтеры в домене</p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={() => scanMutation.mutate()}
            disabled={scanMutation.isPending || scanJobId !== null}
            className="btn-primary gap-2"
          >
            <Search className="h-4 w-4" />
            Поиск принтеров
          </button>
          <button onClick={handleExport} className="btn-secondary gap-2">
            <Download className="h-4 w-4" />
            Экспорт CSV
          </button>
        </div>
      </div>

      {scanJob && scanJob.status === 'running' && (
        <div className="card">
          <div className="mb-2 flex items-center gap-2">
            <RefreshCw className="h-4 w-4 animate-spin text-primary" />
            <span className="font-medium">Сканирование...</span>
          </div>
          <ProgressBar value={scanJob.progress} label={scanJob.message ?? undefined} />
        </div>
      )}

      <div className="card">
        <div className="mb-4 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <input
            className="input"
            placeholder="Имя принтера"
            value={filters.name ?? ''}
            onChange={(e) => setFilters({ ...filters, name: e.target.value || undefined })}
          />
          <input
            className="input"
            placeholder="Хост"
            value={filters.hostname ?? ''}
            onChange={(e) => setFilters({ ...filters, hostname: e.target.value || undefined })}
          />
          <input
            className="input"
            placeholder="Пользователь"
            value={filters.username ?? ''}
            onChange={(e) => setFilters({ ...filters, username: e.target.value || undefined })}
          />
          <select
            className="input"
            value={filters.status ?? ''}
            onChange={(e) => setFilters({ ...filters, status: e.target.value || undefined })}
          >
            <option value="">Все состояния</option>
            <option value="Online">Онлайн</option>
            <option value="Offline">Оффлайн</option>
            <option value="Error">Ошибка</option>
          </select>
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={filters.has_errors ?? false}
              onChange={(e) =>
                setFilters({ ...filters, has_errors: e.target.checked || undefined })
              }
            />
            Только с ошибками
          </label>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b text-left text-muted-foreground">
                <th className="pb-3 pr-4">Имя</th>
                <th className="pb-3 pr-4">Модель</th>
                <th className="pb-3 pr-4">Хост</th>
                <th className="pb-3 pr-4">Пользователь</th>
                <th className="pb-3 pr-4">Состояние</th>
                <th className="pb-3 pr-4">Отпечатки</th>
                <th className="pb-3 pr-4">Тонер</th>
                <th className="pb-3">Обновлено</th>
              </tr>
            </thead>
            <tbody>
              {printers?.map((p) => (
                <tr
                  key={p.id}
                  className="cursor-pointer border-b hover:bg-muted/50"
                  onClick={() => navigate(`/printers/${p.id}`)}
                >
                  <td className="py-3 pr-4 font-medium">{p.printer_name}</td>
                  <td className="py-3 pr-4">{p.model ?? '—'}</td>
                  <td className="py-3 pr-4">{p.hostname ?? '—'}</td>
                  <td className="py-3 pr-4">{p.username ?? '—'}</td>
                  <td className="py-3 pr-4">
                    <span className={getStatusBadge(p.status)}>{p.status}</span>
                  </td>
                  <td className="py-3 pr-4">{p.total_pages?.toLocaleString('ru-RU') ?? '—'}</td>
                  <td className="py-3 pr-4">
                    {p.toner_level !== null ? `${p.toner_level}%` : '—'}
                  </td>
                  <td className="py-3">{formatDate(p.updated_at)}</td>
                </tr>
              ))}
              {printers?.length === 0 && (
                <tr>
                  <td colSpan={8} className="py-8 text-center text-muted-foreground">
                    Принтеры не найдены. Нажмите «Поиск принтеров» для сканирования.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
