import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import { StatCard } from '../src/components/StatCard'

describe('StatCard', () => {
  it('displays label, formatted value, and subtext', () => {
    render(
      <StatCard
        label="NPA Ratio"
        value="3.45%"
        subtext="NPA: ₹1,20,000"
        tone="danger"
      />
    )
    expect(screen.getByText('NPA Ratio')).toBeInTheDocument()
    expect(screen.getByText('3.45%')).toBeInTheDocument()
    expect(screen.getByText('NPA: ₹1,20,000')).toBeInTheDocument()
  })
})
