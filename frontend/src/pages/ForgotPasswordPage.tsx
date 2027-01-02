import React, { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ArrowLeft, KeyRound } from 'lucide-react'
import { api, extractErrorMessage } from '../services/api'
import { useToast } from '../contexts/ToastContext'

export const ForgotPasswordPage: React.FC = () => {
  const { showToast } = useToast()
  const navigate = useNavigate()
  const [step, setStep] = useState<'request' | 'reset'>('request')
  const [email, setEmail] = useState('')
  const [token, setToken] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [previewToken, setPreviewToken] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleRequest = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setLoading(true)
    try {
      const res = await api.post('/auth/forgot-password', { email })
      showToast(res.data.message, 'info')
      if (res.data.reset_token_preview) {
        setPreviewToken(res.data.reset_token_preview)
        setToken(res.data.reset_token_preview)
      }
      setStep('reset')
    } catch (err) {
      setError(extractErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  const handleReset = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setLoading(true)
    try {
      await api.post('/auth/reset-password', {
        token,
        new_password: newPassword,
      })
      showToast('Password updated. You may now sign in.', 'success')
      navigate('/login')
    } catch (err) {
      setError(extractErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-100 px-4">
      <div className="bank-card w-full max-w-md p-7">
        <div className="flex items-center gap-2.5 mb-5">
          <KeyRound className="h-5 w-5 text-slate-800" />
          <h1 className="text-lg font-semibold text-slate-900">
            Account Password Recovery
          </h1>
        </div>

        {error && (
          <div className="mb-4 rounded-md border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-800">
            {error}
          </div>
        )}

        {step === 'request' ? (
          <form onSubmit={handleRequest} className="space-y-4">
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">
                Registered Email Address
              </label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="bank-input"
                placeholder="user@aegisrisk.demo"
              />
            </div>
            <button type="submit" disabled={loading} className="bank-btn-primary w-full">
              {loading ? 'Issuing Reset Token...' : 'Request Password Reset'}
            </button>
          </form>
        ) : (
          <form onSubmit={handleReset} className="space-y-4">
            {previewToken && (
              <div className="rounded bg-blue-50 border border-blue-200 p-2.5 text-xs text-blue-900 break-all">
                <span className="font-semibold">Dev Reset Token:</span> {previewToken}
              </div>
            )}
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">
                Reset Token
              </label>
              <input
                type="text"
                required
                value={token}
                onChange={(e) => setToken(e.target.value)}
                className="bank-input"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">
                New Password (min 8 characters)
              </label>
              <input
                type="password"
                required
                minLength={8}
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                className="bank-input"
              />
            </div>
            <button type="submit" disabled={loading} className="bank-btn-primary w-full">
              {loading ? 'Resetting...' : 'Set New Password'}
            </button>
          </form>
        )}

        <div className="mt-5 pt-4 border-t border-slate-200">
          <Link
            to="/login"
            className="inline-flex items-center gap-1.5 text-xs text-slate-600 hover:text-slate-900"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to Sign In
          </Link>
        </div>
      </div>
    </div>
  )
}
