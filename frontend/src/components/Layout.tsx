import { NavLink } from 'react-router-dom'
import {
  LayoutDashboard,
  Printer,
  Server,
  FileText,
  Settings,
  Moon,
  Sun,
} from 'lucide-react'
import { cn } from '@/lib/utils'
import { useTheme } from '@/hooks/useTheme'

const navItems = [
  { to: '/', label: 'Панель', icon: LayoutDashboard },
  { to: '/printers', label: 'Принтеры', icon: Printer },
  { to: '/agents', label: 'Агенты', icon: Server },
  { to: '/reports', label: 'Отчёты', icon: FileText },
  { to: '/settings', label: 'Настройки', icon: Settings },
]

export function Layout({ children }: { children: React.ReactNode }) {
  const { theme, toggle } = useTheme()

  return (
    <div className="flex min-h-screen">
      <aside className="fixed inset-y-0 left-0 z-30 w-64 border-r bg-card">
        <div className="flex h-16 items-center gap-2 border-b px-6">
          <Printer className="h-6 w-6 text-primary" />
          <span className="text-lg font-bold">Printer Monitor</span>
        </div>
        <nav className="space-y-1 p-4">
          {navItems.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              className={({ isActive }) =>
                cn(
                  'flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors',
                  isActive
                    ? 'bg-primary text-primary-foreground'
                    : 'text-muted-foreground hover:bg-muted hover:text-foreground'
                )
              }
            >
              <Icon className="h-4 w-4" />
              {label}
            </NavLink>
          ))}
        </nav>
        <div className="absolute bottom-4 left-4 right-4">
          <button onClick={toggle} className="btn-secondary w-full gap-2">
            {theme === 'light' ? <Moon className="h-4 w-4" /> : <Sun className="h-4 w-4" />}
            {theme === 'light' ? 'Тёмная тема' : 'Светлая тема'}
          </button>
        </div>
      </aside>
      <main className="ml-64 flex-1 p-8">{children}</main>
    </div>
  )
}
