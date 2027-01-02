import React, { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Plus, Eye, Upload, CheckCircle, XCircle, Banknote } from 'lucide-react'
import { api, extractErrorMessage } from '../services/api'
import { useAuth } from '../contexts/AuthContext'
import { useToast } from '../contexts/ToastContext'
import { StatusBadge } from '../components/StatusBadge'
import { Pagination } from '../components/Pagination'
import { Modal } from '../components/Modal'
import { ConfirmDialog } from '../components/ConfirmDialog'
import { formatCurrency, formatDate } from '../utils/formatters'
import type {
  Customer,
  LoanApplication,
  LoanApplicationDetail,
  LoanProduct,
  PaginatedResponse,
} from '../types'

const createLoanSchema = z.object({
  customer_id: z.coerce.number().min(1, 'Customer is required'),
  product_id: z.coerce.number().min(1, 'Product is required'),
  applicant_name: z.string().min(2),
  date_of_birth: z.string().min(4),
  employment_type: z.string().min(2),
  annual_income: z.coerce.number().positive(),
  monthly_income: z.coerce.number().positive(),
  existing_liabilities: z.coerce.number().min(0),
  existing_credit_obligations: z.coerce.number().min(0),
  employment_duration_months: z.coerce.number().min(0),
  requested_amount: z.coerce.number().positive(),
  tenure_months: z.coerce.number().int().min(1).max(480),
  interest_rate: z.coerce.number().min(0).max(50),
  loan_purpose: z.string().min(3),
  submit_immediately: z.boolean().default(true),
})

type CreateLoanForm = z.infer<typeof createLoanSchema>

