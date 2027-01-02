import React, { useState } from 'react'
import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  LayoutDashboard,
  FileText,
  Users,
  ShieldAlert,
  BrainCircuit,
  TrendingUp,
  AlertTriangle,
  PieChart,
  FileBarChart2,
  UserCog,
  ClipboardList,
  Settings,
  Bell,
  LogOut,
  Building2,
  Menu,
  X,
} from 'lucide-react'
import { useAuth } from '../contexts/AuthContext'
import { api } from '../services/api'
import { ConfirmDialog } from '../components/ConfirmDialog'

interface NavItem {
  to: string
  label: string
  permission?: string
  icon: React.FC<{ className?: string }>
}

const NAV_ITEMS: NavItem[] = [
  { to: '/dashboard', label: 'Executive Dashboard', permission: 'dashboard:read', icon: LayoutDashboard },
  { to: '/loan-applications', label: 'Loan Applications', permission: 'loan_applications:read', icon: FileText },
  { to: '/customers', label: 'Customers', permission: 'customers:read', icon: Users },
  { to: '/credit-risk', label: 'Credit Risk Engine', permission: 'credit_risk:read', icon: ShieldAlert },
  { to: '/default-prediction', label: 'ML Default Prediction', permission: 'default_prediction:read', icon: BrainCircuit },
  { to: '/credit-scores', label: 'Credit Score Analytics', permission: 'credit_score:read', icon: TrendingUp },
  { to: '/fraud-monitoring', label: 'Fraud Monitoring', permission: 'fraud_alerts:read', icon: AlertTriangle },
  { to: '/portfolio', label: 'Loan Portfolio', permission: 'portfolio:read', icon: PieChart },
  { to: '/reports', label: 'Risk Reports', permission: 'reports:read', icon: FileBarChart2 },
  { to: '/users-roles', label: 'Users & RBAC', permission: 'users:read', icon: UserCog },
  { to: '/audit-logs', label: 'Audit Logs', permission: 'audit_logs:read', icon: ClipboardList },
  { to: '/settings', label: 'System Settings', permission: 'settings:read', icon: Settings },
]

