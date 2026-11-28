/**
 * @file        BackupRestore.test.tsx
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
 * @created     2026-11-28
 * @updated     2026-11-29
 *
 * @description Vitest component tests for the .edu v3 Identity-Bound Encrypted Backup & Restore Wizard.
 */

import { describe, it, expect, beforeEach, vi } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import BackupRestore from '../pages/BackupRestore'
import { backupApi } from '../api/endpoints'

vi.mock('../api/endpoints', async () => {
  const actual = await vi.importActual<typeof import('../api/endpoints')>('../api/endpoints')
  return {
    ...actual,
    backupApi: {
      list: vi.fn(),
      create: vi.fn(),
      inspect: vi.fn(),
      requestEmailOtp: vi.fn(),
      verifyEmailOtp: vi.fn(),
      restore: vi.fn(),
      downloadUrl: vi.fn((fn: string) => `/api/v1/backup/${fn}/download`),
    },
  }
})

describe('BackupRestore (.edu v3 Wizard)', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(backupApi.list).mockResolvedValue({
      data: {
        backups: [
          {
            filename: 'POeduOS_20261128_220000.edu',
            source: 'backups',
            format: 'edu_v3',
            app_version: '1.195.0',
            alembic_head: '063_default_india_network',
            license_hint: 'SMR--****-5678',
            email_hint: 'a***n@academy.edu',
            size_bytes: 2048,
            size_human: '2.0 KB',
            created_at: '2026-11-28T16:30:00Z',
            label: 'manual',
            verified: true,
          },
        ],
      },
    } as any)
  })

  it('displays hints and disables restore when running version < backup version', async () => {
    vi.mocked(backupApi.inspect).mockResolvedValue({
      data: {
        is_v3: true,
        legacy_format: false,
        format_version: '3.0',
        app_version: '1.200.0',
        alembic_head: '064_future',
        created_at: '2026-11-28T16:30:00Z',
        license_hint: 'SMR--****-5678',
        email_hint: 'a***n@academy.edu',
        available_slots: ['license', 'email', 'escrow'],
        auto_unlock_available: false,
        hmac_verified: true,
        can_restore: false,
        version_status: 'upgrade_required',
        requires_alembic_upgrade: false,
        backup_version: '1.200.0',
        running_version: '1.194.2',
        message: 'Upgrade required: update to v1.200.0 or newer.',
      },
    } as any)

    render(
      <MemoryRouter>
        <BackupRestore />
      </MemoryRouter>,
    )

    const vaultBtn = await screen.findByText('POeduOS_20261128_220000.edu')
    fireEvent.click(vaultBtn)

    await waitFor(() => {
      expect(screen.getByText('v1.200.0')).toBeDefined()
      expect(screen.getByText('SMR--****-5678')).toBeDefined()
      expect(screen.getByText('a***n@academy.edu')).toBeDefined()
      expect(screen.getByText(/Restore Blocked — Update Required/i)).toBeDefined()
    })

    const submitBtn = screen.getByRole('button', { name: /Unlock & Restore Database/i }) as HTMLButtonElement
    expect(submitBtn.disabled).toBe(true)
  })

  it('shows 1-click auto-unlock and License/Email OTP tabs cleanly when compatible', async () => {
    vi.mocked(backupApi.inspect).mockResolvedValue({
      data: {
        is_v3: true,
        legacy_format: false,
        format_version: '3.0',
        app_version: '1.194.2',
        alembic_head: '063_default_india_network',
        created_at: '2026-11-28T16:30:00Z',
        license_hint: 'SMR--****-5678',
        email_hint: 'a***n@academy.edu',
        available_slots: ['license', 'email', 'escrow'],
        auto_unlock_available: true,
        hmac_verified: true,
        can_restore: true,
        version_status: 'equal',
        requires_alembic_upgrade: false,
        backup_version: '1.194.2',
        running_version: '1.194.2',
        message: 'Version match verified.',
      },
    } as any)

    render(
      <MemoryRouter>
        <BackupRestore />
      </MemoryRouter>,
    )

    const vaultBtn = await screen.findByText('POeduOS_20261128_220000.edu')
    fireEvent.click(vaultBtn)

    await waitFor(() => {
      expect(screen.getByText(/1-Click License Auto-Unlock Ready/i)).toBeDefined()
      expect(screen.getByRole('button', { name: /1-Click Auto-Unlock & Restore/i })).toBeDefined()
    })
  })
})
