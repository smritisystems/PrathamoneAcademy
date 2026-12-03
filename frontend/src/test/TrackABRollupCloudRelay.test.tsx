/**
 * @file        TrackABRollupCloudRelay.test.tsx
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
 * @created     2026-12-03
 * @updated     2026-12-03
 *
 * @description Tests for Track A AES-GCM off-campus snapshot relay upload and Track B Multi-Branch Director Rollup panel.
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import BranchRollupPanel from '../components/BranchRollupPanel'
import { institutionsApi } from '../api/endpoints'
import { publishEncryptedParentSnapshot } from '../utils/cloudSnapshotRelay'

vi.mock('../api/endpoints', () => ({
  institutionsApi: {
    getBranchRollup: vi.fn(),
    syncLocalBranchDigest: vi.fn(),
    ingestBranchDigest: vi.fn(),
    getBranchRollupConfig: vi.fn(),
    updateBranchRollupConfig: vi.fn(),
    pushBranchDigestToHub: vi.fn(),
  },
}))

describe('Track A Cloud Relay & Track B Multi-Branch Rollup', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('renders BranchRollupPanel KPIs and triggers local branch digest sync', async () => {
    vi.mocked(institutionsApi.getBranchRollup).mockResolvedValue({
      data: {
        institution_id: 1,
        local_digest: {
          institution_id: 1,
          branch_code: 'MAIN',
          branch_name: 'Borivali HQ',
          sync_source: 'local_compute',
          as_of_date: '2026-12-03',
          active_students: 260,
          new_admissions_30d: 18,
          total_fees_collected: 1200000,
          total_fees_pending: 150000,
          today_attendance_pct: 94.2,
          active_staff: 14,
          status: 'live',
        },
        summary: {
          total_branches: 2,
          synced_branches: 2,
          total_active_students: 420,
          total_new_admissions_30d: 28,
          total_fees_collected: 1850000,
          total_fees_pending: 210000,
          avg_attendance_pct: 93.1,
          total_active_staff: 22,
        },
        branches: [
          {
            institution_id: 1,
            branch_code: 'MAIN',
            branch_name: 'Borivali HQ',
            city: 'Mumbai',
            sync_source: 'local_compute',
            as_of_date: '2026-12-03',
            active_students: 260,
            new_admissions_30d: 18,
            total_fees_collected: 1200000,
            total_fees_pending: 150000,
            today_attendance_pct: 94.2,
            active_staff: 14,
            status: 'live',
          },
          {
            institution_id: 1,
            branch_code: 'ANDH',
            branch_name: 'Andheri West',
            city: 'Mumbai',
            sync_source: 'remote_digest',
            as_of_date: '2026-12-03',
            active_students: 160,
            new_admissions_30d: 10,
            total_fees_collected: 650000,
            total_fees_pending: 60000,
            today_attendance_pct: 92.0,
            active_staff: 8,
            status: 'synced',
          },
        ],
      },
    } as any)

    vi.mocked(institutionsApi.syncLocalBranchDigest).mockResolvedValue({
      data: { status: 'success', snapshot: { branch_code: 'MAIN' } },
    } as any)

    vi.mocked(institutionsApi.getBranchRollupConfig).mockResolvedValue({
      data: {
        institution_id: 1,
        hub_url: 'https://hq.institute.com/api/v1/institutions/1/branch-rollup/webhook-ingest',
        auto_sync_enabled: true,
        sync_interval_hours: 6,
        has_hub_secret: true,
        last_push_at: null,
        last_push_status: 'idle',
        last_push_error: null,
      },
    } as any)

    vi.mocked(institutionsApi.updateBranchRollupConfig).mockResolvedValue({
      data: {
        institution_id: 1,
        hub_url: 'https://hq.institute.com/api/v1/institutions/1/branch-rollup/webhook-ingest',
        auto_sync_enabled: true,
        sync_interval_hours: 6,
        has_hub_secret: true,
        last_push_status: 'idle',
      },
    } as any)

    vi.mocked(institutionsApi.pushBranchDigestToHub).mockResolvedValue({
      data: {
        status: 'success',
        pushed_at: '2026-12-03T04:15:00Z',
        branch_code: 'MAIN',
        hub_status_code: 200,
      },
    } as any)

    render(<BranchRollupPanel institutionId={1} />)

    expect(await screen.findByTestId('branch-rollup-panel')).toBeTruthy()
    expect(screen.getByText('420')).toBeTruthy()
    expect(screen.getByText('Borivali HQ')).toBeTruthy()
    expect(screen.getByText('Andheri West')).toBeTruthy()

    fireEvent.click(screen.getByText('Sync This Branch'))
    await waitFor(() => {
      expect(institutionsApi.syncLocalBranchDigest).toHaveBeenCalledWith(1)
    })

    fireEvent.click(screen.getByText('Hub Auto-Sync'))
    expect(await screen.findByTestId('branch-hub-sync-panel')).toBeTruthy()

    fireEvent.click(screen.getByText('Save Hub Config'))
    await waitFor(() => {
      expect(institutionsApi.updateBranchRollupConfig).toHaveBeenCalledOnce()
    })

    fireEvent.click(screen.getByText('Push Live to Hub'))
    await waitFor(() => {
      expect(institutionsApi.pushBranchDigestToHub).toHaveBeenCalledWith(1)
    })
  })

  it('encrypts PDF locally with AES-GCM and keeps decryption key strictly inside URL fragment', async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          ok: true,
          token: 'deadbeef12345678',
          shareUrl: 'https://prathamone.com/shared/?t=deadbeef12345678',
          expiresAt: '2026-12-10T00:00:00Z',
        }),
        { status: 201, headers: { 'Content-Type': 'application/json' } }
      )
    )
    vi.stubGlobal('fetch', fetchMock)

    try {
      const pdfBlob = new Blob([new Uint8Array([37, 80, 68, 70, 45])], { type: 'application/pdf' })
      const res = await publishEncryptedParentSnapshot({
        blob: pdfBlob,
        docType: 'REPORT_CARD',
        filename: 'ReportCard_Aarav.pdf',
        expiresInHours: 168,
      })

      expect(res.shareUrl).toMatch(/^https:\/\/prathamone\.com\/shared\/\?t=deadbeef12345678#k=[A-Za-z0-9_-]+$/)
      expect(fetchMock).toHaveBeenCalledOnce()
      const [, init] = fetchMock.mock.calls[0]
      const bodyStr = String((init as RequestInit).body)
      expect(bodyStr).not.toContain('#k=')
      expect(JSON.parse(bodyStr)).toMatchObject({
        docType: 'REPORT_CARD',
        filename: 'ReportCard_Aarav.pdf',
        mimeType: 'application/pdf',
      })
    } finally {
      vi.unstubAllGlobals()
    }
  })
})
