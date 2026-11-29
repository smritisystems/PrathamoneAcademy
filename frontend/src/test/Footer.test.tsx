/**
 * @file        Footer.test.tsx
 * @project     PrathamOne Academy Coaching Institute Management System
 * @module      frontend.test
 *
 * @author      Jawahar R. Mallah
 * @organization Smritisys & AITDL Networks
 * @client      Prashant Academy Coaching Institute
 * @copyright   Copyright (c) 2026 PrathamOne EduOS
 * @license     Proprietary
 *
 * @version     1.1.0
 * @created     2026-11-04
 * @updated     2026-11-29
 *
 * @description Comprehensive unit and specification tests verifying footer sections, dynamic page title resolution, connection status, user roles, versioning, and AITDL parent branding.
 */

import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { render, screen, act, fireEvent, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import Footer, { resolvePageTitle, resolveBreadcrumbs, FOOTER_COLLAPSED_KEY } from '../components/Footer'
import { useAuthStore } from '../store/authStore'
import { APP_CONFIG, BRANDING_CONFIG } from '../config/appConfig'

describe('Application Footer Specifications', () => {
  let queryClient: QueryClient

  beforeEach(() => {
    localStorage.clear()
    queryClient = new QueryClient({
      defaultOptions: {
        queries: { retry: false, gcTime: 0 },
      },
    })
    useAuthStore.setState({
      token: 'mock-jwt-token',
      user: {
        id: 42,
        username: 'staff.admin',
        email: 'staff.admin@prathamone.com',
        first_name: 'Priya',
        last_name: 'Sharma',
        role: 'admin',
        institution_id: 2,
      },
      selectedInstitutionId: 2,
      selectedAcademicYearId: 1,
    })
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  const renderFooter = (initialPath = '/dashboard') => {
    return render(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter initialEntries={[initialPath]}>
          <Footer />
        </MemoryRouter>
      </QueryClientProvider>
    )
  }

  it('renders Left section with institute name, tenant code, and branch details', () => {
    renderFooter()

    expect(screen.getByText('Your Coaching Institute')).toBeDefined()
    expect(screen.getByText('[EDU001]')).toBeDefined()
    expect(screen.getByText('Branch: Main Branch')).toBeDefined()
    expect(screen.getByText('(MAIN)')).toBeDefined()
  })

  it('renders Center section with dynamically resolved page/menu title', () => {
    renderFooter('/fees')

    const pageTitle = screen.getByTestId('footer-page-title')
    expect(pageTitle.textContent).toBe('Fees & Payments')
  })

  it('correctly resolves academic tabs dynamically without hardcoded labels', () => {
    expect(resolvePageTitle('/academic', '?tab=boards')).toBe('Boards')
    expect(resolvePageTitle('/academic', '?tab=classes')).toBe('Classes / Standards')
    expect(resolvePageTitle('/academic', '?tab=timetable')).toBe('Timetable')
    expect(resolvePageTitle('/academic', '?tab=reports')).toBe('Academic Reports')
    expect(resolvePageTitle('/academic', '')).toBe('Academic Structure')
  })

  it('correctly resolves entity and parameterized routes dynamically', () => {
    expect(resolvePageTitle('/students', '')).toBe('Students')
    expect(resolvePageTitle('/students/add', '')).toBe('Admissions')
    expect(resolvePageTitle('/students/142', '')).toBe('Student Profile')
    expect(resolvePageTitle('/users/5', '')).toBe('User Profile')
    expect(resolvePageTitle('/forms', '')).toBe('Print Forms & KYC')
    expect(resolvePageTitle('/fees/collect/129', '')).toBe('Fee Collection')
    expect(resolvePageTitle('/receipts/RCP-001001', '')).toBe('Fee Receipt')
    expect(resolvePageTitle('/communication/notices', '')).toBe('Notice Board')
    expect(resolvePageTitle('/notices', '')).toBe('Notice Board')
    expect(resolvePageTitle('/communication', '')).toBe('Communication Center')
    expect(resolvePageTitle('/custom-analytics-overview', '')).toBe('Custom Analytics Overview')
  })

  it('correctly resolves hierarchical breadcrumb trails dynamically', () => {
    // 1. Root / Dashboard
    expect(resolveBreadcrumbs('/', '')).toEqual([
      { label: 'Dashboard', to: '/dashboard', isCurrent: true },
    ])

    // 2. Academic structure with tabs
    expect(resolveBreadcrumbs('/academic', '?tab=classes')).toEqual([
      { label: 'Dashboard', to: '/dashboard' },
      { label: 'Academic Structure', to: '/academic' },
      { label: 'Classes / Standards', isCurrent: true },
    ])

    // 3. Nested fee collection
    expect(resolveBreadcrumbs('/fees/collect/129', '')).toEqual([
      { label: 'Dashboard', to: '/dashboard' },
      { label: 'Fees & Payments', to: '/fees' },
      { label: 'Fee Collection', isCurrent: true },
    ])

    // 4. Student profile
    expect(resolveBreadcrumbs('/students/142', '')).toEqual([
      { label: 'Dashboard', to: '/dashboard' },
      { label: 'Students', to: '/students' },
      { label: 'Student Profile', isCurrent: true },
    ])
  })

  it('renders interactive breadcrumbs with clickable ancestor links and current page badge in both collapsed and expanded footers', () => {
    // 1. Expanded footer
    renderFooter('/academic?tab=classes')

    const breadcrumbsNav = screen.getByTestId('footer-breadcrumbs')
    expect(breadcrumbsNav).toBeDefined()

    const dashboardLink = within(breadcrumbsNav).getByRole('link', { name: 'Dashboard' })
    expect(dashboardLink.getAttribute('href')).toBe('/dashboard')

    const academicLink = within(breadcrumbsNav).getByRole('link', { name: 'Academic Structure' })
    expect(academicLink.getAttribute('href')).toBe('/academic')

    const currentBadge = within(breadcrumbsNav).getByTestId('footer-page-title')
    expect(currentBadge.textContent).toBe('Classes / Standards')
  })

  it('renders the software logo, edition, license details link, and verified website', () => {
    renderFooter()

    const footer = screen.getByRole('contentinfo', { name: 'Application Footer' })
    const systemGroup = within(footer).getByTestId('footer-product-system-group')
    const logo = within(systemGroup).getByRole('img', { name: 'PrathamOne EduOS' })
    expect(logo.getAttribute('src')).toBe(BRANDING_CONFIG.assets.softwareLogoSvgUrl)
    expect(within(systemGroup).getByTestId('footer-page-title')).toBeDefined()
    expect(within(systemGroup).getByText('Coaching Institute Edition')).toBeDefined()
    expect(within(systemGroup).getByLabelText('Connection status: Online')).toBeDefined()
    expect(within(systemGroup).getByText(APP_CONFIG.versionDisplay)).toBeDefined()

    const licenseLink = within(systemGroup).getByRole('link', { name: 'Software license details' })
    expect(licenseLink.getAttribute('href')).toBe('/help/version')

    const link = screen.getByRole('link', { name: 'prathamone.com' })
    expect(link).toBeDefined()
    expect(link.getAttribute('href')).toBe('https://prathamone.com')
    expect(link.getAttribute('target')).toBe('_blank')
  })

  it('shows compact product branding and a license details link in the collapsed footer', () => {
    localStorage.setItem(FOOTER_COLLAPSED_KEY, 'true')
    renderFooter()

    const footer = screen.getByRole('contentinfo', { name: 'Application Footer' })
    const systemGroup = within(footer).getByTestId('footer-product-system-group')
    expect(within(systemGroup).getByRole('img', { name: 'PrathamOne EduOS' })).toBeDefined()
    expect(within(systemGroup).getByTestId('footer-page-title')).toBeDefined()
    expect(within(systemGroup).getByText('Coaching Institute Edition')).toBeDefined()
    expect(within(systemGroup).getByLabelText('Connection status: Online')).toBeDefined()
    expect(within(systemGroup).getByText(APP_CONFIG.versionDisplay)).toBeDefined()
    expect(
      within(systemGroup).getByRole('link', { name: 'Software license details' }).getAttribute('href')
    ).toBe('/help/version')
  })

  it('renders Right section with user ID, user role, live status, and actual version v1.0.0', () => {
    renderFooter()

    expect(screen.getByText('UID: #42')).toBeDefined()
    expect(screen.getByText('Role: Admin')).toBeDefined()
    expect(screen.getByText('Online')).toBeDefined()
    expect(screen.getAllByText(APP_CONFIG.versionDisplay).length).toBeGreaterThanOrEqual(1)
  })

  it('renders SmritiSys parent organization and products section in the DOM', () => {
    renderFooter()

    const orgSection = screen.getByTestId('organization-branding')
    expect(orgSection).toBeDefined()

    // Parent organization
    expect(within(orgSection).getByText('SmritiSys')).toBeDefined()
    const companyLink = within(orgSection).getByTitle('Visit SmritiSys website')
    expect(companyLink.getAttribute('href')).toBe('https://smritisys.com')

    // 3 Products inside organization branding
    const prathamLink = within(orgSection).getByRole('link', { name: /^PrathamOne/i })
    expect(prathamLink.getAttribute('href')).toBe('https://prathamone.com')

    const smritiBooksLink = within(orgSection).getByRole('link', { name: /^SmritiBooks/i })
    expect(smritiBooksLink.getAttribute('href')).toBe('https://smritibooks.com')

    const smritiSysLink = within(orgSection).getByTitle('SmritiSys — E-commerce, Inventory & Warehouse Management')
    expect(smritiSysLink.getAttribute('href')).toBe('https://smritisys.com')

    // Sales & Support phone numbers
    const phone1 = within(orgSection).getByRole('link', { name: '9323 023 007' })
    expect(phone1.getAttribute('href')).toBe('tel:9323023007')

    const phone2 = within(orgSection).getByRole('link', { name: '9324 117 007' })
    expect(phone2.getAttribute('href')).toBe('tel:9324117007')
  })

  it('switches Footer software logos between light and dark mode for legible contrast', async () => {
    const { useAppearanceStore } = await import('../store/appearanceStore')
    act(() => {
      useAppearanceStore.setState({ preference: 'dark' })
    })

    const { unmount } = renderFooter()
    const expandedFooter = screen.getByRole('contentinfo', { name: 'Application Footer' })
    const expandedLogo = within(within(expandedFooter).getByTestId('footer-product-system-group')).getByRole('img', {
      name: 'PrathamOne EduOS',
    })
    expect(expandedLogo.getAttribute('src')).toBe(BRANDING_CONFIG.assets.horizontalLogoDarkUrl)
    unmount()

    localStorage.setItem(FOOTER_COLLAPSED_KEY, 'true')
    renderFooter()
    const collapsedFooter = screen.getByRole('contentinfo', { name: 'Application Footer' })
    const collapsedIcon = within(within(collapsedFooter).getByTestId('footer-product-system-group')).getByRole('img', {
      name: 'PrathamOne EduOS',
    })
    expect(collapsedIcon.getAttribute('src')).toBe(BRANDING_CONFIG.assets.softwareIconWhiteSvgUrl)

    act(() => {
      useAppearanceStore.setState({ preference: 'light' })
    })
  })

  it('opens and closes the SmritiSys Ecosystem modal dialog on user interaction', () => {
    renderFooter()

    // Trigger button
    const ecosystemBtn = screen.getByRole('button', { name: /SMRITISYS Ecosystem/i })
    expect(ecosystemBtn).toBeDefined()

    // Open modal
    fireEvent.click(ecosystemBtn)
    expect(screen.getByRole('dialog')).toBeDefined()
    expect(screen.getByText(/SmritiSys Parent Organization & Product Ecosystem/i)).toBeDefined()

    // Close modal
    const closeBtn = screen.getByRole('button', { name: /Close dialog/i })
    fireEvent.click(closeBtn)
    expect(screen.queryByRole('dialog')).toBeNull()
  })

  it('updates live connection indicator when offline and online events trigger', () => {
    renderFooter()

    expect(screen.getByText('Online')).toBeDefined()

    // Trigger offline event
    act(() => {
      window.dispatchEvent(new Event('offline'))
    })
    expect(screen.getByText('Offline')).toBeDefined()

    // Trigger online event
    act(() => {
      window.dispatchEvent(new Event('online'))
    })
    expect(screen.getByText('Online')).toBeDefined()
  })

  it('handles role variations and displays capitalized role', () => {
    useAuthStore.setState({
      user: {
        id: 88,
        username: 'accountant.rahul',
        email: 'rahul@prathamone.com',
        first_name: 'Rahul',
        last_name: 'Verma',
        role: 'accountant',
      },
    })

    renderFooter()

    expect(screen.getByText('UID: #88')).toBeDefined()
    expect(screen.getByText('Role: Accountant')).toBeDefined()
  })

  it('maintains compact styling without horizontal scrollbars or clipping', () => {
    const { container } = renderFooter()

    const footer = container.querySelector('footer')
    expect(footer).toBeDefined()
    expect(footer?.className).toContain('shrink-0')
    expect(footer?.className).toContain('text-[10.5px]')
    expect(footer?.className).not.toContain('overflow-x-auto')
  })

  describe('Collapsible & Expandable Footer Behaviors', () => {
    it('renders expanded content by default on desktop and collapses when clicking Collapse button', () => {
      // Desktop width
      window.innerWidth = 1024
      renderFooter()

      expect(screen.getByTestId('footer-expanded-content')).toBeDefined()
      expect(screen.queryByTestId('footer-collapsed-bar')).toBeNull()

      const collapseBtn = screen.getByTestId('footer-collapse-btn')
      expect(collapseBtn.getAttribute('aria-expanded')).toBe('true')
      expect(collapseBtn.getAttribute('aria-label')).toBe('Collapse footer')

      // Click collapse
      act(() => {
        fireEvent.click(collapseBtn)
      })

      // Collapsed bar is now visible and expanded content is hidden
      expect(screen.getByTestId('footer-collapsed-bar')).toBeDefined()
      expect(screen.queryByTestId('footer-expanded-content')).toBeNull()
      expect(localStorage.getItem(FOOTER_COLLAPSED_KEY)).toBe('true')

      // Expand button is now visible
      const expandBtn = screen.getByTestId('footer-expand-btn')
      expect(expandBtn.getAttribute('aria-expanded')).toBe('false')
      expect(expandBtn.getAttribute('aria-label')).toBe('Expand footer')
    })

    it('expands back when clicking Expand button in collapsed state', () => {
      localStorage.setItem(FOOTER_COLLAPSED_KEY, 'true')
      renderFooter()

      // Initially collapsed
      expect(screen.getByTestId('footer-collapsed-bar')).toBeDefined()
      const expandBtn = screen.getByTestId('footer-expand-btn')

      act(() => {
        fireEvent.click(expandBtn)
      })

      // Expanded content restored
      expect(screen.getByTestId('footer-expanded-content')).toBeDefined()
      expect(screen.queryByTestId('footer-collapsed-bar')).toBeNull()
      expect(localStorage.getItem(FOOTER_COLLAPSED_KEY)).toBe('false')
    })

    it('defaults to collapsed on mobile screens (< 768px) when no preference exists', () => {
      localStorage.removeItem(FOOTER_COLLAPSED_KEY)
      window.innerWidth = 375 // Mobile viewport

      renderFooter()

      // Must be collapsed by default on mobile
      expect(screen.getByTestId('footer-collapsed-bar')).toBeDefined()
      expect(screen.queryByTestId('footer-expanded-content')).toBeNull()

      // Restore desktop viewport
      window.innerWidth = 1024
    })

    it('defaults to expanded on desktop screens (>= 768px) when no preference exists', () => {
      localStorage.removeItem(FOOTER_COLLAPSED_KEY)
      window.innerWidth = 1024 // Desktop viewport

      renderFooter()

      // Must be expanded by default on desktop
      expect(screen.getByTestId('footer-expanded-content')).toBeDefined()
      expect(screen.queryByTestId('footer-collapsed-bar')).toBeNull()
    })

    it('honors saved localStorage preference over screen size default', () => {
      // Saved preference: expanded even on mobile screen
      localStorage.setItem(FOOTER_COLLAPSED_KEY, 'false')
      window.innerWidth = 375

      renderFooter()

      expect(screen.getByTestId('footer-expanded-content')).toBeDefined()

      // Restore
      window.innerWidth = 1024
    })

    it('toggles footer state when user presses Ctrl+Shift+F keyboard shortcut', () => {
      window.innerWidth = 1024
      renderFooter()

      expect(screen.getByTestId('footer-expanded-content')).toBeDefined()

      // Trigger Ctrl+Shift+F
      act(() => {
        window.dispatchEvent(
          new KeyboardEvent('keydown', {
            key: 'F',
            ctrlKey: true,
            shiftKey: true,
          })
        )
      })

      expect(screen.getByTestId('footer-collapsed-bar')).toBeDefined()
      expect(localStorage.getItem(FOOTER_COLLAPSED_KEY)).toBe('true')

      // Trigger Ctrl+Shift+F again to expand
      act(() => {
        window.dispatchEvent(
          new KeyboardEvent('keydown', {
            key: 'F',
            ctrlKey: true,
            shiftKey: true,
          })
        )
      })

      expect(screen.getByTestId('footer-expanded-content')).toBeDefined()
      expect(localStorage.getItem(FOOTER_COLLAPSED_KEY)).toBe('false')
    })

    it('renders the pinned Notice Board quick-action button in both expanded and collapsed footers', () => {
      // Expanded state on desktop
      window.innerWidth = 1024
      renderFooter()
      const noticesBtnExpanded = screen.getByTestId('footer-quick-notices-btn')
      expect(noticesBtnExpanded).toBeDefined()
      expect(noticesBtnExpanded.textContent).toContain('Notices')

      // Collapse the footer
      const collapseBtn = screen.getByTestId('footer-collapse-btn')
      act(() => {
        fireEvent.click(collapseBtn)
      })

      // Collapsed state
      const noticesBtnCollapsed = screen.getByTestId('footer-quick-notices-btn')
      expect(noticesBtnCollapsed).toBeDefined()
      expect(noticesBtnCollapsed.textContent).toContain('Notices')
    })

    it('opens About PrathamOne EduOS popover when version badge is clicked and enforces RBAC on System Integrity link', () => {
      renderFooter()
      const versionBadge = screen.getByTestId('footer-version-badge')
      act(() => {
        fireEvent.click(versionBadge)
      })
      const popover = screen.getByTestId('footer-version-popover')
      expect(popover.textContent).toContain('About PrathamOne EduOS')
      expect(popover.textContent).toContain('Data Vault Schema')
      expect(popover.textContent).toContain(BRANDING_CONFIG.parentOrganization.name)
      expect(popover.textContent).toContain('System Integrity & Recovery')

      // Teacher role should see About popover without admin-only System Integrity & Recovery link
      useAuthStore.setState({
        user: {
          id: 99,
          username: 'teacher.user',
          email: 'teacher@prathamone.com',
          first_name: 'Riya',
          last_name: 'Verma',
          role: 'teacher',
          institution_id: 2,
        },
      })
      renderFooter()
      const badges = screen.getAllByTestId('footer-version-badge')
      act(() => {
        fireEvent.click(badges[badges.length - 1])
      })
      const popovers = screen.getAllByTestId('footer-version-popover')
      const teacherPopover = popovers[popovers.length - 1]
      expect(teacherPopover.textContent).toContain('About PrathamOne EduOS')
      expect(teacherPopover.textContent).not.toContain('System Integrity & Recovery')
    })
  })
})
