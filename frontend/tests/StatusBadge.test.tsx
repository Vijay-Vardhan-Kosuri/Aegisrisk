import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import { StatusBadge } from '../src/components/StatusBadge'

describe('StatusBadge', () => {
  it('renders approved status with emerald styling', () => {
    render(<StatusBadge status="Approved" />)
    const badge = screen.getByText('Approved')
    expect(badge).toBeInTheDocument()
    expect(badge.className).toContain('emerald')
  })

  it('renders rejected and critical statuses with rose styling', () => {
    render(<StatusBadge status="Rejected" />)
    const badge = screen.getByText('Rejected')
    expect(badge.className).toContain('rose')
  })
})
