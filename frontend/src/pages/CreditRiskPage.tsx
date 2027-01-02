import React, { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { ShieldAlert } from 'lucide-react'
import { api, extractErrorMessage } from '../services/api'
import { useAuth } from '../contexts/AuthContext'
import { useToast } from '../contexts/ToastContext'
import { StatusBadge } from '../components/StatusBadge'
import { formatDate, formatPercent } from '../utils/formatters'
import type { CreditRiskAssessment, Customer, PaginatedResponse } from '../types'

export const CreditRiskPage: React.FC = () => {
  const { hasPermission } = useAuth()
  const { showToast } = useToast()
  const queryClient = useQueryClient()

  const [selectedCustomerId, setSelectedCustomerId] = useState<string>('')
  const [analystNotes, setAnalystNotes] = useState('')
  const [activeAssessment, setActiveAssessment] = useState<CreditRiskAssessment | null>(null)

  const { data: customersData } = useQuery({
    queryKey: ['customers-all'],
    queryFn: async () =>
      (await api.get<PaginatedResponse<Customer>>('/customers', { params: { page: 1, page_size: 100 } })).data,
  })

  const { data: assessments = [], isLoading } = useQuery({
    queryKey: ['risk-assessments'],
    queryFn: async () => (await api.get<CreditRiskAssessment[]>('/credit-risk/assessments')).data,
  })

  const assessMutation = useMutation({
    mutationFn: async () => {
      const res = await api.post<CreditRiskAssessment>('/credit-risk/assess', {
        customer_id: Number(selectedCustomerId),
        analyst_notes: analystNotes || undefined,
      })
      return res.data
    },
    onSuccess: (created) => {
      showToast('Credit risk assessment completed', 'success')
      setActiveAssessment(created)
      setAnalystNotes('')
      void queryClient.invalidateQueries({ queryKey: ['risk-assessments'] })
    },
    onError: (err) => showToast(extractErrorMessage(err), 'error'),
  })

  const displayAssessment = activeAssessment || assessments[0] || null

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">Credit Risk Assessment Engine</h1>
        <p className="text-xs text-slate-500">
          Evaluate borrower DTI, credit utilization, payment history, defaults, and configurable risk thresholds.
        </p>
      </div>

      {hasPermission('credit_risk:assess') && (
        <div className="bank-card p-4 grid grid-cols-1 md:grid-cols-4 gap-3 items-end">
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">
              Select Borrower
            </label>
            <select
              value={selectedCustomerId}
              onChange={(e) => setSelectedCustomerId(e.target.value)}
              className="bank-input"
            >
              <option value="">Choose customer...</option>
              {customersData?.items.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.customer_code} - {c.full_name}
                </option>
              ))}
            </select>
          </div>
          <div className="md:col-span-2">
            <label className="block text-xs font-medium text-slate-700 mb-1">
              Analyst Notes (Optional)
            </label>
            <input
              type="text"
              value={analystNotes}
              onChange={(e) => setAnalystNotes(e.target.value)}
              placeholder="Underwriting observations..."
              className="bank-input"
            />
          </div>
          <button
            type="button"
            disabled={!selectedCustomerId || assessMutation.isPending}
            onClick={() => assessMutation.mutate()}
            className="bank-btn-primary"
          >
            <ShieldAlert className="h-4 w-4" />
            {assessMutation.isPending ? 'Evaluating...' : 'Run Risk Assessment'}
          </button>
        </div>
      )}

      {displayAssessment && (
        <div className="bank-card p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 pb-3">
            <div>
              <h2 className="text-sm font-semibold text-slate-900">
                Factor Breakdown — Assessment #{displayAssessment.id} (Customer #{displayAssessment.customer_id})
              </h2>
              <p className="text-xs text-slate-500">
                Engine {displayAssessment.engine_version} • Grade {displayAssessment.creditworthiness_grade} • {formatDate(displayAssessment.assessed_at)}
              </p>
            </div>
            <div className="flex items-center gap-3">
              <div className="text-right text-xs">
                <div className="text-slate-500">Risk Score</div>
                <div className="text-lg font-bold tabular-nums">{displayAssessment.risk_score} / 100</div>
              </div>
              <StatusBadge status={displayAssessment.risk_category} />
            </div>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
            <div className="bg-slate-50 p-3 rounded border border-slate-200">
              <div className="text-slate-500">Debt-to-Income (DTI)</div>
              <div className="text-base font-semibold tabular-nums">
                {formatPercent(displayAssessment.dti_ratio)}
              </div>
            </div>
            <div className="bg-slate-50 p-3 rounded border border-slate-200">
              <div className="text-slate-500">Credit Utilization</div>
              <div className="text-base font-semibold tabular-nums">
                {formatPercent(displayAssessment.credit_utilization_ratio)}
              </div>
            </div>
            <div className="bg-slate-50 p-3 rounded border border-slate-200">
              <div className="text-slate-500">Creditworthiness Grade</div>
              <div className="text-base font-semibold">
                {displayAssessment.creditworthiness_grade}
              </div>
            </div>
            <div className="bg-slate-50 p-3 rounded border border-slate-200">
              <div className="text-slate-500">Risk Category</div>
              <div className="mt-0.5">
                <StatusBadge status={displayAssessment.risk_category} />
              </div>
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 text-slate-600 border-b border-slate-200">
                <tr>
                  <th className="px-3 py-2 font-medium">Risk Factor</th>
                  <th className="px-3 py-2 font-medium">Observed Value</th>
                  <th className="px-3 py-2 font-medium">Weight</th>
                  <th className="px-3 py-2 font-medium">Impact Score</th>
                  <th className="px-3 py-2 font-medium">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {displayAssessment.factor_breakdown.map((f, idx) => (
                  <tr key={idx}>
                    <td className="px-3 py-2 font-medium text-slate-800">{f.factor}</td>
                    <td className="px-3 py-2 text-slate-700">{String(f.value)}</td>
                    <td className="px-3 py-2 tabular-nums">{f.weight}</td>
                    <td className="px-3 py-2 tabular-nums font-medium">{f.impact_score}</td>
                    <td className="px-3 py-2"><StatusBadge status={f.status} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Historical Assessments */}
      <div className="bank-card overflow-hidden">
        <div className="border-b border-slate-200 px-4 py-3">
          <h2 className="text-sm font-semibold text-slate-800">Historical Risk Assessments</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-600 border-b border-slate-200">
              <tr>
                <th className="px-4 py-2.5 font-medium">ID</th>
                <th className="px-4 py-2.5 font-medium">Customer ID</th>
                <th className="px-4 py-2.5 font-medium">DTI</th>
                <th className="px-4 py-2.5 font-medium">Utilization</th>
                <th className="px-4 py-2.5 font-medium">Score</th>
                <th className="px-4 py-2.5 font-medium">Category</th>
                <th className="px-4 py-2.5 font-medium text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {isLoading ? (
                <tr>
                  <td colSpan={7} className="px-4 py-6 text-center text-slate-500">Loading...</td>
                </tr>
              ) : (
                assessments.map((a) => (
                  <tr key={a.id} className="hover:bg-slate-50">
                    <td className="px-4 py-2.5 font-medium">#{a.id}</td>
                    <td className="px-4 py-2.5">Customer #{a.customer_id}</td>
                    <td className="px-4 py-2.5 tabular-nums">{formatPercent(a.dti_ratio)}</td>
                    <td className="px-4 py-2.5 tabular-nums">{formatPercent(a.credit_utilization_ratio)}</td>
                    <td className="px-4 py-2.5 tabular-nums font-semibold">{a.risk_score}</td>
                    <td className="px-4 py-2.5"><StatusBadge status={a.risk_category} /></td>
                    <td className="px-4 py-2.5 text-right">
                      <button
                        type="button"
                        onClick={() => setActiveAssessment(a)}
                        className="bank-btn-secondary px-2.5 py-1 text-xs"
                      >
                        Inspect
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