export const MainLayout: React.FC = () => {
  const { user, logout, hasPermission } = useAuth()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [notifOpen, setNotifOpen] = useState(false)
  const [logoutConfirm, setLogoutConfirm] = useState(false)

  const { data: notifications = [] } = useQuery({
    queryKey: ['notifications'],
    queryFn: async () => {
      const res = await api.get('/notifications')
      return res.data as Array<{
        id: number
        title: string
        message: string
        category: string
        is_read: boolean
        created_at: string
      }>
    },
  })

  const markReadMutation = useMutation({
    mutationFn: async (id: number) => {
      await api.post(`/notifications/${id}/read`)
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['notifications'] })
    },
  })

  const unreadCount = notifications.filter((n) => !n.is_read).length
  const visibleNav = NAV_ITEMS.filter(
    (item) => !item.permission || hasPermission(item.permission)
  )

  const handleLogout = async () => {
    setLogoutConfirm(false)
    await logout()
    navigate('/login')
  }

  return (
    <div className="min-h-screen flex bg-slate-50">
      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-64 bg-slate-900 text-slate-100 flex flex-col transition-transform lg:static lg:translate-x-0 ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex h-14 items-center justify-between border-b border-slate-800 px-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded bg-blue-600 text-white font-bold text-sm">
              AR
            </div>
            <div>
              <div className="text-sm font-semibold tracking-tight text-white">
                AegisRisk
              </div>
              <div className="text-[11px] text-slate-400">
                Credit & Risk Platform
              </div>
            </div>
          </div>
          <button
            type="button"
            onClick={() => setSidebarOpen(false)}
            className="lg:hidden text-slate-400 hover:text-white"
            aria-label="Close navigation"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
          {visibleNav.map((item) => {
            const Icon = item.icon
            return (
              <NavLink
                key={item.to}
                to={item.to}
                onClick={() => setSidebarOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-2.5 rounded-md px-3 py-2 text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-blue-600 text-white'
                      : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                  }`
                }
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{item.label}</span>
              </NavLink>
            )
          })}
        </nav>

        <div className="border-t border-slate-800 p-3 text-xs text-slate-400">
          <div className="flex items-center gap-1.5 text-slate-300 font-medium">
            <Building2 className="h-3.5 w-3.5 text-blue-400" />
            <span className="truncate">
              {user?.branch_name || 'Global / All Branches'}
            </span>
          </div>
          <div className="mt-1 truncate">
            Role: {user?.roles.join(', ') || 'User'}
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-30 flex h-14 items-center justify-between border-b border-slate-200 bg-white px-4 lg:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden rounded p-1.5 text-slate-600 hover:bg-slate-100"
              aria-label="Open navigation"
            >
              <Menu className="h-5 w-5" />
            </button>
            <span className="text-xs font-medium uppercase tracking-wider text-slate-500 hidden sm:inline">
              Banking & Credit Risk Analytics
            </span>
          </div>

          <div className="flex items-center gap-3">
            {/* Notifications */}
            <div className="relative">
              <button
                type="button"
                onClick={() => setNotifOpen((prev) => !prev)}
                aria-label="Notifications"
                className="relative rounded-md p-2 text-slate-600 hover:bg-slate-100"
              >
                <Bell className="h-4 w-4" />
                {unreadCount > 0 && (
                  <span className="absolute top-1 right-1 flex h-4 w-4 items-center justify-center rounded-full bg-rose-600 text-[10px] font-bold text-white">
                    {unreadCount}
                  </span>
                )}
              </button>
              {notifOpen && (
                <div className="absolute right-0 mt-2 w-80 rounded-lg border border-slate-200 bg-white shadow-lg z-50">
                  <div className="flex items-center justify-between border-b border-slate-200 px-3.5 py-2.5">
                    <span className="text-xs font-semibold text-slate-800">
                      Notifications ({unreadCount} unread)
                    </span>
                    <button
                      type="button"
                      onClick={() => setNotifOpen(false)}
                      className="text-xs text-slate-500 hover:text-slate-800"
                    >
                      Close
                    </button>
                  </div>
                  <div className="max-h-72 overflow-y-auto divide-y divide-slate-100">
                    {notifications.length === 0 ? (
                      <div className="p-4 text-xs text-slate-500 text-center">
                        No notifications
                      </div>
                    ) : (
                      notifications.map((n) => (
                        <div
                          key={n.id}
                          className={`p-3 text-xs ${
                            n.is_read ? 'bg-white' : 'bg-blue-50/50'
                          }`}
                        >
                          <div className="flex items-start justify-between gap-2">
                            <span className="font-semibold text-slate-800">
                              {n.title}
                            </span>
                            {!n.is_read && (
                              <button
                                type="button"
                                onClick={() => markReadMutation.mutate(n.id)}
                                className="text-[11px] text-blue-700 hover:underline shrink-0"
                              >
                                Mark read
                              </button>
                            )}
                          </div>
                          <p className="mt-1 text-slate-600">{n.message}</p>
                        </div>
                      ))
                    )}
                  </div>
                </div>
              )}
            </div>

            <div className="h-5 w-px bg-slate-200" />

            <div className="text-right hidden sm:block">
              <div className="text-sm font-medium text-slate-900 leading-tight">
                {user?.full_name}
              </div>
              <div className="text-xs text-slate-500">
                {user?.roles[0] || 'User'}
              </div>
            </div>

            <button
              type="button"
              onClick={() => setLogoutConfirm(true)}
              className="bank-btn-secondary px-3 py-1.5 text-xs"
            >
              <LogOut className="h-3.5 w-3.5" />
              <span>Sign Out</span>
            </button>
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-6 max-w-[1600px] w-full mx-auto">
          <Outlet />
        </main>
      </div>

      <ConfirmDialog
        isOpen={logoutConfirm}
        title="Sign Out"
        message="Are you sure you want to end your current banking session?"
        confirmLabel="Sign Out"
        onConfirm={() => void handleLogout()}
        onCancel={() => setLogoutConfirm(false)}
      />
    </div>
  )
}
