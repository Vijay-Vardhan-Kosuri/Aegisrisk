import React, { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { AlertTriangle, Radar } from 'lucide-react'
import { api, extractErrorMessage } from '../services/api'
import { useAuth } from '../contexts/AuthContext'
import { useToast } from '../contexts/ToastContext'
import { StatusBadge } from '../components/StatusBadge'
import { Pagination } from '../components/Pagination'
import { Modal } from '../components/Modal'
import { formatDate } from '../utils/formatters'
import type { FraudAlert, PaginatedResponse } from '../types'

export const FraudMonitoringPage: React.FC = () => {
  const { hasPermission } = useAuth()
  const { showToast } = useToast()
  const queryClient = useQueryClient()

  const [page, setPage] = useState(1)
  const [statusFilter, setStatusFilter] = useState('')
  const [selectedAlert, setSelectedAlert] = useState<FraudAlert | null>(null)
  const [newStatus, setNewStatus] = useState('Under Investigation')
  const [findings, setFindings] = useState('')

  const { data, isLoading } = useQuery({
    queryKey: ['fraud-alerts', page, statusFilter],
    queryFn: async () => {
      const params: Record<string, string | number> = { page, page_size: 12 }
      if (statusFilter) params.status = statusFilter
      return (await api.get<PaginatedResponse<FraudAlert>>('/fraud-alerts', { params })).data
    },
  })

  const scanMutation = useMutation({
    mutationFn: async () => {
      return (await api.post<FraudAlert[]>('/fraud-alerts/scan', {})).data
    },
    onSuccess: (created) => {
      showToast(`Fraud scan complete: ${created.length} new alert(s) generated`, 'info')
      void queryClient.invalidateQueries({ queryKey: ['fraud-alerts'] })
    },
    onError: (err) => showToast(extractErrorMessage(err), 'error'),
  })

  const updateMutation = useMutation({
    mutationFn: async () => {
      if (!selectedAlert) return
      await api.post(`/fraud-alerts/${selectedAlert.id}/status`, {
        new_status: newStatus,
        findings,
      })
    },
    onSuccess: () => {
      showToast('Investigation status updated', 'success')
      setSelectedAlert(null)
      setFindings('')
      void queryClient.invalidateQueries({ queryKey: ['fraud-alerts'] })
    },
    onError: (err) => showToast(extractErrorMessage(err), 'error'),
  })

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">
            Fraud Pattern Monitoring & Investigations
          </h1>
          <p className="text-xs text-slate-500">
            Configurable rule engine detecting duplicate identifiers, income anomalies, and unusual application velocity.
          </p>
        </div>
        {hasPermission('fraud_alerts:detect') && (
          <button
            type="button"
            onClick={() => scanMutation.mutate()}
            disabled={scanMutation.isPending}
            className="bank-btn-primary text-xs"
          >
            <Radar className="h-4 w-4" />
            {scanMutation.isPending ? 'Scanning...' : 'Run Fraud Pattern Scan'}
          </button>
        )}
      </div>

      <div className="bank-card p-3.5 flex gap-3">
        <select
          value={statusFilter}
          onChange={(e) => {
            setStatusFilter(e.target.value)
            setPage(1)
          }}
          className="bank-input sm:max-w-xs"
        >
          <option value="">All Alert Statuses</option>
          {['New', 'Under Investigation', 'Escalated', 'Confirmed', 'False Positive', 'Resolved'].map(
            (s) => (
              <option key={s} value={s}>
                {s}
              </option>
            )
          )}
        </select>
      </div>

      <div className="bank-card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-600 border-b border-slate-200">
              <tr>
                <th className="px-4 py-3 font-medium">Alert Code</th>
                <th className="px-4 py-3 font-medium">Rule Triggered</th>
                <th className="px-4 py-3 font-medium">Fraud Score</th>
                <th className="px-4 py-3 font-medium">Severity</th>
                <th className="px-4 py-3 font-medium">Status</th>
                <th className="px-4 py-3 font-medium">Detected</th>
                <th className="px-4 py-3 font-medium text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {isLoading ? (
                <tr>
                  <td colSpan={7} className="px-4 py-8 text-center text-slate-500">
                    Loading alerts...
                  </td>
                </tr>
              ) : !data || data.items.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-4 py-8 text-center text-slate-500">
                    No fraud alerts found.
                  </td>
                </tr>
              ) : (
                data.items.map((a) => (
                  <tr key={a.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3 font-medium text-slate-900">{a.alert_code}</td>
                    <td className="px-4 py-3">
                      <div className="font-medium text-slate-800">{a.rule_name}</div>
                      <div className="text-[11px] text-slate-500">{a.description}</div>
                    </td>
                    <td className="px-4 py-3 tabular-nums font-semibold">{a.fraud_score}</td>
                    <td className="px-4 py-3"><StatusBadge status={a.severity} /></td>
                    <td className="px-4 py-3"><StatusBadge status={a.status} /></td>
                    <td className="px-4 py-3 text-slate-600">{formatDate(a.detected_at)}</td>
                    <td className="px-4 py-3 text-right">
                      {hasPermission('fraud_alerts:investigate') && (
                        <button
                          type="button"
                          onClick={() => {
                            setSelectedAlert(a)
                            setNewStatus(a.status)
                          }}
                          className="bank-btn-secondary px-2.5 py-1 text-xs"
                        >
                          <AlertTriangle className="h-3.5 w-3.5" />
                          Investigate
                        </button>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
        {data && (
          <Pagination
            page={data.page}
            totalPages={data.total_pages}
            total={data.total}
            onPageChange={setPage}
          />
        )}
      </div>

      <Modal
        isOpen={selectedAlert !== null}
        onClose={() => setSelectedAlert(null)}
        title={selectedAlert ? `Investigate ${selectedAlert.alert_code}` : 'Investigate'}
        maxWidthClass="max-w-lg"
      >
        {selectedAlert && (
          <div className="space-y-4 text-xs">
            <div className="bg-slate-50 p-3 rounded border border-slate-200 space-y-1">
              <div className="font-semibold text-slate-900">{selectedAlert.rule_name}</div>
              <div className="text-slate-600">{selectedAlert.description}</div>
              <pre className="mt-2 text-[11px] text-slate-700 overflow-x-auto">
                {JSON.stringify(selectedAlert.evidence, null, 2)}
              </pre>
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">Update Status</label>
              <select
                value={newStatus}
                onChange={(e) => setNewStatus(e.target.value)}
                className="bank-input"
              >
                {['New', 'Under Investigation', 'Escalated', 'Confirmed', 'False Positive', 'Resolved'].map(
                  (s) => (
                    <option key={s} value={s}>
                      {s}
                    </option>
                  )
                )}
              </select>
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">
                Investigation Findings
              </label>
              <textarea
                rows={3}
                value={findings}
                onChange={(e) => setFindings(e.target.value)}
                placeholder="Document verification steps and outcome..."
                className="bank-input"
              />
            </div>
            <div className="flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setSelectedAlert(null)}
                className="bank-btn-secondary"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={findings.trim().length < 3 || updateMutation.isPending}
                onClick={() => updateMutation.mutate()}
                className="bank-btn-primary"
              >
                Save Investigation
              </button>
            </div>
          </div>
        )}
      </Modal>
    </div>
  )
}
