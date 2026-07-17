import { useQuery } from '@tanstack/react-query'
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  LineChart,
  Line,
} from 'recharts'
import { fetchDashboard } from '@/api/client'
import { KPICard, LoadingState, ErrorState } from '@/components/ui'
import { formatDate } from '@/lib/utils'

export default function DashboardPage() {
  const { data, isLoading, error } = useQuery({
    queryKey: ['dashboard'],
    queryFn: fetchDashboard,
    refetchInterval: 30000,
  })

  if (isLoading) return <LoadingState />
  if (error || !data) return <ErrorState message="Не удалось загрузить данные панели" />

  const { kpi, top_printers, daily_prints, recent_events } = data

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold">Панель управления</h1>
        <p className="text-muted-foreground">Обзор состояния принтеров в домене</p>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <KPICard title="Всего принтеров" value={kpi.total_printers} color="blue" />
        <KPICard title="Онлайн" value={kpi.online_printers} color="green" />
        <KPICard title="Оффлайн" value={kpi.offline_printers} color="gray" />
        <KPICard title="С ошибками" value={kpi.error_printers} color="red" />
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <KPICard
          title="Всего отпечатков"
          value={kpi.total_pages_period.toLocaleString('ru-RU')}
          subtitle="Суммарно по всем принтерам"
          color="blue"
        />
        <KPICard
          title="Агенты"
          value={`${kpi.online_agents} / ${kpi.total_agents}`}
          subtitle="Онлайн / Всего"
          color="green"
        />
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="card">
          <h2 className="mb-4 text-lg font-semibold">Отпечатки за 30 дней</h2>
          {daily_prints.length > 0 ? (
            <ResponsiveContainer width="100%" height={250}>
              <LineChart data={daily_prints}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="date" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 12 }} />
                <Tooltip />
                <Line type="monotone" dataKey="pages" stroke="hsl(221.2 83.2% 53.3%)" strokeWidth={2} />
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <p className="py-8 text-center text-muted-foreground">Нет данных за период</p>
          )}
        </div>

        <div className="card">
          <h2 className="mb-4 text-lg font-semibold">Топ-10 по отпечаткам</h2>
          {top_printers.length > 0 ? (
            <ResponsiveContainer width="100%" height={250}>
              <BarChart data={top_printers} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis type="number" tick={{ fontSize: 12 }} />
                <YAxis dataKey="printer_name" type="category" width={120} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="total_pages" fill="hsl(221.2 83.2% 53.3%)" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <p className="py-8 text-center text-muted-foreground">Нет данных</p>
          )}
        </div>
      </div>

      <div className="card">
        <h2 className="mb-4 text-lg font-semibold">Недавние события</h2>
        {recent_events.length > 0 ? (
          <ul className="divide-y">
            {recent_events.map((event, i) => (
              <li key={i} className="flex items-start justify-between py-3">
                <div>
                  <span
                    className={
                      event.type === 'error' ? 'badge-error mr-2' : 'badge-success mr-2'
                    }
                  >
                    {event.type === 'error' ? 'Ошибка' : 'Событие'}
                  </span>
                  <span className="text-sm">{event.message}</span>
                </div>
                <span className="text-xs text-muted-foreground">{formatDate(event.timestamp)}</span>
              </li>
            ))}
          </ul>
        ) : (
          <p className="py-4 text-center text-muted-foreground">Событий пока нет</p>
        )}
      </div>
    </div>
  )
}
