import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { Pagination } from '../src/components/Pagination'

describe('Pagination', () => {
  it('disables Prev on first page and triggers Next on click', () => {
    const onPageChange = vi.fn()
    render(<Pagination page={1} totalPages={3} total={36} onPageChange={onPageChange} />)

    expect(screen.getByText('Prev').closest('button')).toBeDisabled()
    const nextBtn = screen.getByText('Next').closest('button')
    expect(nextBtn).not.toBeDisabled()

    if (nextBtn) fireEvent.click(nextBtn)
    expect(onPageChange).toHaveBeenCalledWith(2)
  })
})
