import '@testing-library/jest-dom/vitest'
import { cleanup } from '@testing-library/react'
import { afterEach, beforeEach, vi } from 'vitest'

beforeEach(() => { window.history.replaceState({}, '', '/login'); window.scrollTo = vi.fn() })
HTMLDialogElement.prototype.showModal = function () { this.setAttribute('open', '') }
HTMLDialogElement.prototype.close = function () { this.removeAttribute('open') }
HTMLElement.prototype.scrollIntoView = vi.fn()
afterEach(() => { cleanup(); vi.unstubAllGlobals(); vi.useRealTimers() })
