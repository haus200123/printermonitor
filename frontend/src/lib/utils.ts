import { clsx, type ClassValue } from 'clsx'
import { twMerge } from 'tailwind-merge'
import { format, parseISO } from 'date-fns'
import { ru } from 'date-fns/locale'

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

export function formatDate(date: string | null | undefined): string {
  if (!date) return '—'
  try {
    return format(parseISO(date), 'dd.MM.yyyy HH:mm', { locale: ru })
  } catch {
    return date
  }
}

export function formatDateShort(date: string | null | undefined): string {
  if (!date) return '—'
  try {
    return format(parseISO(date), 'dd.MM.yyyy', { locale: ru })
  } catch {
    return date
  }
}

export function getStatusBadge(status: string) {
  const s = status.toLowerCase()
  if (s.includes('online') || s.includes('idle') || s.includes('printing')) {
    return 'badge-success'
  }
  if (s.includes('offline')) {
    return 'badge-muted'
  }
  if (s.includes('error')) {
    return 'badge-error'
  }
  return 'badge-warning'
}

export function downloadBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  URL.revokeObjectURL(url)
}
