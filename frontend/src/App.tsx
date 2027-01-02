import React from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { AuthProvider } from './contexts/AuthContext'
import { ToastProvider } from './contexts/ToastContext'
import { ProtectedRoute } from './components/ProtectedRoute'
import { MainLayout } from './layouts/MainLayout'
import { LoginPage } from './pages/LoginPage'
import { ForgotPasswordPage } from './pages/ForgotPasswordPage'
import { DashboardPage } from './pages/DashboardPage'
import { LoanApplicationsPage } from './pages/LoanApplicationsPage'
import { CustomersPage } from './pages/CustomersPage'
import { CreditRiskPage } from './pages/CreditRiskPage'
import { DefaultPredictionPage } from './pages/DefaultPredictionPage'
import { CreditScorePage } from './pages/CreditScorePage'
import { FraudMonitoringPage } from './pages/FraudMonitoringPage'
import { PortfolioPage } from './pages/PortfolioPage'
import { ReportsPage } from './pages/ReportsPage'
import { UsersRolesPage } from './pages/UsersRolesPage'
import { AuditLogsPage } from './pages/AuditLogsPage'
import { SettingsPage } from './pages/SettingsPage'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
})

export const App: React.FC = () => {
  return (
    <QueryClientProvider client={queryClient}>
      <ToastProvider>
        <AuthProvider>
          <BrowserRouter>
            <Routes>
              <Route path="/login" element={<LoginPage />} />
              <Route path="/forgot-password" element={<ForgotPasswordPage />} />

              <Route element={<ProtectedRoute />}>
                <Route element={<MainLayout />}>
                  <Route path="/" element={<Navigate to="/dashboard" replace />} />
                  <Route element={<ProtectedRoute requiredPermission="dashboard:read" />}>
                    <Route path="/dashboard" element={<DashboardPage />} />
                  </Route>
                  <Route element={<ProtectedRoute requiredPermission="loan_applications:read" />}>
                    <Route path="/loan-applications" element={<LoanApplicationsPage />} />
                  </Route>
                  <Route element={<ProtectedRoute requiredPermission="customers:read" />}>
                    <Route path="/customers" element={<CustomersPage />} />
                  </Route>
                  <Route element={<ProtectedRoute requiredPermission="credit_risk:read" />}>
                    <Route path="/credit-risk" element={<CreditRiskPage />} />
                  </Route>
                  <Route element={<ProtectedRoute requiredPermission="default_prediction:read" />}>
                    <Route path="/default-prediction" element={<DefaultPredictionPage />} />
                  </Route>
                  <Route element={<ProtectedRoute requiredPermission="credit_score:read" />}>
                    <Route path="/credit-scores" element={<CreditScorePage />} />
                  </Route>
                  <Route element={<ProtectedRoute requiredPermission="fraud_alerts:read" />}>
                    <Route path="/fraud-monitoring" element={<FraudMonitoringPage />} />
                  </Route>
                  <Route element={<ProtectedRoute requiredPermission="portfolio:read" />}>
                    <Route path="/portfolio" element={<PortfolioPage />} />
                  </Route>
                  <Route element={<ProtectedRoute requiredPermission="reports:read" />}>
                    <Route path="/reports" element={<ReportsPage />} />
                  </Route>
                  <Route element={<ProtectedRoute requiredPermission="users:read" />}>
                    <Route path="/users-roles" element={<UsersRolesPage />} />
                  </Route>
                  <Route element={<ProtectedRoute requiredPermission="audit_logs:read" />}>
                    <Route path="/audit-logs" element={<AuditLogsPage />} />
                  </Route>
                  <Route element={<ProtectedRoute requiredPermission="settings:read" />}>
                    <Route path="/settings" element={<SettingsPage />} />
                  </Route>
                </Route>
              </Route>

              <Route path="*" element={<Navigate to="/dashboard" replace />} />
            </Routes>
          </BrowserRouter>
        </AuthProvider>
      </ToastProvider>
    </QueryClientProvider>
  )
}

export default App
