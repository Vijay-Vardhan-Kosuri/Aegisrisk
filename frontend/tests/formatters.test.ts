import { describe, it, expect } from 'vitest'
import { formatCurrency, formatPercent } from '../src/utils/formatters'

describe('formatters', () => {
  it('formats INR currency values cleanly', () => {
    expect(formatCurrency(250000)).toContain('2,50,000')
    expect(formatCurrency(null)).toBe('₹0')
  })

  it('formats percentage values with two decimals', () => {
    expect(formatPercent(12.345)).toBe('12.35%')
    expect(formatPercent(undefined)).toBe('0.00%')
  })
})
