/**
 * @file        InstallAppLanQr.test.tsx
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
 * @description Tests for Campus Wi-Fi LAN QR setup card on /install and parent WhatsApp sharing inside ReportCardModal.
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import InstallApp from '../pages/InstallApp'
import ReportCardModal from '../components/ReportCardModal'
import { helpApi, communicationApi } from '../api/endpoints'

vi.mock('qrcode', () => ({
  default: {
    toDataURL: vi.fn().mockResolvedValue('data:image/png;base64,MOCK_QR_DATA'),
  },
}))

vi.mock('../hooks/usePWA', () => ({
  usePWA: () => ({
    isInstallable: true,
    isInstalled: false,
    platform: 'chrome',
    installApp: vi.fn().mockResolvedValue(true),
    isOffline: false,
  }),
}))

vi.mock('../config/branding', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../config/branding')>()
  return {
    ...actual,
    useBranding: () => ({
      appName: 'PrathamOne EduOS',
      academyName: 'Prashant Academy',
      tagline: 'Excellence Center',
      assets: { appIconUrl: '/logo.png' },
    }),
  }
})

vi.mock('../components/common', () => ({
  ContextualHelpButton: () => <button type="button">Install Help</button>,
}))

vi.mock('../api/endpoints', () => ({
  helpApi: {
    getLanAccess: vi.fn(),
    downloadLanCaCert: vi.fn(),
  },
  examinationsApi: {
    getReportCard: vi.fn(),
  },
  communicationApi: {
    shareDocument: vi.fn(),
    sendMessage: vi.fn(),
  },
}))

describe('Campus Wi-Fi LAN QR Onboarding & Report Card Sharing', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('renders Campus Wi-Fi LAN QR Setup Card and switches/copies LAN URL', async () => {
    vi.mocked(helpApi.getLanAccess).mockResolvedValue({
      data: {
        runtime_target: 'desktop',
        scheme: 'https',
        port: 2026,
        lan_ips: ['192.168.1.45'],
        lan_urls: [
          {
            label: 'Campus Wi-Fi IPv4',
            host: '192.168.1.45',
            base_url: 'https://192.168.1.45:2026',
            install_url: 'https://192.168.1.45:2026/install',
          },
          {
            label: 'Local Network Alias',
            host: 'prathamone.local',
            base_url: 'https://prathamone.local:2026',
            install_url: 'https://prathamone.local:2026/install',
          },
        ],
        primary_base_url: 'https://192.168.1.45:2026',
        primary_install_url: 'https://192.168.1.45:2026/install',
        ca_cert_available: true,
        ca_cert_filename: 'Smritisys_AITDL_Local_CA.cer',
        ca_cert_download_endpoint: '/api/v1/help/lan-ca-cert',
        multi_device_steps: ['Connect to Wi-Fi', 'Scan QR code'],
      },
    } as any)

    const writeText = vi.fn().mockResolvedValue(undefined)
    Object.assign(navigator, { clipboard: { writeText } })

    render(
      <MemoryRouter>
        <InstallApp />
      </MemoryRouter>
    )

    expect(await screen.findByTestId('campus-lan-qr-card')).toBeTruthy()
    await waitFor(() => {
      expect(screen.getByAltText('Campus Wi-Fi Setup QR Code').getAttribute('src')).toBe(
        'data:image/png;base64,MOCK_QR_DATA'
      )
    })

    expect(screen.getByText('Trust Cert (.cer)')).toBeTruthy()
    fireEvent.click(screen.getByText('Copy LAN URL'))
    await waitFor(() => {
      expect(writeText).toHaveBeenCalledWith('https://192.168.1.45:2026/install')
    })
  })

  it('opens ShareModal with parent phone from ReportCardModal', async () => {
    vi.mocked(communicationApi.shareDocument).mockResolvedValue({
      data: {
        status: 'success',
        token: 'tok-rep-1',
        share_url: '/shared-doc/tok-rep-1',
        expires_at: '2026-12-10T00:00:00Z',
        whatsapp_share_url: 'https://wa.me/919876543210?text=test',
        document_type: 'REPORT_CARD',
        record_id: 101,
      },
    } as any)

    render(
      <ReportCardModal
        isOpen={true}
        onClose={vi.fn()}
        initialData={{
          student: {
            id: 101,
            admission_number: 'ADM-101',
            full_name: 'Aarav Sharma',
            standard_name: '10th SSC',
            division_name: 'Morning A',
            roll_number: '12',
            guardian_name: 'Rajesh Sharma',
            guardian_phone: '9876543210',
          },
          examination: {
            id: 5,
            name: 'Unit Test 1',
            exam_type: 'Periodic',
          },
          institution: {
            name: 'Prashant Academy',
            short_name: 'PA',
            tagline: 'Excellence',
          },
          subjects: [],
          summary: {
            total_max_marks: 100,
            total_obtained: 92,
            percentage: 92,
            grade: 'A+',
            result: 'PASS',
            class_rank: '1 / 40',
            total_candidates: 40,
          },
        }}
      />
    )

    const shareBtn = screen.getByRole('button', { name: /Share \/ WhatsApp/i })
    fireEvent.click(shareBtn)

    await waitFor(() => {
      expect(communicationApi.shareDocument).toHaveBeenCalledWith(
        expect.objectContaining({
          document_type: 'REPORT_CARD',
          record_id: 101,
          recipient_phone: '9876543210',
        })
      )
    })
  })
})
