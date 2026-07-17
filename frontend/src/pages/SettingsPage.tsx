import { useEffect } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Save } from 'lucide-react'
import { toast } from 'sonner'
import { fetchSettings, updateSettings } from '@/api/client'
import { LoadingState, ErrorState } from '@/components/ui'

const settingsSchema = z.object({
  snmp_network_range: z.string().min(1, 'Укажите диапазон сети'),
  snmp_community: z.string().min(1, 'Укажите community string'),
  retention_days: z.coerce.number().min(1).max(365),
  heartbeat_interval_seconds: z.coerce.number().min(10).max(3600),
  notification_email: z.string().email('Некорректный email').or(z.literal('')),
})

type SettingsForm = z.infer<typeof settingsSchema>

export default function SettingsPage() {
  const queryClient = useQueryClient()

  const { data: settings, isLoading, error } = useQuery({
    queryKey: ['settings'],
    queryFn: fetchSettings,
  })

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<SettingsForm>({
    resolver: zodResolver(settingsSchema),
  })

  useEffect(() => {
    if (settings) {
      reset(settings)
    }
  }, [settings, reset])

  const mutation = useMutation({
    mutationFn: updateSettings,
    onSuccess: () => {
      toast.success('Настройки сохранены')
      queryClient.invalidateQueries({ queryKey: ['settings'] })
    },
    onError: () => toast.error('Ошибка сохранения настроек'),
  })

  if (isLoading) return <LoadingState />
  if (error) return <ErrorState message="Не удалось загрузить настройки" />

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Настройки</h1>
        <p className="text-muted-foreground">Конфигурация системы мониторинга</p>
      </div>

      <form onSubmit={handleSubmit((d) => mutation.mutate(d))} className="card max-w-2xl space-y-6">
        <div>
          <label className="label">Диапазон сети для SNMP-сканирования</label>
          <input
            className="input mt-1"
            placeholder="192.168.1.0/24, 10.0.0.0/24"
            {...register('snmp_network_range')}
          />
          <p className="mt-1 text-xs text-muted-foreground">
            CIDR или список подсетей через запятую
          </p>
          {errors.snmp_network_range && (
            <p className="mt-1 text-xs text-destructive">{errors.snmp_network_range.message}</p>
          )}
        </div>

        <div>
          <label className="label">SNMP Community String</label>
          <input className="input mt-1" {...register('snmp_community')} />
          {errors.snmp_community && (
            <p className="mt-1 text-xs text-destructive">{errors.snmp_community.message}</p>
          )}
        </div>

        <div>
          <label className="label">Retention policy (дней)</label>
          <input type="number" className="input mt-1" {...register('retention_days')} />
          <p className="mt-1 text-xs text-muted-foreground">
            Записи истории старше указанного срока удаляются автоматически (по умолчанию 90)
          </p>
          {errors.retention_days && (
            <p className="mt-1 text-xs text-destructive">{errors.retention_days.message}</p>
          )}
        </div>

        <div>
          <label className="label">Интервал heartbeat агентов (сек)</label>
          <input type="number" className="input mt-1" {...register('heartbeat_interval_seconds')} />
          {errors.heartbeat_interval_seconds && (
            <p className="mt-1 text-xs text-destructive">
              {errors.heartbeat_interval_seconds.message}
            </p>
          )}
        </div>

        <div>
          <label className="label">Email для уведомлений об ошибках</label>
          <input
            type="email"
            className="input mt-1"
            placeholder="admin@company.local (необязательно)"
            {...register('notification_email')}
          />
          {errors.notification_email && (
            <p className="mt-1 text-xs text-destructive">{errors.notification_email.message}</p>
          )}
        </div>

        <button type="submit" disabled={mutation.isPending} className="btn-primary gap-2">
          <Save className="h-4 w-4" />
          {mutation.isPending ? 'Сохранение...' : 'Сохранить'}
        </button>
      </form>
    </div>
  )
}
