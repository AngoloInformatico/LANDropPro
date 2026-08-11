import { describe, expect, it } from 'vitest'
import { createClientId } from './utils'

describe('createClientId', () => {
  it('usa randomUUID quando disponibile', () => {
    expect(createClientId({ randomUUID: () => 'uuid-mobile' })).toBe('uuid-mobile')
  })

  it('genera un identificatore anche senza randomUUID', () => {
    const first = createClientId({})
    const second = createClientId(null)
    expect(first).toMatch(/^landrop-/)
    expect(second).toMatch(/^landrop-/)
    expect(second).not.toBe(first)
  })
})
