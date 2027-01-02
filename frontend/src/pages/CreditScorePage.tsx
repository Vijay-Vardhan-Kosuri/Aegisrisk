import React, { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts'
import { RefreshCw } from 'lucide-react'
import { api, extractErrorMessage } from '../services/api'
import { useAuth } from '../contexts/AuthContext'
import { useToast } from '../contexts/ToastContext'
import { StatusBadge } from '../components/StatusBadge'
import { formatCurrency, formatDate, formatPercent } from '../utils/formatters'
import type { Customer, PaginatedResponse } from '../types'

interface CreditSummaryResponse {
  customer: Customer
  score_band: string
  score_disclaimer: string
  dti_ratio: number
  credit_utilization_ratio: number
  total_credit_limit: number
  total_current_balance: number
  active_accounts_count: number
  delinquent_accounts_count: number
  defaulted_accounts_count: number
  avg_on_time_payment_ratio: number
  credit_histories: Array<{
    id: number
    account_type: string
    institution_name: string
    credit_limit: number
    current_balance: number
    account_status: string
    on_time_payment_ratio: number
    days_past_due: number
  }>
  score_history: Array<{
    id: number
    internal_score: number
    previous_score?: number | null
    score_band: string
    change_reason: string
    recorded_at: string
  }>
}

export const CreditScorePage: React.FC = () => {
  const { hasPermission } = useAuth()
  const { showToast } = useToast()
  const queryClient = useQueryClient()
  const [selectedId, setSelectedId] = useState<string>('1')

  const { data: customersData } = useQuery({
    queryKey: ['customers-score-list'],
    queryFn: async () =>
      (await api.get<PaginatedResponse<Customer>>('/customers', { params: { page: 1, page_size: 100 } })).data,
  })

  const { data: summary, isLoading } = useQuery({
    queryKey: ['credit-summary', selectedId],
    enabled: !!selectedId,
    queryFn: async () =>
      (await api.get<CreditSummaryResponse>(`/customers/${selectedId}/credit-summary`)).data,
  })

  const recalcMutation = useMutation({
    mutationFn: async () => {
      await api.post(`/customers/${selectedId}/credit-score/recalculate`)
    },
    onSuccess: () => {
      showToast('Internal analytical credit score recalculated', 'success')
      void queryClient.invalidateQueries({ queryKey: ['credit-summary', selectedId] })
    },
    onError: (err) => showToast(extractErrorMessage(err), 'error'),
  })

  const chartData =
    summary?.score_history
      .slice()
      .reverse()
      .map((s) => ({
        date: formatDate(s.recorded_at),
        score: s.internal_score,
      })) || []

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">
            Customer Credit Score & Profile Analysis
          </h1>
          <p className="text-xs text-slate-500">
            Internal analytical credit scoring, payment history, utilization, and historical score trends.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <select
            value={selectedId}
            onChange={(e) => setSelectedId(e.target.value)}
            className="bank-input w-64"
          >
            {customersData?.items.map((c) => (
              <option key={c.id} value={c.id}>
                {c.customer_code} - {c.full_name}
              </option>
            ))}
          </select>
          {hasPermission('credit_score:recalculate') && (
            <button
              type="button"
              onClick={() => recalcMutation.mutate()}
              disabled={recalcMutation.isPending}
              className="bank-btn-primary text-xs"
            >
              <RefreshCw className="h-3.5 w-3.5" />
              Recalculate
            </button>
          )}
        </div>
      </div>

      {isLoading || !summary ? (
        <div className="bank-card p-8 text-center text-xs text-slate-500">
          Loading customer credit profile...
        </div>
      ) : (
        <>
          <div className="rounded-md border border-blue-200 bg-blue-50 px-4 py-2.5 text-xs text-blue-900">
            <strong>Notice:</strong> {summary.score_disclaimer}
          </div>

          <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
            <div className="bank-card p-4">
              <div className="text-xs text-slate-500">Internal Analytical Score</div>
              <div className="mt-1 text-2xl font-bold tabular-nums text-slate-900">
                {summary.customer.internal_credit_score}
              </div>
              <div className="mt-1 text-xs text-slate-600">Band: {summary.score_band}</div>
            </div>
            <div className="bank-card p-4">
              <div className="text-xs text-slate-500">DTI Ratio</div>
              <div className="mt-1 text-xl font-semibold tabular-nums">
                {formatPercent(summary.dti_ratio)}
              </div>
            </div>
            <div className="bank-card p-4">
              <div className="text-xs text-slate-500">Credit Utilization</div>
              <div className="mt-1 text-xl font-semibold tabular-nums">
                {formatPercent(summary.credit_utilization_ratio)}
              </div>
            </div>
            <div className="bank-card p-4">
              <div className="text-xs text-slate-500">On-Time Payment Avg</div>
              <div className="mt-1 text-xl font-semibold tabular-nums text-emerald-700">
                {formatPercent(summary.avg_on_time_payment_ratio)}
              </div>
            </div>
            <div className="bank-card p-4">
              <div className="text-xs text-slate-500">Total Credit Exposure</div>
              <div className="mt-1 text-xl font-semibold tabular-nums">
                {formatCurrency(summary.total_current_balance)}
              </div>
              <div className="mt-1 text-xs text-slate-500">
                Limit: {formatCurrency(summary.total_credit_limit)}
              </div>
            </div>
          </div>

          <div className="bank-card p-4">
            <h2 className="text-sm font-semibold text-slate-800 mb-3">
              Internal Credit Score Trend
            </h2>
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                  <YAxis domain={[300, 900]} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Line type="monotone" dataKey="score" stroke="#1d4ed8" strokeWidth={2} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="bank-card overflow-hidden">
            <div className="border-b border-slate-200 px-4 py-3">
              <h2 className="text-sm font-semibold text-slate-800">
                Existing Credit Lines & Payment History
              </h2>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 text-slate-600 border-b border-slate-200">
                  <tr>
                    <th className="px-4 py-2.5 font-medium">Facility Type</th>
                    <th className="px-4 py-2.5 font-medium">Institution</th>
                    <th className="px-4 py-2.5 font-medium">Credit Limit</th>
                    <th className="px-4 py-2.5 font-medium">Current Balance</th>
                    <th className="px-4 py-2.5 font-medium">On-Time %</th>
                    <th className="px-4 py-2.5 font-medium">DPD</th>
                    <th className="px-4 py-2.5 font-medium">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {summary.credit_histories.map((h) => (
                    <tr key={h.id}>
                      <td className="px-4 py-2.5 font-medium">{h.account_type}</td>
                      <td className="px-4 py-2.5">{h.institution_name}</td>
                      <td className="px-4 py-2.5 tabular-nums">{formatCurrency(h.credit_limit)}</td>
                      <td className="px-4 py-2.5 tabular-nums">{formatCurrency(h.current_balance)}</td>
                      <td className="px-4 py-2.5 tabular-nums">{formatPercent(h.on_time_payment_ratio)}</td>
                      <td className="px-4 py-2.5 tabular-nums">{h.days_past_due}</td>
                      <td className="px-4 py-2.5"><StatusBadge status={h.account_status} /></td>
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
