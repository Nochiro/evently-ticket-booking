// R09/R11, T56/T57 foundation subset: semantic shell and keyboard entry.
import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import App from './App'
import { mockApi } from './test-fixtures'

beforeEach(() => vi.stubGlobal('fetch', mockApi()))

describe('Evently foundation', () => {
  it('introduces the programme honestly within accessible landmarks', async () => {
    render(<App />)
    expect(within(screen.getByRole('banner')).getByRole('link', { name: 'Evently home' }))
      .toHaveAttribute('href', '/')
    const main = screen.getByRole('main')
    expect(await within(main).findByRole('heading', { level: 1, name: 'Find your next evening out.' }))
      .toBeVisible()
    expect(within(main).getByText('A considered guide to time well spent.'))
      .toBeVisible()
    expect(screen.getByRole('contentinfo')).toBeVisible()
  })

  it('offers skip navigation as the first keyboard stop', async () => {
    const user = userEvent.setup()
    render(<App />)
    await user.tab()
    const skipLink = screen.getByRole('link', { name: 'Skip to content' })
    expect(skipLink).toHaveFocus()
    expect(skipLink).toHaveAttribute('href', '#main-content')
    expect(screen.getByRole('main')).toHaveAttribute('id', 'main-content')
    expect(screen.getByRole('main')).toHaveAttribute('tabindex', '-1')
  })
})
