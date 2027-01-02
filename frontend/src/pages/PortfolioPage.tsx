import React, { useState } from 'react'
import { useQuery, useMutation } from '@tanstack/react-query'
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts'
import { Camera } from 'lucide-react'
import { api, extractErrorMessage } from '../services/api'
import { useAuth } from '../contexts/AuthContext'
import { useToast } from '../contexts/ToastContext'
import { StatCard } from '../components/StatCard'
import { formatCurrency, formatPercent } from '../utils/formatters'
import type { Branch } from '../types'

interface PortfolioResponse {
  summary: {
    total_portfolio_loans: number
    total_disbursed: number
    outstanding_principal: number
    repaid_principal: number
    overdue_amount: number
    defaulted_amount: number
    npa_amount: number
    npa_ratio_pct: number
  }
  performing_vs_npa: Array<{ status: string; amount: number }>
  by_category: Array<Record<string, unknown>>
  by_branch: Array<{
    branch_name: string
    loans: number
    disbursed: number
    outstanding: number
    npa: number
  }>
  by_customer_segment: Array<{ segment: string; loans: number; outstanding: number }>
  maturity_distribution: Array<{ bucket: string; count: number }>
}

export const PortfolioPage: React.FC = () => {
  const { hasPermission } = useAuth()
  const { showToast } = useToast()
  const [branchId, setBranchId] = useState('')
  const [category, setCategory] = useState('')

  const { data: branches = [] } = useQuery({
    queryKey: ['branches'],
    queryFn: async () => (await api.get<Branch[]>('/branches')).data,
  })

  const { data, isLoading } = useQuery({
    queryKey: ['portfolio', branchId, category],
    queryFn: async () => {
      const params: Record<string, string> = {}
      if (branchId) params.branch_id = branchId
      if (category) params.loan_category = category
      return (await api.get<PortfolioResponse>('/portfolio', { params })).data
    },
  })

  const snapshotMutation = useMutation({
    mutationFn: async () => {
      await api.post('/portfolio/snapshots', null, {
        params: branchId ? { branch_id: branchId } : {},
      })
    },
    onSuccess: () => showToast('Portfolio snapshot captured', 'success'),
    onError: (err) => showToast(extractErrorMessage(err), 'error'),
  })

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">
            Loan Portfolio Performance
          </h1>
          <p className="text-xs text-slate-500">
            Reconciled principal, repayments, overdue exposure, NPA ratio, and branch concentration analytics.
          </p>
        </div>
        {hasPermission('portfolio:snapshot') && (
          <button
            type="button"
            onClick={() => snapshotMutation.mutate()}
            disabled={snapshotMutation.isPending}
            className="bank-btn-secondary text-xs"
          >
            <Camera className="h-3.5 w-3.5" />
            Capture Snapshot
          </button>
        )}
      </div>

      <div className="bank-card p-3.5 flex flex-wrap gap-3">
        <select
          value={branchId}
          onChange={(e) => setBranchId(e.target.value)}
          className="bank-input sm:max-w-xs"
        >
          <option value="">All Authorized Branches</option>
          {branches.map((b) => (
            <option key={b.id} value={b.id}>{b.name}</option>
          ))}
        </select>
        <select
          value={category}
          onChange={(e) => setCategory(e.target.value)}
          className="bank-input sm:max-w-xs"
        >
          <option value="">All Loan Categories</option>
          <option value="Home">Home</option>
          <option value="Personal">Personal</option>
          <option value="Business">Business</option>
          <option value="Auto">Auto</option>
          <option value="Working Capital">Working Capital</option>
        </select>
      </div>

      {isLoading || !data ? (
        <div className="bank-card p-8 text-center text-xs text-slate-500">
          Loading portfolio analytics...
        </div>
      ) : (
        <>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            <StatCard
              label="Total Disbursed"
              value={formatCurrency(data.summary.total_disbursed)}
              subtext={`${data.summary.total_portfolio_loans} active/closed loans`}
            />
            <StatCard
              label="Outstanding Principal"
              value={formatCurrency(data.summary.outstanding_principal)}
            />
            <StatCard
              label="Repaid Principal"
              value={formatCurrency(data.summary.repaid_principal)}
              tone="positive"
            />
            <StatCard
              label="NPA Ratio"
              value={formatPercent(data.summary.npa_ratio_pct)}
              subtext={`NPA: ${formatCurrency(data.summary.npa_amount)}`}
              tone={data.summary.npa_ratio_pct > 5 ? 'danger' : 'warning'}
            />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <div className="bank-card p-4">
              <h2 className="text-sm font-semibold text-slate-800 mb-3">
                Branch-Wise Portfolio Outstanding
              </h2>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.by_branch}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="branch_name" tick={{ fontSize: 10 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="outstanding" name="Outstanding" fill="#1d4ed8" />
                    <Bar dataKey="npa" name="NPA" fill="#be123c" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="bank-card p-4">
              <h2 className="text-sm font-semibold text-slate-800 mb-3">
                Loan Maturity Distribution
              </h2>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.maturity_distribution}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="bucket" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="count" name="Loans" fill="#0f766e" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          <div className="bank-card overflow-hidden">
            <div className="border-b border-slate-200 px-4 py-3">
              <h2 className="text-sm font-semibold text-slate-800">
                Branch-Wise Portfolio Breakdown
              </h2>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 text-slate-600 border-b border-slate-200">
                  <tr>
                    <th className="px-4 py-2.5 font-medium">Branch</th>
                    <th className="px-4 py-2.5 font-medium">Loans</th>
                    <th className="px-4 py-2.5 font-medium">Disbursed</th>
                    <th className="px-4 py-2.5 font-medium">Outstanding</th>
                    <th className="px-4 py-2.5 font-medium">NPA Exposure</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {data.by_branch.map((b, idx) => (
                    <tr key={idx}>
                      <td className="px-4 py-2.5 font-medium text-slate-900">{b.branch_name}</td>
                      <td className="px-4 py-2.5 tabular-nums">{b.loans}</td>
                      <td className="px-4 py-2.5 tabular-nums">{formatCurrency(b.disbursed)}</td>
                      <td className="px-4 py-2.5 tabular-nums">{formatCurrency(b.outstanding)}</td>
                      <td className="px-4 py-2.5 tabular-nums text-rose-700 font-medium">
                        {formatCurrency(b.npa)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  )
}
