import React, { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { UserPlus, Eye } from 'lucide-react'
import { api, extractErrorMessage } from '../services/api'
import { useAuth } from '../contexts/AuthContext'
import { useToast } from '../contexts/ToastContext'
import { StatusBadge } from '../components/StatusBadge'
import { Pagination } from '../components/Pagination'
import { Modal } from '../components/Modal'
import { formatCurrency } from '../utils/formatters'
import type { Branch, Customer, PaginatedResponse } from '../types'

const customerSchema = z.object({
  branch_id: z.coerce.number().min(1),
  first_name: z.string().min(1),
  last_name: z.string().min(1),
  date_of_birth: z.string().min(4),
  email: z.string().email(),
  phone: z.string().min(7),
  pan_number: z.string().optional(),
  address_line1: z.string().min(3),
  city: z.string().min(2),
  state: z.string().min(2),
  postal_code: z.string().min(3),
  segment: z.string().default('Retail'),
  employment_type: z.string().default('Salaried'),
  annual_income: z.coerce.number().positive(),
  monthly_income: z.coerce.number().positive(),
  monthly_debt_obligations: z.coerce.number().min(0),
  total_available_credit: z.coerce.number().min(0),
  outstanding_credit: z.coerce.number().min(0),
})

type CustomerForm = z.infer<typeof customerSchema>

export const CustomersPage: React.FC = () => {
  const { hasPermission } = useAuth()
  const { showToast } = useToast()
  const queryClient = useQueryClient()

  const [page, setPage] = useState(1)
  const [search, setSearch] = useState('')
  const [riskFilter, setRiskFilter] = useState('')
  const [createOpen, setCreateOpen] = useState(false)
  const [selectedCustomer, setSelectedCustomer] = useState<Customer | null>(null)

  const { data: branches = [] } = useQuery({
    queryKey: ['branches'],
    queryFn: async () => (await api.get<Branch[]>('/branches')).data,
  })

  const { data, isLoading } = useQuery({
    queryKey: ['customers', page, search, riskFilter],
    queryFn: async () => {
      const params: Record<string, string | number> = { page, page_size: 12 }
      if (search) params.search = search
      if (riskFilter) params.risk_classification = riskFilter
      return (await api.get<PaginatedResponse<Customer>>('/customers', { params })).data
    },
  })

  const {
    register,
    handleSubmit,
    reset,
    formState: { isSubmitting },
  } = useForm<CustomerForm>({
    resolver: zodResolver(customerSchema),
    defaultValues: {
      segment: 'Retail',
      employment_type: 'Salaried',
      monthly_debt_obligations: 12000,
      total_available_credit: 300000,
      outstanding_credit: 60000,
    },
  })

  const onCreate = async (values: CustomerForm) => {
    try {
      await api.post('/customers', {
        branch_id: values.branch_id,
        first_name: values.first_name,
        last_name: values.last_name,
        date_of_birth: values.date_of_birth,
        email: values.email,
        phone: values.phone,
        pan_number: values.pan_number || undefined,
        address_line1: values.address_line1,
        city: values.city,
        state: values.state,
        postal_code: values.postal_code,
        segment: values.segment,
        kyc_verified: true,
        employment: {
          employment_type: values.employment_type,
          annual_income: values.annual_income,
          monthly_income: values.monthly_income,
          employment_duration_months: 24,
          income_verified: true,
        },
        financial_profile: {
          monthly_debt_obligations: values.monthly_debt_obligations,
          existing_liabilities: values.monthly_debt_obligations * 12,
          total_available_credit: values.total_available_credit,
          outstanding_credit: values.outstanding_credit,
        },
      })
      showToast('Customer registered successfully', 'success')
      setCreateOpen(false)
      reset()
      void queryClient.invalidateQueries({ queryKey: ['customers'] })
    } catch (err) {
      showToast(extractErrorMessage(err), 'error')
    }
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">Customer Directory</h1>
          <p className="text-xs text-slate-500">
            Manage borrower profiles, employment verification, financial liabilities, and risk classifications.
          </p>
        </div>
        {hasPermission('customers:create') && (
          <button
            type="button"
            onClick={() => setCreateOpen(true)}
            className="bank-btn-primary text-xs"
          >
            <UserPlus className="h-4 w-4" />
            Register Customer
          </button>
        )}
      </div>

      <div className="bank-card p-3.5 flex flex-col sm:flex-row gap-3">
        <input
          type="text"
          placeholder="Search customer code, name, or email..."
          value={search}
          onChange={(e) => {
            setSearch(e.target.value)
            setPage(1)
          }}
          className="bank-input sm:max-w-xs"
        />
        <select
          value={riskFilter}
          onChange={(e) => {
            setRiskFilter(e.target.value)
            setPage(1)
          }}
          className="bank-input sm:max-w-xs"
        >
          <option value="">All Risk Classifications</option>
          <option value="Low Risk">Low Risk</option>
          <option value="Moderate Risk">Moderate Risk</option>
          <option value="High Risk">High Risk</option>
          <option value="Very High Risk">Very High Risk</option>
        </select>
      </div>

      <div className="bank-card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-600 border-b border-slate-200">
              <tr>
                <th className="px-4 py-3 font-medium">Code</th>
                <th className="px-4 py-3 font-medium">Borrower</th>
                <th className="px-4 py-3 font-medium">Segment</th>
                <th className="px-4 py-3 font-medium">Annual Income</th>
                <th className="px-4 py-3 font-medium">Internal Score</th>
                <th className="px-4 py-3 font-medium">Risk Class</th>
                <th className="px-4 py-3 font-medium text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {isLoading ? (
                <tr>
                  <td colSpan={7} className="px-4 py-8 text-center text-slate-500">
                    Loading customers...
                  </td>
                </tr>
              ) : !data || data.items.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-4 py-8 text-center text-slate-500">
                    No customers found.
                  </td>
                </tr>
              ) : (
                data.items.map((c) => (
                  <tr key={c.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3 font-medium text-slate-900">{c.customer_code}</td>
                    <td className="px-4 py-3">
                      <div className="font-medium text-slate-800">{c.full_name}</div>
                      <div className="text-[11px] text-slate-500">{c.city}, {c.state}</div>
                    </td>
                    <td className="px-4 py-3 text-slate-600">{c.segment}</td>
                    <td className="px-4 py-3 tabular-nums">
                      {c.employment ? formatCurrency(c.employment.annual_income) : '—'}
                    </td>
                    <td className="px-4 py-3 tabular-nums font-semibold">
                      {c.internal_credit_score}
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge status={c.risk_classification} />
                    </td>
                    <td className="px-4 py-3 text-right">
                      <button
                        type="button"
                        onClick={() => setSelectedCustomer(c)}
                        className="bank-btn-secondary px-2.5 py-1 text-xs"
                      >
                        <Eye className="h-3.5 w-3.5" />
                        Profile
                      </button>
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
        isOpen={createOpen}
        onClose={() => setCreateOpen(false)}
        title="Register New Customer"
      >
        <form onSubmit={handleSubmit(onCreate)} className="space-y-3 text-xs">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block font-medium text-slate-700 mb-1">Branch</label>
              <select {...register('branch_id')} className="bank-input">
                <option value="">Select branch...</option>
                {branches.map((b) => (
                  <option key={b.id} value={b.id}>{b.name}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">Segment</label>
              <select {...register('segment')} className="bank-input">
                <option value="Retail">Retail</option>
                <option value="Salaried">Salaried</option>
                <option value="SME">SME</option>
                <option value="HNI">HNI</option>
              </select>
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">First Name</label>
              <input {...register('first_name')} className="bank-input" />
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">Last Name</label>
              <input {...register('last_name')} className="bank-input" />
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">Date of Birth</label>
              <input type="date" {...register('date_of_birth')} className="bank-input" />
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">Email</label>
              <input type="email" {...register('email')} className="bank-input" />
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">Phone</label>
              <input {...register('phone')} className="bank-input" />
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">PAN Number</label>
              <input {...register('pan_number')} className="bank-input" />
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">Address</label>
              <input {...register('address_line1')} className="bank-input" />
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">City</label>
              <input {...register('city')} className="bank-input" />
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">State</label>
              <input {...register('state')} className="bank-input" />
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">Postal Code</label>
              <input {...register('postal_code')} className="bank-input" />
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">Annual Income</label>
              <input type="number" {...register('annual_income')} className="bank-input" />
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">Monthly Income</label>
              <input type="number" {...register('monthly_income')} className="bank-input" />
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-3">
            <button type="button" onClick={() => setCreateOpen(false)} className="bank-btn-secondary">
              Cancel
            </button>
            <button type="submit" disabled={isSubmitting} className="bank-btn-primary">
              {isSubmitting ? 'Registering...' : 'Save Customer'}
            </button>
          </div>
        </form>
      </Modal>

      <Modal
        isOpen={selectedCustomer !== null}
        onClose={() => setSelectedCustomer(null)}
        title={selectedCustomer ? `${selectedCustomer.full_name} (${selectedCustomer.customer_code})` : 'Customer'}
      >
        {selectedCustomer && (
          <div className="grid grid-cols-2 gap-3 text-xs">
            <div><span className="text-slate-500">Email:</span> {selectedCustomer.email}</div>
            <div><span className="text-slate-500">Phone:</span> {selectedCustomer.phone}</div>
            <div><span className="text-slate-500">PAN:</span> {selectedCustomer.pan_number || '—'}</div>
            <div><span className="text-slate-500">Internal Score:</span> {selectedCustomer.internal_credit_score}</div>
            <div><span className="text-slate-500">Employment:</span> {selectedCustomer.employment?.employment_type || '—'}</div>
            <div><span className="text-slate-500">Monthly Debt:</span> {formatCurrency(selectedCustomer.financial_profile?.monthly_debt_obligations)}</div>
            <div><span className="text-slate-500">Available Credit:</span> {formatCurrency(selectedCustomer.financial_profile?.total_available_credit)}</div>
            <div><span className="text-slate-500">Outstanding Credit:</span> {formatCurrency(selectedCustomer.financial_profile?.outstanding_credit)}</div>
          </div>
        )}
      </Modal>
    </div>
  )
}
