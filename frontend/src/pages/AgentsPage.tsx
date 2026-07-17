import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Radio, Play } from 'lucide-react'
import { toast } from 'sonner'
import { fetchAgents, pingAgent, triggerCollect } from '@/api/client'
import { LoadingState, ErrorState } from '@/components/ui'
import { formatDate } from '@/lib/utils'

export default function AgentsPage() {
  const queryClient = useQueryClient()
  const [selected, setSelected] = useState<Set<string>>(new Set())

  const { data: agents, isLoading, error } = useQuery({
    queryKey: ['agents'],
    queryFn: fetchAgents,
    refetchInterval: 15000,
  })

  const pingMutation = useMutation({
    mutationFn: pingAgent,
    onSuccess: (data) => toast.success(data.message),
    onError: () => toast.error('Не удалось проверить агента'),
  })

  const collectMutation = useMutation({
    mutationFn: (ids?: string[]) => triggerCollect(ids),
    onSuccess: (data) => {
      toast.success(data.message)
      queryClient.invalidateQueries({ queryKey: ['agents'] })
    },
    onError: () => toast.error('Не удалось отправить команду сбора'),
  })

  const toggleSelect = (id: string) => {
    setSelected((prev) => {
      const next = new Set(prev)
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return next
    })
  }

  const toggleAll = () => {
    if (!agents) return
    if (selected.size === agents.length) {
      setSelected(new Set())
    } else {
      setSelected(new Set(agents.map((a) => a.id)))
    }
  }

  if (isLoading) return <LoadingState />
  if (error) return <ErrorState message="Не удалось загрузить список агентов" />

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Агенты</h1>
          <p className="text-muted-foreground">Зарегистрированные агенты мониторинга</p>
        </div>
        <button
          onClick={() =>
            collectMutation.mutate(selected.size > 0 ? Array.from(selected) : undefined)
          }
          disabled={collectMutation.isPending}
          className="btn-primary gap-2"
        >
          <Play className="h-4 w-4" />
          {selected.size > 0 ? `Сбор (${selected.size})` : 'Сбор у всех'}
        </button>
      </div>

      <div className="card overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b text-left text-muted-foreground">
              <th className="pb-3 pr-4">
                <input
                  type="checkbox"
                  checked={agents?.length === selected.size && agents.length > 0}
                  onChange={toggleAll}
                />
              </th>
              <th className="pb-3 pr-4">Hostname</th>
              <th className="pb-3 pr-4">IP</th>
              <th className="pb-3 pr-4">Версия</th>
              <th className="pb-3 pr-4">Статус</th>
              <th className="pb-3 pr-4">Последняя активность</th>
              <th className="pb-3">Действия</th>
            </tr>
          </thead>
          <tbody>
            {agents?.map((agent) => (
              <tr key={agent.id} className="border-b">
                <td className="py-3 pr-4">
                  <input
                    type="checkbox"
                    checked={selected.has(agent.id)}
                    onChange={() => toggleSelect(agent.id)}
                  />
                </td>
                <td className="py-3 pr-4 font-medium">{agent.hostname}</td>
                <td className="py-3 pr-4">{agent.ip_address ?? '—'}</td>
                <td className="py-3 pr-4">{agent.version ?? '—'}</td>
                <td className="py-3 pr-4">
                  <span
                    className={
                      agent.status === 'online' ? 'badge-success' : 'badge-muted'
                    }
                  >
                    {agent.status === 'online' ? 'Онлайн' : 'Оффлайн'}
                  </span>
                </td>
                <td className="py-3 pr-4">{formatDate(agent.last_seen)}</td>
                <td className="py-3">
                  <button
                    onClick={() => pingMutation.mutate(agent.id)}
                    disabled={pingMutation.isPending}
                    className="btn-secondary gap-1 px-2 py-1 text-xs"
                  >
                    <Radio className="h-3 w-3" />
                    Пинг
                  </button>
                </td>
              </tr>
            ))}
            {agents?.length === 0 && (
              <tr>
                <td colSpan={7} className="py-8 text-center text-muted-foreground">
                  Агенты не зарегистрированы. Установите агент на ПК домена.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}
