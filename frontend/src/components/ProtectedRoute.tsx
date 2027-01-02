import React from 'react'
import { Navigate, Outlet } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'

interface ProtectedRouteProps {
  requiredPermission?: string
}

export const ProtectedRoute: React.FC<ProtectedRouteProps> = ({
  requiredPermission,
}) => {
  const { isAuthenticated, isLoading, hasPermission } = useAuth()

  if (isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50 text-sm text-slate-500">
        Verifying session...
      </div>
    )
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />
  }

  if (requiredPermission && !hasPermission(requiredPermission)) {
    return (
      <div className="p-8">
        <div className="bank-card p-6 max-w-lg">
          <h2 className="text-base font-semibold text-rose-800">Access Restricted</h2>
          <p className="mt-1 text-sm text-slate-600">
            Your assigned role does not include the required permission (
            <code className="text-xs bg-slate-100 px-1 py-0.5 rounded">
              {requiredPermission}
            </code>
            ) to view this module.
          </p>
        </div>
      </div>
    )
  }

  return <Outlet />
}
