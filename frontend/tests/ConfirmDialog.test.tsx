import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { ConfirmDialog } from '../src/components/ConfirmDialog'

describe('ConfirmDialog', () => {
  it('invokes onConfirm and onCancel handlers', () => {
    const onConfirm = vi.fn()
    const onCancel = vi.fn()

    render(
      <ConfirmDialog
        isOpen={true}
        title="Confirm Loan Approval"
        message="Proceed with formal approval?"
        confirmLabel="Approve"
        onConfirm={onConfirm}
        onCancel={onCancel}
      />
    )

    expect(screen.getByText('Confirm Loan Approval')).toBeInTheDocument()
    fireEvent.click(screen.getByText('Approve'))
    expect(onConfirm).toHaveBeenCalledTimes(1)

    fireEvent.click(screen.getByText('Cancel'))
    expect(onCancel).toHaveBeenCalledTimes(1)
  })
})
