import React, { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Download, FileBarChart2 } from 'lucide-react'
import { api, extractErrorMessage } from '../services/api'
import { useAuth } from '../contexts/AuthContext'
import { useToast } from '../contexts/ToastContext'
import { formatDate } from '../utils/formatters'
import type { RiskReport } from '../types'

const REPORT_TYPES = [
  { value: 'loan_portfolio_performance', label: 'Loan Portfolio Performance Report' },
  { value: 'loan_default_prediction', label: 'Loan Default Prediction Report' },
  { value: 'customer_credit_risk', label: 'Customer Credit Risk Report' },
  { value: 'fraud_monitoring', label: 'Fraud Monitoring Report' },
  { value: 'branch_wise_risk', label: 'Branch-Wise Risk Report' },
  { value: 'loan_approval', label: 'Loan Approval Report' },
  { value: 'repayment_analysis', label: 'Repayment Analysis Report' },
  { value: 'non_performing_asset', label: 'Non-Performing Asset (NPA) Report' },
]

export const ReportsPage: React.FC = () => {
  const { hasPermission } = useAuth()
  const { showToast } = useToast()
  const queryClient = useQueryClient()

  const [reportType, setReportType] = useState('loan_portfolio_performance')
  const [periodStart, setPeriodStart] = useState('')
  const [periodEnd, setPeriodEnd] = useState('')
  const [previewRows, setPreviewRows] = useState<Array<Record<string, unknown>>>([])

  const { data: reports = [] } = useQuery({
    queryKey: ['risk-reports'],
    queryFn: async () => (await api.get<RiskReport[]>('/reports')).data,
  })

  const generateMutation = useMutation({
    mutationFn: async () => {
      const payload: Record<string, string> = { report_type: reportType }
      if (periodStart) payload.period_start = periodStart
      if (periodEnd) payload.period_end = periodEnd
      return (
        await api.post<{ report: RiskReport; rows: Array<Record<string, unknown>> }>(
          '/reports/generate',
          payload
        )
      ).data
    },
    onSuccess: (res) => {
      showToast(`Generated report ${res.report.report_code}`, 'success')
      setPreviewRows(res.rows)
      void queryClient.invalidateQueries({ queryKey: ['risk-reports'] })
    },
    onError: (err) => showToast(extractErrorMessage(err), 'error'),
  })

  const handleExport = async (reportId: number, code: string, format: 'csv' | 'xlsx' | 'pdf') => {
    try {
      const res = await api.get(`/reports/${reportId}/export`, {
        params: { format },
        responseType: 'blob',
      })
      const url = window.URL.createObjectURL(new Blob([res.data]))
      const link = document.createElement('a')
      link.href = url
      link.setAttribute('download', `${code}.${format}`)
      document.body.appendChild(link)
      link.click()
      link.remove()
      window.URL.revokeObjectURL(url)
      showToast(`Exported ${code}.${format}`, 'success')
    } catch (err) {
      showToast(extractErrorMessage(err), 'error')
    }
  }

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">Financial Risk Reporting</h1>
        <p className="text-xs text-slate-500">
          Generate database-backed regulatory & risk reports and export to PDF, CSV, or Excel.
        </p>
      </div>

      {hasPermission('reports:generate') && (
        <div className="bank-card p-4 grid grid-cols-1 md:grid-cols-4 gap-3 items-end">
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Report Category</label>
            <select
              value={reportType}
              onChange={(e) => setReportType(e.target.value)}
              className="bank-input"
            >
              {REPORT_TYPES.map((rt) => (
                <option key={rt.value} value={rt.value}>
                  {rt.label}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Period Start</label>
            <input
              type="date"
              value={periodStart}
              onChange={(e) => setPeriodStart(e.target.value)}
              className="bank-input"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Period End</label>
            <input
              type="date"
              value={periodEnd}
              onChange={(e) => setPeriodEnd(e.target.value)}
              className="bank-input"
            />
          </div>
          <button
            type="button"
            onClick={() => generateMutation.mutate()}
            disabled={generateMutation.isPending}
            className="bank-btn-primary"
          >
            <FileBarChart2 className="h-4 w-4" />
            {generateMutation.isPending ? 'Generating...' : 'Generate Report'}
          </button>
        </div>
      )}

      {previewRows.length > 0 && (
        <div className="bank-card overflow-hidden">
          <div className="border-b border-slate-200 px-4 py-3">
            <h2 className="text-sm font-semibold text-slate-800">
              Latest Report Preview ({previewRows.length} rows)
            </h2>
          </div>
          <div className="overflow-x-auto max-h-72">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 text-slate-600 border-b border-slate-200">
                <tr>
                  {Object.keys(previewRows[0]).map((col) => (
                    <th key={col} className="px-3 py-2 font-medium whitespace-nowrap">
                      {col}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {previewRows.slice(0, 20).map((row, idx) => (
                  <tr key={idx}>
                    {Object.values(row).map((val, cIdx) => (
                      <td key={cIdx} className="px-3 py-2 whitespace-nowrap">
                        {String(val ?? '—')}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <div className="bank-card overflow-hidden">
        <div className="border-b border-slate-200 px-4 py-3">
          <h2 className="text-sm font-semibold text-slate-800">Report Generation History</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-600 border-b border-slate-200">
              <tr>
                <th className="px-4 py-2.5 font-medium">Report Code</th>
                <th className="px-4 py-2.5 font-medium">Title</th>
                <th className="px-4 py-2.5 font-medium">Generated At</th>
                <th className="px-4 py-2.5 font-medium text-right">Exports</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {reports.map((r) => (
                <tr key={r.id} className="hover:bg-slate-50">
                  <td className="px-4 py-2.5 font-medium text-slate-900">{r.report_code}</td>
                  <td className="px-4 py-2.5 text-slate-700">{r.title}</td>
                  <td className="px-4 py-2.5 text-slate-600">{formatDate(r.generated_at)}</td>
                  <td className="px-4 py-2.5 text-right space-x-1.5">
                    {hasPermission('reports:export') && (
                      <>
                        <button
                          type="button"
                          onClick={() => void handleExport(r.id, r.report_code, 'pdf')}
                          className="bank-btn-secondary px-2 py-1 text-xs"
                        >
                          <Download className="h-3 w-3" /> PDF
                        </button>
                        <button
                          type="button"
                          onClick={() => void handleExport(r.id, r.report_code, 'csv')}
                          className="bank-btn-secondary px-2 py-1 text-xs"
                        >
                          <Download className="h-3 w-3" /> CSV
                        </button>
                        <button
                          type="button"
                          onClick={() => void handleExport(r.id, r.report_code, 'xlsx')}
                          className="bank-btn-secondary px-2 py-1 text-xs"
                        >
                          <Download className="h-3 w-3" /> Excel
                        </button>
                      </>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
