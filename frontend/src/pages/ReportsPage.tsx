import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { FileText, Download } from 'lucide-react'
import { toast } from 'sonner'
import { generateReport, fetchReports, downloadReport } from '@/api/client'
import { LoadingState, ErrorState } from '@/components/ui'
import { formatDate, downloadBlob } from '@/lib/utils'

const reportSchema = z.object({
  period_start: z.string().min(1, 'Укажите дату начала'),
  period_end: z.string().min(1, 'Укажите дату окончания'),
  username: z.string().optional(),
  department: z.string().optional(),
  printer_name: z.string().optional(),
  formats: z.array(z.string()).min(1, 'Выберите формат'),
})

type ReportForm = z.infer<typeof reportSchema>

export default function ReportsPage() {
  const queryClient = useQueryClient()

  const { data: reports, isLoading } = useQuery({
    queryKey: ['reports'],
    queryFn: fetchReports,
  })

  const {
    register,
    handleSubmit,
    watch,
    setValue,
    formState: { errors },
  } = useForm<ReportForm>({
    resolver: zodResolver(reportSchema),
    defaultValues: {
      period_start: new Date(Date.now() - 30 * 86400000).toISOString().split('T')[0],
      period_end: new Date().toISOString().split('T')[0],
      formats: ['pdf', 'xlsx'],
    },
  })

  const formats = watch('formats')

  const mutation = useMutation({
    mutationFn: generateReport,
    onSuccess: () => {
      toast.success('Отчёт сформирован')
      queryClient.invalidateQueries({ queryKey: ['reports'] })
    },
    onError: () => toast.error('Ошибка генерации отчёта'),
  })

  const onSubmit = (data: ReportForm) => mutation.mutate(data)

  const handleDownload = async (id: string, filename: string) => {
    try {
      const blob = await downloadReport(id)
      downloadBlob(blob, filename)
    } catch {
      toast.error('Не удалось скачать отчёт')
    }
  }

  const toggleFormat = (fmt: string) => {
    const current = formats ?? []
    if (current.includes(fmt)) {
      setValue('formats', current.filter((f) => f !== fmt))
    } else {
      setValue('formats', [...current, fmt])
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Отчёты</h1>
        <p className="text-muted-foreground">Генерация и скачивание отчётов по принтерам</p>
      </div>

      <div className="card">
        <h2 className="mb-4 text-lg font-semibold">Сформировать отчёт</h2>
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className="label">Период с</label>
              <input type="date" className="input mt-1" {...register('period_start')} />
              {errors.period_start && (
                <p className="mt-1 text-xs text-destructive">{errors.period_start.message}</p>
              )}
            </div>
            <div>
              <label className="label">Период по</label>
              <input type="date" className="input mt-1" {...register('period_end')} />
              {errors.period_end && (
                <p className="mt-1 text-xs text-destructive">{errors.period_end.message}</p>
              )}
            </div>
            <div>
              <label className="label">Пользователь (фильтр)</label>
              <input className="input mt-1" placeholder="Необязательно" {...register('username')} />
            </div>
            <div>
              <label className="label">Принтер (фильтр)</label>
              <input className="input mt-1" placeholder="Необязательно" {...register('printer_name')} />
            </div>
          </div>

          <div>
            <label className="label">Формат</label>
            <div className="mt-2 flex gap-4">
              {['pdf', 'xlsx'].map((fmt) => (
                <label key={fmt} className="flex items-center gap-2 text-sm">
                  <input
                    type="checkbox"
                    checked={formats?.includes(fmt)}
                    onChange={() => toggleFormat(fmt)}
                  />
                  {fmt.toUpperCase()}
                </label>
              ))}
            </div>
            {errors.formats && (
              <p className="mt-1 text-xs text-destructive">{errors.formats.message}</p>
            )}
          </div>

          <button type="submit" disabled={mutation.isPending} className="btn-primary gap-2">
            <FileText className="h-4 w-4" />
            {mutation.isPending ? 'Формирование...' : 'Сформировать'}
          </button>
        </form>
      </div>

      <div className="card">
        <h2 className="mb-4 text-lg font-semibold">История отчётов</h2>
        {isLoading ? (
          <LoadingState />
        ) : reports && reports.length > 0 ? (
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b text-left text-muted-foreground">
                <th className="pb-3 pr-4">Файл</th>
                <th className="pb-3 pr-4">Формат</th>
                <th className="pb-3 pr-4">Период</th>
                <th className="pb-3 pr-4">Сформирован</th>
                <th className="pb-3">Скачать</th>
              </tr>
            </thead>
            <tbody>
              {reports.map((r) => (
                <tr key={r.id} className="border-b">
                  <td className="py-3 pr-4">{r.filename}</td>
                  <td className="py-3 pr-4 uppercase">{r.format}</td>
                  <td className="py-3 pr-4">
                    {r.period_start && r.period_end
                      ? `${r.period_start} — ${r.period_end}`
                      : '—'}
                  </td>
                  <td className="py-3 pr-4">{formatDate(r.generated_at)}</td>
                  <td className="py-3">
                    <button
                      onClick={() => handleDownload(r.id, r.filename)}
                      className="btn-secondary gap-1 px-2 py-1 text-xs"
                    >
                      <Download className="h-3 w-3" />
                      Скачать
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <p className="py-4 text-center text-muted-foreground">Отчёты ещё не формировались</p>
        )}
      </div>
    </div>
  )
}
