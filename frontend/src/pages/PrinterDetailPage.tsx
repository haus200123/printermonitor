import { useParams, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { ArrowLeft } from 'lucide-react'
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts'
import { fetchPrinter, fetchPrinterHistory } from '@/api/client'
import { LoadingState, ErrorState } from '@/components/ui'
import { formatDate, getStatusBadge } from '@/lib/utils'

export default function PrinterDetailPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()

  const { data: printer, isLoading } = useQuery({
    queryKey: ['printer', id],
    queryFn: () => fetchPrinter(id!),
    enabled: !!id,
  })

  const { data: history } = useQuery({
    queryKey: ['printerHistory', id],
    queryFn: () => fetchPrinterHistory(id!),
    enabled: !!id,
  })

  if (isLoading) return <LoadingState />
  if (!printer) return <ErrorState message="Принтер не найден" />

  const chartData = history
    ?.slice()
    .reverse()
    .map((h) => ({
      date: formatDate(h.recorded_at),
      pages: h.total_pages ?? 0,
      toner: h.toner_level ?? 0,
    }))

  return (
    <div className="space-y-6">
      <button onClick={() => navigate('/printers')} className="btn-secondary gap-2">
        <ArrowLeft className="h-4 w-4" />
        Назад к списку
      </button>

      <div>
        <h1 className="text-2xl font-bold">{printer.printer_name}</h1>
        <span className={getStatusBadge(printer.status)}>{printer.status}</span>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <div className="card">
          <p className="text-sm text-muted-foreground">Модель</p>
          <p className="font-medium">{printer.model ?? '—'}</p>
        </div>
        <div className="card">
          <p className="text-sm text-muted-foreground">Хост</p>
          <p className="font-medium">{printer.hostname ?? '—'}</p>
        </div>
        <div className="card">
          <p className="text-sm text-muted-foreground">Пользователь</p>
          <p className="font-medium">{printer.username ?? '—'}</p>
        </div>
        <div className="card">
          <p className="text-sm text-muted-foreground">Драйвер</p>
          <p className="font-medium">{printer.driver ?? '—'}</p>
        </div>
        <div className="card">
          <p className="text-sm text-muted-foreground">Порт</p>
          <p className="font-medium">{printer.port ?? '—'}</p>
        </div>
        <div className="card">
          <p className="text-sm text-muted-foreground">Источник</p>
          <p className="font-medium">{printer.discovered_via === 'snmp' ? 'SNMP' : 'Агент'}</p>
        </div>
        <div className="card">
          <p className="text-sm text-muted-foreground">Отпечатки</p>
          <p className="text-2xl font-bold">
            {printer.total_pages?.toLocaleString('ru-RU') ?? '—'}
          </p>
        </div>
        <div className="card">
          <p className="text-sm text-muted-foreground">Уровень тонера</p>
          <p className="text-2xl font-bold">
            {printer.toner_level !== null ? `${printer.toner_level}%` : '—'}
          </p>
        </div>
        <div className="card">
          <p className="text-sm text-muted-foreground">Последнее обновление</p>
          <p className="font-medium">{formatDate(printer.updated_at)}</p>
        </div>
      </div>

      {printer.error_message && (
        <div className="card border-red-200 bg-red-50 dark:border-red-800 dark:bg-red-950">
          <p className="font-medium text-red-700 dark:text-red-300">Ошибка</p>
          <p className="text-sm">{printer.error_message}</p>
        </div>
      )}

      <div className="card">
        <h2 className="mb-4 text-lg font-semibold">История счётчиков</h2>
        {chartData && chartData.length > 0 ? (
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" tick={{ fontSize: 11 }} />
              <YAxis yAxisId="left" tick={{ fontSize: 11 }} />
              <YAxis yAxisId="right" orientation="right" tick={{ fontSize: 11 }} />
              <Tooltip />
              <Line yAxisId="left" type="monotone" dataKey="pages" stroke="#2563eb" name="Отпечатки" />
              <Line yAxisId="right" type="monotone" dataKey="toner" stroke="#16a34a" name="Тонер %" />
            </LineChart>
          </ResponsiveContainer>
        ) : (
          <p className="py-8 text-center text-muted-foreground">История пока пуста</p>
        )}
      </div>
    </div>
  )
}
