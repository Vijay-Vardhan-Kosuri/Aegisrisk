import React, { useState } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Link, useNavigate } from 'react-router-dom'
import { Lock, ShieldCheck } from 'lucide-react'
import { useAuth } from '../contexts/AuthContext'
import { useToast } from '../contexts/ToastContext'
import { extractErrorMessage } from '../services/api'

const loginSchema = z.object({
  username: z.string().min(2, 'Username is required'),
  password: z.string().min(1, 'Password is required'),
})

type LoginFormValues = z.infer<typeof loginSchema>

const DEMO_ACCOUNTS = [
  { label: 'Super Admin', username: 'superadmin' },
  { label: 'Bank Administrator', username: 'bankadmin' },
  { label: 'Risk Manager', username: 'riskmanager' },
  { label: 'Loan Officer (Mumbai)', username: 'loanofficer' },
  { label: 'Credit Analyst', username: 'creditanalyst' },
  { label: 'Fraud Investigator', username: 'fraudinvestigator' },
  { label: 'Auditor (Read-Only)', username: 'auditor' },
  { label: 'Management / Executive', username: 'executive' },
]

export const LoginPage: React.FC = () => {
  const { login } = useAuth()
  const { showToast } = useToast()
  const navigate = useNavigate()
  const [serverError, setServerError] = useState<string | null>(null)

  const {
    register,
    handleSubmit,
    setValue,
    formState: { errors, isSubmitting },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
  })

  const onSubmit = async (values: LoginFormValues) => {
    setServerError(null)
    try {
      await login(values.username, values.password)
      showToast('Signed in successfully', 'success')
      navigate('/dashboard')
    } catch (err) {
      setServerError(extractErrorMessage(err))
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-100 px-4 py-8">
      <div className="w-full max-w-md space-y-5">
        <div className="bank-card p-7">
          <div className="flex items-center gap-3 mb-6">
            <div className="flex h-10 w-10 items-center justify-center rounded-md bg-slate-900 text-white">
              <ShieldCheck className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-lg font-semibold text-slate-900">
                AegisRisk Banking Platform
              </h1>
              <p className="text-xs text-slate-500">
                Credit Risk, Default Prediction & Portfolio Analytics
              </p>
            </div>
          </div>

          {serverError && (
            <div
              role="alert"
              className="mb-4 rounded-md border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs text-rose-800"
            >
              {serverError}
            </div>
          )}

          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
            <div>
              <label
                htmlFor="username"
                className="block text-xs font-medium text-slate-700 mb-1"
              >
                Username
              </label>
              <input
                id="username"
                type="text"
                autoComplete="username"
                className="bank-input"
                placeholder="Enter your username"
                {...register('username')}
              />
              {errors.username && (
                <p className="mt-1 text-xs text-rose-600">{errors.username.message}</p>
              )}
            </div>

            <div>
              <div className="flex items-center justify-between mb-1">
                <label
                  htmlFor="password"
                  className="block text-xs font-medium text-slate-700"
                >
                  Password
                </label>
                <Link
                  to="/forgot-password"
                  className="text-xs text-blue-700 hover:underline"
                >
                  Forgot password?
                </Link>
              </div>
              <input
                id="password"
                type="password"
                autoComplete="current-password"
                className="bank-input"
                placeholder="Enter your password"
                {...register('password')}
              />
              {errors.password && (
                <p className="mt-1 text-xs text-rose-600">{errors.password.message}</p>
              )}
            </div>

            <button
              type="submit"
              disabled={isSubmitting}
              className="bank-btn-primary w-full"
            >
              <Lock className="h-4 w-4" />
              {isSubmitting ? 'Authenticating...' : 'Sign In'}
            </button>
          </form>
        </div>

        {/* Local Development Role Switcher Helper */}
        <div className="bank-card p-4">
          <div className="text-xs font-semibold text-slate-700 mb-2">
            Local Demonstration Accounts (Password: <code className="bg-slate-100 px-1 rounded">BankRisk@2026</code>)
          </div>
          <div className="grid grid-cols-2 gap-1.5">
            {DEMO_ACCOUNTS.map((acc) => (
              <button
                key={acc.username}
                type="button"
                onClick={() => {
                  setValue('username', acc.username)
                  setValue('password', 'BankRisk@2026')
                }}
                className="text-left rounded border border-slate-200 px-2.5 py-1.5 text-xs text-slate-700 hover:bg-slate-50 transition-colors"
              >
                <div className="font-medium text-slate-900">{acc.label}</div>
                <div className="text-[11px] text-slate-500">{acc.username}</div>
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
