/**
 * @file        InitialLaunchActivationModal.test.tsx
 * @project     PrathamOne Academy Coaching Institute Management System
 * @module      frontend.test
 *
 * @author      Jawahar R. Mallah
 * @organization Smritisys & AITDL Networks
 * @client      Prashant Academy Coaching Institute
 * @copyright   Copyright (c) 2026 PrathamOne EduOS
 * @license     Proprietary
 *
 * @version     1.0.0
 * @created     2026-11-30
 * @updated     2026-11-30
 *
 * @description Tests for InitialLaunchActivationModal including Existing License (Email & Password) activation tab.
 */

import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import InitialLaunchActivationModal from '../components/InitialLaunchActivationModal'
import { useAuthStore } from '../store/authStore'
import type { LicenseStatusResponse } from '../types'

const {
  customerLoginMock,
  getCustomerReactivationsMock,
  requestCustomerReactivationMock,
  activateMock,
} = vi.hoisted(() => ({
  customerLoginMock: vi.fn(),
  getCustomerReactivationsMock: vi.fn(),
  requestCustomerReactivationMock: vi.fn(),
  activateMock: vi.fn(),
}))

vi.mock('../api/endpoints', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../api/endpoints')>()
  return {
    ...actual,
    licenseApi: {
      ...actual.licenseApi,
      customerLogin: customerLoginMock,
      getCustomerReactivations: getCustomerReactivationsMock,
      requestCustomerReactivation: requestCustomerReactivationMock,
      activate: activateMock,
    },
  }
})

const BASE_LICENSE_STATUS: LicenseStatusResponse = {
  product: 'PrathamOne EduOS',
  mode: 'evaluation',
  rollout_stage: 'enforced',
  document_id: null,
  license_id: null,
  serial_number: null,
  registered_email: null,
  license_model: null,
  license_status: null,
  entitlements: null,
  verification_url: null,
  edition: 'coaching-institute',
  expires_at: null,
  issued_at: null,
  offline_validity_days: 14,
  registration: null,
  installation_id: 'PRATHAM-789F-CEBC-0916-6315',
  hardware_fingerprint: 'PRATHAM-789F-CEBC-0916-6315',
  refresh_status: 'not_activated',
  evaluation_policy: {
    allow_dashboard: true,
    allow_read_only_records: true,
    allow_reports: true,
    allow_backups: true,
    allow_exports: true,
    locked_modules: [],
  },
  error: null,
}

function renderModal(onClose = vi.fn()) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  return {
    onClose,
    ...render(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter>
          <InitialLaunchActivationModal
            isOpen
            onClose={onClose}
            licenseStatus={BASE_LICENSE_STATUS}
          />
        </MemoryRouter>
      </QueryClientProvider>,
    ),
  }
}

describe('InitialLaunchActivationModal', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    sessionStorage.clear()
    useAuthStore.setState({
      token: 'jwt-auth-token',
      user: {
        id: 1,
        username: 'admin',
        email: 'admin@prashant.test',
        first_name: 'Admin',
        last_name: 'User',
        role: 'admin',
        institution_id: 1,
        is_active: true,
        permissions: [],
      },
      selectedInstitutionId: 1,
    })
  })

  it('switches to Existing License (Email & Password) tab and activates an approved license', async () => {
    customerLoginMock.mockResolvedValueOnce({
      data: { ok: true, session_token: 'sess-modal-1', email: 'tejam.prashnat@gmail.com' },
    })
    getCustomerReactivationsMock.mockResolvedValueOnce({
      data: {
        ok: true,
        licenses: [
          { license_id: 1, serial_number: '295675787', edition: 'coaching-institute', seats: 3, activation_count: 1 },
        ],
      },
    })
    requestCustomerReactivationMock.mockResolvedValueOnce({
      data: {
        ok: true,
        id: 'req-modal-approved',
        status: 'approved',
        message: 'Approved.',
      },
    })
    activateMock.mockResolvedValueOnce({
      data: { ok: true, mode: 'active', document_id: 'doc-123' },
    })

    const { onClose } = renderModal()

    const accountTab = screen.getByRole('tab', { name: /existing license \(email & password\)/i })
    fireEvent.click(accountTab)

    expect(screen.getByLabelText('Customer account email')).toBeTruthy()
    expect(screen.getByLabelText('Customer account password')).toBeTruthy()

    fireEvent.change(screen.getByLabelText('Customer account email'), {
      target: { value: 'tejam.prashnat@gmail.com' },
    })
    fireEvent.change(screen.getByLabelText('Customer account password'), {
      target: { value: 'SecretPass123!' },
    })
    fireEvent.click(screen.getByRole('button', { name: /sign in with account/i }))

    await waitFor(() => {
      expect(customerLoginMock).toHaveBeenCalledWith('tejam.prashnat@gmail.com', 'SecretPass123!', undefined)
    })

    const reactivateBtn = await screen.findByRole('button', { name: /reactivate selected license/i })
    fireEvent.click(reactivateBtn)

    await waitFor(() => {
      expect(activateMock).toHaveBeenCalledWith({ reactivation_request_id: 'req-modal-approved' }, undefined)
      expect(onClose).toHaveBeenCalledTimes(1)
    })
  })
})
