import React, { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import {
  BarChart,
  Bar,
  LineChart,
  Line,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from 'recharts'
import { api } from '../services/api'
import { StatCard } from '../components/StatCard'
import { StatusBadge } from '../components/StatusBadge'
import { formatCurrency, formatPercent } from '../utils/formatters'
import type { Branch, DashboardData } from '../types'

const COLORS = ['#1d4ed8', '#0f766e', '#d97706', '#be123c', '#475569']

export const DashboardPage: React.FC = () => {
  const [branchId, setBranchId] = useState<string>('')
  const [loanCategory, setLoanCategory] = useState<string>('')
  const [riskLevel, setRiskLevel] = useState<string>('')
  const [startDate, setStartDate] = useState<string>('')
  const [endDate, setEndDate] = useState<string>('')

  const { data: branches = [] } = useQuery({
    queryKey: ['branches'],
    queryFn: async () => (await api.get<Branch[]>('/branches')).data,
  })

  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ['dashboard', branchId, loanCategory, riskLevel, startDate, endDate],
    queryFn: async () => {
      const params: Record<string, string> = {}
      if (branchId) params.branch_id = branchId
      if (loanCategory) params.loan_category = loanCategory
      if (riskLevel) params.risk_level = riskLevel
      if (startDate) params.start_date = startDate
      if (endDate) params.end_date = endDate
      const res = await api.get<DashboardData>('/dashboard', { params })
      return res.data
    },
  })

  const clearFilters = () => {
    setBranchId('')
    setLoanCategory('')
    setRiskLevel('')
    setStartDate('')
    setEndDate('')
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">
            Executive Risk Dashboard
          </h1>
          <p className="text-xs text-slate-500">
            Real-time portfolio health, lending volume, default risk, and fraud metrics calculated from database records.
          </p>
        </div>
        <button
          type="button"
          onClick={() => void refetch()}
          className="bank-btn-secondary text-xs"
        >
          Refresh Metrics
        </button>
      </div>

      {/* Filters */}
      <div className="bank-card p-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-3 items-end">
        <div>
          <label className="block text-xs font-medium text-slate-600 mb-1">Branch</label>
          <select
            value={branchId}
            onChange={(e) => setBranchId(e.target.value)}
            className="bank-input"
          >
            <option value="">All Authorized Branches</option>
            {branches.map((b) => (
              <option key={b.id} value={b.id}>
                {b.name}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-xs font-medium text-slate-600 mb-1">Loan Category</label>
          <select
            value={loanCategory}
            onChange={(e) => setLoanCategory(e.target.value)}
            className="bank-input"
          >
            <option value="">All Categories</option>
            <option value="Home">Home</option>
            <option value="Personal">Personal</option>
            <option value="Business">Business</option>
            <option value="Auto">Auto</option>
            <option value="Working Capital">Working Capital</option>
          </select>
        </div>
        <div>
          <label className="block text-xs font-medium text-slate-600 mb-1">Risk Level</label>
          <select
            value={riskLevel}
            onChange={(e) => setRiskLevel(e.target.value)}
            className="bank-input"
          >
            <option value="">All Risk Levels</option>
            <option value="Low Risk">Low Risk</option>
            <option value="Moderate Risk">Moderate Risk</option>
            <option value="High Risk">High Risk</option>
            <option value="Very High Risk">Very High Risk</option>
          </select>
        </div>
        <div>
          <label className="block text-xs font-medium text-slate-600 mb-1">From Date</label>
          <input
            type="date"
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
            className="bank-input"
          />
        </div>
        <div>
          <label className="block text-xs font-medium text-slate-600 mb-1">To Date</label>
          <input
            type="date"
            value={endDate}
            onChange={(e) => setEndDate(e.target.value)}
            className="bank-input"
          />
        </div>
        <button type="button" onClick={clearFilters} className="bank-btn-secondary">
          Reset Filters
        </button>
      </div>

      {isLoading ? (
        <div className="bank-card p-8 text-center text-sm text-slate-500">
          Loading financial analytics...
        </div>
      ) : isError || !data ? (
        <div className="bank-card p-8 text-center text-sm text-rose-700">
          Failed to load dashboard metrics. Please verify permissions or backend connectivity.
        </div>
      ) : (
        <>
          {/* KPI Grid */}
          <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-3">
            <StatCard label="Total Applications" value={data.kpis.total_applications} />
            <StatCard
              label="Approved"
              value={data.kpis.approved_applications}
              tone="positive"
            />
            <StatCard
              label="Rejected"
              value={data.kpis.rejected_applications}
              tone="danger"
            />
            <StatCard
              label="Pending Review"
              value={data.kpis.pending_applications}
              tone="warning"
            />
            <StatCard
              label="Total Disbursed"
              value={formatCurrency(data.kpis.total_disbursements)}
            />
            <StatCard
              label="Outstanding Balance"
              value={formatCurrency(data.kpis.outstanding_loan_balance)}
            />
            <StatCard
              label="NPA Ratio"
              value={formatPercent(data.kpis.npa_ratio_pct)}
              subtext={`NPA: ${formatCurrency(data.kpis.npa_amount)}`}
              tone={data.kpis.npa_ratio_pct > 5 ? 'danger' : 'default'}
            />
            <StatCard
              label="Predicted Default Rate"
              value={formatPercent(data.kpis.predicted_default_rate_pct)}
              tone="warning"
            />
            <StatCard
              label="Risk Exposure"
              value={formatCurrency(data.kpis.portfolio_risk_exposure)}
              subtext="High & Very High Risk"
            />
            <StatCard
              label="Open Fraud Alerts"
              value={data.kpis.open_fraud_alerts}
              tone={data.kpis.open_fraud_alerts > 0 ? 'danger' : 'positive'}
            />
            <StatCard
              label="Recovery Performance"
              value={formatPercent(data.kpis.recovery_rate_pct)}
              subtext={`Repaid: ${formatCurrency(data.kpis.repaid_principal)}`}
              tone="positive"
            />
            <StatCard
              label="Overdue Amount"
              value={formatCurrency(data.kpis.overdue_amount)}
              tone={Number(data.kpis.overdue_amount) > 0 ? 'warning' : 'default'}
            />
          </div>

          {/* Charts Row 1 */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <div className="bank-card p-4">
              <h2 className="text-sm font-semibold text-slate-800 mb-3">
                Monthly Loan Application & Decision Trends
              </h2>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.monthly_application_trends}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="month" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Legend wrapperStyle={{ fontSize: 12 }} />
                    <Bar dataKey="approved" name="Approved" fill="#0f766e" />
                    <Bar dataKey="pending" name="Pending" fill="#d97706" />
                    <Bar dataKey="rejected" name="Rejected" fill="#be123c" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="bank-card p-4">
              <h2 className="text-sm font-semibold text-slate-800 mb-3">
                Repayment Performance (Principal & Interest)
              </h2>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={data.repayment_performance}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="month" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Legend wrapperStyle={{ fontSize: 12 }} />
                    <Line
                      type="monotone"
                      dataKey="principal_paid"
                      name="Principal Repaid"
                      stroke="#1d4ed8"
                      strokeWidth={2}
                    />
                    <Line
                      type="monotone"
                      dataKey="interest_paid"
                      name="Interest Collected"
                      stroke="#0f766e"
                      strokeWidth={2}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* Charts Row 2 */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
            <div className="bank-card p-4">
              <h2 className="text-sm font-semibold text-slate-800 mb-3">
                Portfolio Distribution by Product
              </h2>
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={data.portfolio_distribution}
                      dataKey="outstanding"
                      nameKey="category"
                      cx="50%"
                      cy="50%"
                      outerRadius={78}
                      label
                    >
                      {data.portfolio_distribution.map((_, idx) => (
                        <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="bank-card p-4">
              <h2 className="text-sm font-semibold text-slate-800 mb-3">
                Credit Risk Category Distribution
              </h2>
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.risk_category_distribution} layout="vertical">
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis type="number" tick={{ fontSize: 11 }} />
                    <YAxis dataKey="risk_category" type="category" width={105} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="count" name="Borrowers" fill="#1e293b" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="bank-card p-4">
              <h2 className="text-sm font-semibold text-slate-800 mb-3">
                Default Prediction Probability Trend (%)
              </h2>
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={data.default_prediction_trends}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="month" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Line
                      type="monotone"
                      dataKey="avg_default_probability_pct"
                      name="Avg Default Prob %"
                      stroke="#be123c"
                      strokeWidth={2}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* High-Risk Customers Table */}
          <div className="bank-card overflow-hidden">
            <div className="border-b border-slate-200 px-4 py-3">
              <h2 className="text-sm font-semibold text-slate-800">
                High-Risk Customer Watchlist
              </h2>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 text-slate-600 border-b border-slate-200">
                  <tr>
                    <th className="px-4 py-2.5 font-medium">Customer Code</th>
                    <th className="px-4 py-2.5 font-medium">Name</th>
                    <th className="px-4 py-2.5 font-medium">Segment</th>
                    <th className="px-4 py-2.5 font-medium">Internal Score</th>
                    <th className="px-4 py-2.5 font-medium">Risk Classification</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {data.high_risk_customers.length === 0 ? (
                    <tr>
                      <td colSpan={5} className="px-4 py-6 text-center text-slate-500">
                        No high-risk customers in current filter scope.
                      </td>
                    </tr>
                  ) : (
                    data.high_risk_customers.map((c) => (
                      <tr key={c.id} className="hover:bg-slate-50">
                        <td className="px-4 py-2.5 font-medium text-slate-900">
                          {c.customer_code}
                        </td>
                        <td className="px-4 py-2.5 text-slate-700">{c.name}</td>
                        <td className="px-4 py-2.5 text-slate-600">{c.segment}</td>
                        <td className="px-4 py-2.5 tabular-nums font-medium">
                          {c.internal_credit_score}
                        </td>
                        <td className="px-4 py-2.5">
                          <StatusBadge status={c.risk_classification} />
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  )
}