export const LoanApplicationsPage: React.FC = () => {
  const { hasPermission } = useAuth()
  const { showToast } = useToast()
  const queryClient = useQueryClient()

  const [page, setPage] = useState(1)
  const [statusFilter, setStatusFilter] = useState('')
  const [search, setSearch] = useState('')
  const [createOpen, setCreateOpen] = useState(false)
  const [selectedAppId, setSelectedAppId] = useState<number | null>(null)
  const [noteContent, setNoteContent] = useState('')
  const [decisionOpen, setDecisionOpen] = useState<'Approved' | 'Rejected' | null>(null)
  const [decisionRationale, setDecisionRationale] = useState('')
  const [disburseOpen, setDisburseOpen] = useState(false)
  const [destAccount, setDestAccount] = useState('4589')
  const [repayOpen, setRepayOpen] = useState(false)
  const [repayPrincipal, setRepayPrincipal] = useState('15000')
  const [repayInterest, setRepayInterest] = useState('3500')
  const [docType, setDocType] = useState('Income Proof')
  const [docFile, setDocFile] = useState<File | null>(null)

  const { data: appsData, isLoading } = useQuery({
    queryKey: ['loan-applications', page, statusFilter, search],
    queryFn: async () => {
      const params: Record<string, string | number> = { page, page_size: 12 }
      if (statusFilter) params.status = statusFilter
      if (search) params.search = search
      return (await api.get<PaginatedResponse<LoanApplication>>('/loan-applications', { params })).data
    },
  })

  const { data: products = [] } = useQuery({
    queryKey: ['loan-products'],
    queryFn: async () => (await api.get<LoanProduct[]>('/loan-products')).data,
  })

  const { data: customersData } = useQuery({
    queryKey: ['customers-lookup'],
    queryFn: async () =>
      (await api.get<PaginatedResponse<Customer>>('/customers', { params: { page: 1, page_size: 100 } })).data,
  })

  const { data: detailData, refetch: refetchDetail } = useQuery({
    queryKey: ['loan-application-detail', selectedAppId],
    enabled: selectedAppId !== null,
    queryFn: async () =>
      (await api.get<LoanApplicationDetail>(`/loan-applications/${selectedAppId}`)).data,
  })

  const {
    register,
    handleSubmit,
    setValue,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<CreateLoanForm>({
    resolver: zodResolver(createLoanSchema),
    defaultValues: {
      employment_type: 'Salaried',
      existing_liabilities: 0,
      existing_credit_obligations: 0,
      employment_duration_months: 24,
      tenure_months: 36,
      interest_rate: 11.5,
      submit_immediately: true,
    },
  })

  const onCustomerSelect = (custId: number) => {
    const c = customersData?.items.find((item) => item.id === custId)
    if (!c) return
    setValue('applicant_name', c.full_name)
    setValue('date_of_birth', c.date_of_birth)
    if (c.employment) {
      setValue('employment_type', c.employment.employment_type)
      setValue('annual_income', Number(c.employment.annual_income))
      setValue('monthly_income', Number(c.employment.monthly_income))
      setValue('employment_duration_months', c.employment.employment_duration_months)
    }
    if (c.financial_profile) {
      setValue('existing_liabilities', Number(c.financial_profile.existing_liabilities))
      setValue('existing_credit_obligations', Number(c.financial_profile.monthly_debt_obligations))
    }
  }

  const onCreateSubmit = async (values: CreateLoanForm) => {
    try {
      await api.post('/loan-applications', values)
      showToast('Loan application registered successfully', 'success')
      setCreateOpen(false)
      reset()
      void queryClient.invalidateQueries({ queryKey: ['loan-applications'] })
    } catch (err) {
      showToast(extractErrorMessage(err), 'error')
    }
  }

  const statusMutation = useMutation({
    mutationFn: async ({ id, target_status }: { id: number; target_status: string }) => {
      await api.post(`/loan-applications/${id}/status`, { target_status })
    },
    onSuccess: () => {
      showToast('Application status updated', 'success')
      void queryClient.invalidateQueries({ queryKey: ['loan-applications'] })
      void refetchDetail()
    },
    onError: (err) => showToast(extractErrorMessage(err), 'error'),
  })

  const decisionMutation = useMutation({
    mutationFn: async ({ id, decision, rationale }: { id: number; decision: 'Approved' | 'Rejected'; rationale: string }) => {
      await api.post(`/loan-applications/${id}/decision`, { decision, rationale })
    },
    onSuccess: () => {
      showToast('Decision recorded', 'success')
      setDecisionOpen(null)
      setDecisionRationale('')
      void queryClient.invalidateQueries({ queryKey: ['loan-applications'] })
      void refetchDetail()
    },
    onError: (err) => showToast(extractErrorMessage(err), 'error'),
  })

  const disburseMutation = useMutation({
    mutationFn: async (id: number) => {
      await api.post(`/loan-applications/${id}/disburse`, {
        payment_mode: 'NEFT',
        destination_account_last4: destAccount,
      })
    },
    onSuccess: () => {
      showToast('Loan disbursed and balance initialized', 'success')
      setDisburseOpen(false)
      void queryClient.invalidateQueries({ queryKey: ['loan-applications'] })
      void refetchDetail()
    },
    onError: (err) => showToast(extractErrorMessage(err), 'error'),
  })

  const repayMutation = useMutation({
    mutationFn: async (id: number) => {
      await api.post(`/loan-applications/${id}/repayments`, {
        principal_paid: Number(repayPrincipal),
        interest_paid: Number(repayInterest),
        payment_status: 'Paid',
      })
    },
    onSuccess: () => {
      showToast('Repayment recorded and balance updated', 'success')
      setRepayOpen(false)
      void refetchDetail()
    },
    onError: (err) => showToast(extractErrorMessage(err), 'error'),
  })

  const addNoteMutation = useMutation({
    mutationFn: async (id: number) => {
      await api.post(`/loan-applications/${id}/notes`, {
        note_type: 'Review',
        content: noteContent,
      })
    },
    onSuccess: () => {
      showToast('Review note added', 'success')
      setNoteContent('')
      void refetchDetail()
    },
    onError: (err) => showToast(extractErrorMessage(err), 'error'),
  })

  const uploadDocMutation = useMutation({
    mutationFn: async (id: number) => {
      if (!docFile) throw new Error('Select a file first')
      const formData = new FormData()
      formData.append('document_type', docType)
      formData.append('file', docFile)
      await api.post(`/loan-applications/${id}/documents`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
    },
    onSuccess: () => {
      showToast('Document uploaded', 'success')
      setDocFile(null)
      void refetchDetail()
    },
    onError: (err) => showToast(extractErrorMessage(err), 'error'),
  })

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">Loan Applications</h1>
          <p className="text-xs text-slate-500">
            Register, review, approve, disburse, and track loan repayments across the full lifecycle.
          </p>
        </div>
        {hasPermission('loan_applications:create') && (
          <button
            type="button"
            onClick={() => setCreateOpen(true)}
            className="bank-btn-primary text-xs"
          >
            <Plus className="h-4 w-4" />
            New Loan Application
          </button>
        )}
      </div>

      {/* Filters */}
      <div className="bank-card p-3.5 flex flex-col sm:flex-row gap-3">
        <input
          type="text"
          placeholder="Search application # or applicant..."
          value={search}
          onChange={(e) => {
            setSearch(e.target.value)
            setPage(1)
          }}
          className="bank-input sm:max-w-xs"
        />
        <select
          value={statusFilter}
          onChange={(e) => {
            setStatusFilter(e.target.value)
            setPage(1)
          }}
          className="bank-input sm:max-w-xs"
        >
          <option value="">All Statuses</option>
          {[
            'Draft',
            'Submitted',
            'Under Review',
            'Documents Required',
            'Risk Assessment',
            'Approved',
            'Rejected',
            'Disbursed',
            'Closed',
          ].map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </select>
      </div>

      {/* Table */}
      <div className="bank-card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-600 border-b border-slate-200">
              <tr>
                <th className="px-4 py-3 font-medium">Application #</th>
                <th className="px-4 py-3 font-medium">Applicant</th>
                <th className="px-4 py-3 font-medium">Requested</th>
                <th className="px-4 py-3 font-medium">Tenure / Rate</th>
                <th className="px-4 py-3 font-medium">Applied Date</th>
                <th className="px-4 py-3 font-medium">Status</th>
                <th className="px-4 py-3 font-medium text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {isLoading ? (
                <tr>
                  <td colSpan={7} className="px-4 py-8 text-center text-slate-500">
                    Loading applications...
                  </td>
                </tr>
              ) : !appsData || appsData.items.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-4 py-8 text-center text-slate-500">
                    No loan applications found.
                  </td>
                </tr>
              ) : (
                appsData.items.map((app) => (
                  <tr key={app.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3 font-medium text-slate-900">
                      {app.application_number}
                    </td>
                    <td className="px-4 py-3 text-slate-700">
                      <div>{app.applicant_name}</div>
                      <div className="text-[11px] text-slate-500">{app.employment_type}</div>
                    </td>
                    <td className="px-4 py-3 tabular-nums font-medium">
                      {formatCurrency(app.requested_amount)}
                    </td>
                    <td className="px-4 py-3 tabular-nums text-slate-600">
                      {app.tenure_months}m @ {app.interest_rate}%
                    </td>
                    <td className="px-4 py-3 text-slate-600">
                      {formatDate(app.application_date)}
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge status={app.status} />
                    </td>
                    <td className="px-4 py-3 text-right">
                      <button
                        type="button"
                        onClick={() => setSelectedAppId(app.id)}
                        className="bank-btn-secondary px-2.5 py-1 text-xs"
                      >
                        <Eye className="h-3.5 w-3.5" />
                        Inspect
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
        {appsData && (
          <Pagination
            page={appsData.page}
            totalPages={appsData.total_pages}
            total={appsData.total}
            onPageChange={setPage}
          />
        )}
      </div>

      {/* Create Modal */}
      <Modal
        isOpen={createOpen}
        onClose={() => setCreateOpen(false)}
        title="Register New Loan Application"
      >
        <form onSubmit={handleSubmit(onCreateSubmit)} className="space-y-4 text-xs">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block font-medium text-slate-700 mb-1">Customer</label>
              <select
                {...register('customer_id', {
                  onChange: (e) => onCustomerSelect(Number(e.target.value)),
                })}
                className="bank-input"
              >
                <option value="">Select customer...</option>
                {customersData?.items.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.customer_code} - {c.full_name}
                  </option>
                ))}
              </select>
              {errors.customer_id && (
                <p className="text-rose-600 mt-0.5">{errors.customer_id.message}</p>
              )}
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">Loan Product</label>
              <select {...register('product_id')} className="bank-input">
                <option value="">Select product...</option>
                {products.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name} ({p.base_interest_rate}%)
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">Applicant Name</label>
              <input {...register('applicant_name')} className="bank-input" />
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">Date of Birth</label>
              <input type="date" {...register('date_of_birth')} className="bank-input" />
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">Annual Income (INR)</label>
              <input type="number" {...register('annual_income')} className="bank-input" />
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">Monthly Income (INR)</label>
              <input type="number" {...register('monthly_income')} className="bank-input" />
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">Requested Amount</label>
              <input type="number" {...register('requested_amount')} className="bank-input" />
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">Tenure (Months)</label>
              <input type="number" {...register('tenure_months')} className="bank-input" />
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">Interest Rate (%)</label>
              <input type="number" step="0.01" {...register('interest_rate')} className="bank-input" />
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">Loan Purpose</label>
              <input {...register('loan_purpose')} className="bank-input" />
            </div>
          </div>

          <label className="flex items-center gap-2 text-slate-700">
            <input type="checkbox" {...register('submit_immediately')} />
            Submit application immediately for review
          </label>

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={() => setCreateOpen(false)}
              className="bank-btn-secondary"
            >
              Cancel
            </button>
            <button type="submit" disabled={isSubmitting} className="bank-btn-primary">
              {isSubmitting ? 'Saving...' : 'Create Application'}
            </button>
          </div>
        </form>
      </Modal>

      {/* Detail Modal */}
      <Modal
        isOpen={selectedAppId !== null}
        onClose={() => setSelectedAppId(null)}
        title={detailData ? `Application ${detailData.application_number}` : 'Application Details'}
        maxWidthClass="max-w-4xl"
      >
        {!detailData ? (
          <div className="py-8 text-center text-xs text-slate-500">Loading details...</div>
        ) : (
          <div className="space-y-5 text-xs">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 pb-3">
              <div>
                <div className="text-base font-semibold text-slate-900">
                  {detailData.applicant_name}
                </div>
                <div className="text-slate-500">
                  Requested {formatCurrency(detailData.requested_amount)} for{' '}
                  {detailData.tenure_months} months @ {detailData.interest_rate}%
                </div>
              </div>
              <StatusBadge status={detailData.status} />
            </div>

            {/* Workflow Action Buttons */}
            <div className="flex flex-wrap gap-2">
              {detailData.status === 'Draft' && hasPermission('loan_applications:submit') && (
                <button
                  type="button"
                  onClick={() =>
                    statusMutation.mutate({ id: detailData.id, target_status: 'Submitted' })
                  }
                  className="bank-btn-primary text-xs"
                >
                  Submit Application
                </button>
              )}
              {detailData.status === 'Submitted' && hasPermission('loan_applications:submit') && (
                <button
                  type="button"
                  onClick={() =>
                    statusMutation.mutate({ id: detailData.id, target_status: 'Under Review' })
                  }
                  className="bank-btn-primary text-xs"
                >
                  Move to Under Review
                </button>
              )}
              {detailData.status === 'Under Review' && hasPermission('loan_applications:submit') && (
                <button
                  type="button"
                  onClick={() =>
                    statusMutation.mutate({ id: detailData.id, target_status: 'Risk Assessment' })
                  }
                  className="bank-btn-secondary text-xs"
                >
                  Send to Risk Assessment
                </button>
              )}
              {(detailData.status === 'Under Review' ||
                detailData.status === 'Risk Assessment') &&
                hasPermission('loan_applications:approve') && (
                  <>
                    <button
                      type="button"
                      onClick={() => setDecisionOpen('Approved')}
                      className="bank-btn-primary bg-emerald-700 hover:bg-emerald-800 text-xs"
                    >
                      <CheckCircle className="h-3.5 w-3.5" />
                      Approve Loan
                    </button>
                    <button
                      type="button"
                      onClick={() => setDecisionOpen('Rejected')}
                      className="bank-btn-danger text-xs"
                    >
                      <XCircle className="h-3.5 w-3.5" />
                      Reject Loan
                    </button>
                  </>
                )}
              {detailData.status === 'Approved' && hasPermission('loan_applications:disburse') && (
                <button
                  type="button"
                  onClick={() => setDisburseOpen(true)}
                  className="bank-btn-primary text-xs"
                >
                  <Banknote className="h-3.5 w-3.5" />
                  Disburse Funds
                </button>
              )}
              {detailData.status === 'Disbursed' && hasPermission('loan_repayments:create') && (
                <button
                  type="button"
                  onClick={() => setRepayOpen(true)}
                  className="bank-btn-primary text-xs"
                >
                  Record Repayment
                </button>
              )}
            </div>

            {/* Financial & Balance Summary */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 bg-slate-50 p-3 rounded border border-slate-200">
              <div>
                <div className="text-slate-500">Annual Income</div>
                <div className="font-semibold">{formatCurrency(detailData.annual_income)}</div>
              </div>
              <div>
                <div className="text-slate-500">Monthly Obligations</div>
                <div className="font-semibold">
                  {formatCurrency(detailData.existing_credit_obligations)}
                </div>
              </div>
              <div>
                <div className="text-slate-500">Outstanding Principal</div>
                <div className="font-semibold">
                  {detailData.balance
                    ? formatCurrency(detailData.balance.outstanding_principal)
                    : 'Not Disbursed'}
                </div>
              </div>
              <div>
                <div className="text-slate-500">NPA / Overdue</div>
                <div className="font-semibold">
                  {detailData.balance
                    ? `${detailData.balance.is_npa ? 'YES' : 'No'} (${formatCurrency(
                        detailData.balance.overdue_amount
                      )})`
                    : '—'}
                </div>
              </div>
            </div>

            {/* Documents Upload */}
            {hasPermission('loan_applications:documents') && (
              <div className="border border-slate-200 rounded p-3 space-y-2">
                <div className="font-semibold text-slate-800">
                  Supporting Documents ({detailData.documents.length})
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <select
                    value={docType}
                    onChange={(e) => setDocType(e.target.value)}
                    className="bank-input w-44"
                  >
                    <option value="Income Proof">Income Proof</option>
                    <option value="Identity KYC">Identity KYC</option>
                    <option value="Bank Statement">Bank Statement</option>
                    <option value="Collateral Document">Collateral Document</option>
                  </select>
                  <input
                    type="file"
                    onChange={(e) => setDocFile(e.target.files?.[0] || null)}
                    className="text-xs"
                  />
                  <button
                    type="button"
                    disabled={!docFile || uploadDocMutation.isPending}
                    onClick={() => uploadDocMutation.mutate(detailData.id)}
                    className="bank-btn-secondary text-xs"
                  >
                    <Upload className="h-3.5 w-3.5" />
                    Upload
                  </button>
                </div>
                {detailData.documents.length > 0 && (
                  <ul className="divide-y divide-slate-100">
                    {detailData.documents.map((d) => (
                      <li key={d.id} className="py-1.5 flex justify-between">
                        <span>
                          {d.document_type}: <strong>{d.file_name}</strong>
                        </span>
                        <span className="text-slate-500">{d.verification_status}</span>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            )}

            {/* Internal Review Notes */}
            <div className="border border-slate-200 rounded p-3 space-y-2">
              <div className="font-semibold text-slate-800">
                Internal Review Notes ({detailData.notes.length})
              </div>
              {hasPermission('loan_applications:notes') && (
                <div className="flex gap-2">
                  <input
                    type="text"
                    placeholder="Add review note..."
                    value={noteContent}
                    onChange={(e) => setNoteContent(e.target.value)}
                    className="bank-input flex-1"
                  />
                  <button
                    type="button"
                    disabled={noteContent.trim().length < 2}
                    onClick={() => addNoteMutation.mutate(detailData.id)}
                    className="bank-btn-secondary text-xs"
                  >
                    Add Note
                  </button>
                </div>
              )}
              {detailData.notes.map((n) => (
                <div key={n.id} className="bg-slate-50 rounded p-2 text-slate-700">
                  <span className="font-semibold">[{n.note_type}]</span> {n.content}
                </div>
              ))}
            </div>
          </div>
        )}
      </Modal>

      {/* Decision Modal */}
      <Modal
        isOpen={decisionOpen !== null}
        onClose={() => setDecisionOpen(null)}
        title={`Confirm Loan ${decisionOpen || ''}`}
        maxWidthClass="max-w-md"
      >
        <div className="space-y-3 text-xs">
          <p className="text-slate-600">
            Provide formal underwriting rationale. This decision is permanently recorded with your user ID and timestamp.
          </p>
          <textarea
            rows={3}
            value={decisionRationale}
            onChange={(e) => setDecisionRationale(e.target.value)}
            placeholder="Enter approval or rejection rationale (min 5 characters)..."
            className="bank-input"
          />
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setDecisionOpen(null)}
              className="bank-btn-secondary"
            >
              Cancel
            </button>
            <button
              type="button"
              disabled={decisionRationale.trim().length < 5 || decisionMutation.isPending}
              onClick={() =>
                detailData &&
                decisionOpen &&
                decisionMutation.mutate({
                  id: detailData.id,
                  decision: decisionOpen,
                  rationale: decisionRationale,
                })
              }
              className={decisionOpen === 'Rejected' ? 'bank-btn-danger' : 'bank-btn-primary'}
            >
              Confirm {decisionOpen}
            </button>
          </div>
        </div>
      </Modal>

      {/* Disbursement Confirm */}
      <ConfirmDialog
        isOpen={disburseOpen}
        title="Disburse Approved Loan"
        message={`Disburse approved principal to account ending in ${destAccount}?`}
        confirmLabel="Disburse Funds"
        isLoading={disburseMutation.isPending}
        onConfirm={() => detailData && disburseMutation.mutate(detailData.id)}
        onCancel={() => setDisburseOpen(false)}
      />

      {/* Repayment Modal */}
      <Modal
        isOpen={repayOpen}
        onClose={() => setRepayOpen(false)}
        title="Record Loan Repayment"
        maxWidthClass="max-w-md"
      >
        <div className="space-y-3 text-xs">
          <div>
            <label className="block font-medium text-slate-700 mb-1">Principal Paid (INR)</label>
            <input
              type="number"
              value={repayPrincipal}
              onChange={(e) => setRepayPrincipal(e.target.value)}
              className="bank-input"
            />
          </div>
          <div>
            <label className="block font-medium text-slate-700 mb-1">Interest Paid (INR)</label>
            <input
              type="number"
              value={repayInterest}
              onChange={(e) => setRepayInterest(e.target.value)}
              className="bank-input"
            />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setRepayOpen(false)} className="bank-btn-secondary">
              Cancel
            </button>
            <button
              type="button"
              onClick={() => detailData && repayMutation.mutate(detailData.id)}
              className="bank-btn-primary"
            >
              Save Repayment
            </button>
          </div>
        </div>
      </Modal>
    </div>
  )
}
