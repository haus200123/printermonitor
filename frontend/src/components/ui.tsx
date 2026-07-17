interface KPICardProps {
  title: string
  value: number | string
  subtitle?: string
  color?: 'blue' | 'green' | 'red' | 'yellow' | 'gray'
}

const colors = {
  blue: 'border-l-blue-500',
  green: 'border-l-green-500',
  red: 'border-l-red-500',
  yellow: 'border-l-yellow-500',
  gray: 'border-l-gray-400',
}

export function KPICard({ title, value, subtitle, color = 'blue' }: KPICardProps) {
  return (
    <div className={cn('card border-l-4', colors[color])}>
      <p className="text-sm text-muted-foreground">{title}</p>
      <p className="mt-1 text-3xl font-bold">{value}</p>
      {subtitle && <p className="mt-1 text-xs text-muted-foreground">{subtitle}</p>}
    </div>
  )
}

function cn(...classes: string[]) {
  return classes.filter(Boolean).join(' ')
}

export function Skeleton({ className }: { className?: string }) {
  return <div className={cn('skeleton', className ?? 'h-4 w-full')} />
}

export function LoadingState({ message = 'Загрузка...' }: { message?: string }) {
  return (
    <div className="flex flex-col items-center justify-center py-12 text-muted-foreground">
      <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent" />
      <p className="mt-4">{message}</p>
    </div>
  )
}

export function ErrorState({ message = 'Произошла ошибка' }: { message?: string }) {
  return (
    <div className="flex flex-col items-center justify-center py-12 text-destructive">
      <p>{message}</p>
    </div>
  )
}

export function ProgressBar({ value, label }: { value: number; label?: string }) {
  return (
    <div className="w-full">
      {label && <p className="mb-1 text-sm text-muted-foreground">{label}</p>}
      <div className="h-2 w-full overflow-hidden rounded-full bg-muted">
        <div
          className="h-full rounded-full bg-primary transition-all duration-300"
          style={{ width: `${Math.min(100, value)}%` }}
        />
      </div>
      <p className="mt-1 text-right text-xs text-muted-foreground">{value}%</p>
    </div>
  )
}
