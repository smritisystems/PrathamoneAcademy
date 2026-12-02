/**
 * @file        Sidebar.tsx
 * @project     PrathamOne Academy Coaching Institute Management System
 * @module      frontend.components
 *
 * @author      Jawahar R. Mallah
 * @organization Smritisys & AITDL Networks
 * @client      Prashant Academy Coaching Institute
 * @copyright   Copyright (c) 2026 PrathamOne EduOS
 * @license     Proprietary
 *
 * @version     1.0.0
 * @created     2026-11-03
 * @updated     2026-12-03
 *
 * @description Collapsible multi-state sidebar navigation supporting expanded, icon-rail, and mobile drawer modes.
 */

import { useState, useEffect, useRef, useMemo } from 'react'
import { NavLink, useNavigate, useLocation } from 'react-router-dom'
import {
  LayoutDashboard, FolderTree, Users, UserPlus, ClipboardList, Award, CreditCard, CalendarDays,
  BookOpen, BarChart2, Shield, LogOut, GraduationCap, ChevronDown, ChevronRight,
  Settings, FileSpreadsheet, PanelLeftClose, PanelLeftOpen, X, EyeOff, Printer, Download,
  Briefcase, Terminal, MessageSquare, GitBranch, DollarSign, Layers, FlaskConical, Lock,
  Search, Sliders, Pin, RotateCcw, Folder, Compass, Star, Eye, Plus, FileCheck, HardDrive, HelpCircle, Presentation, KeyRound, TrendingUp
} from 'lucide-react'
import { useAuthStore, isUserSysAdmin, isUserAdmin, hasPermission } from '../store/authStore'
import { useSidebarStore } from '../store/sidebarStore'
import { useNavigationStore } from '../store/navigationStore'
import { CANONICAL_MODULE_REGISTRY, getAuthorizedModules, getModuleById, getPathLicenseModuleKey } from '../config/modules'
import { useLicenseModules } from '../hooks/useLicenseModules'
import { useBranding, useLiveVersionDisplay } from '../config/branding'
import { authApi } from '../api/endpoints'
import { isAppearancePreference, useAppearanceStore } from '../store/appearanceStore'
import SoftwareBrandLogo from './common/SoftwareBrandLogo'

interface NavItem {
  to: string
  label: string
  icon: React.ComponentType<{ className?: string }>
}

const mainNavItems: NavItem[] = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/catalogue', label: 'Master Catalogues', icon: FolderTree },
]

const getSubItemsForModule = (moduleId: string) => {
  const mod = getModuleById(moduleId)
  return mod ? mod.subItems.map((s) => ({ to: s.to, label: s.label })) : []
}

const academicSubItems = getSubItemsForModule('academic')
const crmSubItems = getSubItemsForModule('crm')
const feesSubItems = getSubItemsForModule('fees')
const expensesSubItems = getSubItemsForModule('expenses')
const budgetingSubItems = getSubItemsForModule('budgeting')
const examSubItems = getSubItemsForModule('examinations')
const attendanceSubItems = getSubItemsForModule('attendance')
const teachersSubItems = getSubItemsForModule('teachers')
const studentsSubItems = getSubItemsForModule('students')
const staffSubItems = getSubItemsForModule('staff')
const homeworkSubItems = getSubItemsForModule('homework')
const coursesSubItems = getSubItemsForModule('courses')
const communicationSubItems = getSubItemsForModule('communication')
const formsSubItems = getSubItemsForModule('forms')
const housekeepingSubItems = getSubItemsForModule('housekeeping')

const SECONDARY_MODULE_IDS = [
  'teachers',
  'staff',
  'teacher_payroll',
  'attendance',
  'examinations',
  'fees',
  'expenses',
  'budgeting',
  'homework',
  'planning',
  'eduboard',
  'courses',
  'reports',
  'forms',
  'communication',
  'import_export',
  'install',
  'users',
  'releases',
  'training',
  'housekeeping',
  'settings',
  'help',
]

const secondaryNavItems: NavItem[] = SECONDARY_MODULE_IDS.map((id) => {
  const mod = getModuleById(id)
  return {
    to: mod?.defaultPath || `/${id}`,
    label: mod?.label || id,
    icon: mod?.icon || HelpCircle,
  }
})

export default function Sidebar() {
  const { user, logout } = useAuthStore()
  const appearancePreference = useAppearanceStore((state) => state.preference)
  const setAppearancePreference = useAppearanceStore((state) => state.setPreference)
  const isInstitutionAdmin = (user?.role || '').toLowerCase() === 'admin'
  const branding = useBranding()
  const {
    desktopState,
    mobileOpen,
    academicOpen,
    setAcademicOpen,
    crmOpen,
    setCrmOpen,
    feesOpen,
    setFeesOpen,
    budgetingOpen,
    setBudgetingOpen,
    examinationsOpen,
    setExaminationsOpen,
    attendanceOpen,
    setAttendanceOpen,
    teachersOpen,
    setTeachersOpen,
    studentsOpen,
    setStudentsOpen,
    toggleCollapse,
    setDesktopState,
    expandSidebar,
    closeMobile,
    toggleAcademicOpen,
    toggleCrmOpen,
    toggleFeesOpen,
    toggleBudgetingOpen,
    toggleExaminationsOpen,
    toggleAttendanceOpen,
    toggleTeachersOpen,
    toggleStudentsOpen,
    staffOpen,
    setStaffOpen,
    toggleStaffOpen,
    coursesOpen,
    setCoursesOpen,
    toggleCoursesOpen,
    communicationOpen,
    setCommunicationOpen,
    toggleCommunicationOpen,
    formsOpen,
    setFormsOpen,
    toggleFormsOpen,
    housekeepingOpen,
    setHousekeepingOpen,
    toggleHousekeepingOpen,
  } = useSidebarStore()

  const navigate = useNavigate()
  const location = useLocation()
  const liveVersionDisplay = useLiveVersionDisplay()
  const [isMobile, setIsMobile] = useState(false)
  const sidebarRef = useRef<HTMLElement>(null)
  const mobileCloseButtonRef = useRef<HTMLButtonElement>(null)
  const isMobileDrawerOpen = isMobile && mobileOpen

  // Track viewport width for responsive mobile drawer detection
  useEffect(() => {
    const handleResize = () => {
      const mobileViewport = window.innerWidth < 768
      setIsMobile(mobileViewport)
      if (!mobileViewport) closeMobile()
    }
    handleResize()
    window.addEventListener('resize', handleResize)
    return () => window.removeEventListener('resize', handleResize)
  }, [closeMobile])

  useEffect(() => {
    const sidebar = sidebarRef.current
    if (!sidebar) return

    if (isMobile && !mobileOpen) {
      sidebar.setAttribute('inert', '')
    } else {
      sidebar.removeAttribute('inert')
    }
  }, [isMobile, mobileOpen])

  // Close mobile drawer on route navigation
  const prevLocationRef = useRef(location.pathname + location.search)
  useEffect(() => {
    if (prevLocationRef.current !== location.pathname + location.search) {
      prevLocationRef.current = location.pathname + location.search
      closeMobile()
    }
  }, [location.pathname, location.search, closeMobile])

  // Keep the mobile drawer modal while open and return focus to its trigger on close.
  useEffect(() => {
    if (!mobileOpen) return

    const previouslyFocused = document.activeElement instanceof HTMLElement ? document.activeElement : null
    const drawer = sidebarRef.current
    const focusableSelector = [
      'a[href]',
      'button:not([disabled])',
      'input:not([disabled]):not([type="hidden"])',
      'select:not([disabled])',
      'textarea:not([disabled])',
      '[tabindex]:not([tabindex="-1"])',
    ].join(',')
    const focusables = () => Array.from(
      drawer?.querySelectorAll<HTMLElement>(focusableSelector) || [],
    ).filter((element) => element.getAttribute('aria-hidden') !== 'true')

    if (isMobileDrawerOpen) {
      (mobileCloseButtonRef.current || drawer)?.focus()
    }

    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && mobileOpen) {
        e.preventDefault()
        closeMobile()
        return
      }

      if (!isMobileDrawerOpen || e.key !== 'Tab') return

      const elements = focusables()
      if (elements.length === 0) {
        e.preventDefault()
        drawer?.focus()
        return
      }

      const first = elements[0]
      const last = elements[elements.length - 1]
      if (e.shiftKey && (document.activeElement === first || !drawer?.contains(document.activeElement))) {
        e.preventDefault()
        last.focus()
      } else if (!e.shiftKey && (document.activeElement === last || !drawer?.contains(document.activeElement))) {
        e.preventDefault()
        first.focus()
      }
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => {
      window.removeEventListener('keydown', handleKeyDown)
      if (isMobileDrawerOpen && window.innerWidth < 768 && previouslyFocused?.isConnected) {
        previouslyFocused.focus()
      }
    }
  }, [mobileOpen, isMobileDrawerOpen, closeMobile])

  const [logoLoadFailed, setLogoLoadFailed] = useState(false)
  useEffect(() => {
    setLogoLoadFailed(false)
  }, [branding.assets.logoUrl])
  const hasValidLogo = !!branding.assets.logoUrl && !logoLoadFailed

  const handleLogout = () => {
    void authApi.logout().catch(() => {})
    logout()
    navigate('/login')
  }

  const isAcademicActive =
    location.pathname.startsWith('/academic') ||
    location.pathname.startsWith('/standards') ||
    location.pathname.startsWith('/batches') ||
    location.pathname.startsWith('/subjects') ||
    false ||
    location.pathname.startsWith('/boards') ||
    location.pathname.startsWith('/timetable') ||
    location.pathname.startsWith('/boards') ||
    location.pathname.startsWith('/timetable')

  const isStudentsActive =
    location.pathname === '/students' ||
    location.pathname.startsWith('/students/')

  const isStudentsSubActive = (to: string) => {
    if (to === '/students/overview') {
      return (location.pathname === '/students' || location.pathname === '/students/overview') && !location.search
    }
    if (to === '/students/admission') {
      return location.pathname === '/students/admission' || location.pathname === '/students/add'
    }
    return location.pathname === to || (location.pathname === '/students' && location.search.includes(to.replace('/students/', '')))
  }

const isStaffActive = location.pathname.startsWith('/staff')
  const isStaffSubActive = (to: string) => {
    if (to === '/staff/overview' || to === '/staff') {
      return (location.pathname === '/staff' || location.pathname === '/staff/overview') && !location.search
    }
    return location.pathname === to || (location.pathname === '/staff' && location.search.includes(to.replace('/staff/', '')))
  }

  const isCoursesActive = location.pathname.startsWith('/courses')
  const isCoursesSubActive = (to: string) => {
    if (to === '/courses/overview' || to === '/courses') {
      return (location.pathname === '/courses' || location.pathname === '/courses/overview') && !location.search
    }
    return location.pathname === to || (location.pathname === '/courses' && location.search.includes(to.replace('/courses/', '')))
  }

  const isCommunicationActive = location.pathname.startsWith('/communication')
  const isCommunicationSubActive = (to: string) => {
    if (to === '/communication/overview' || to === '/communication') {
      return (location.pathname === '/communication' || location.pathname === '/communication/overview') && !location.search
    }
    if (to === '/communication/broadcasts') {
      return location.pathname === '/communication/broadcasts' || location.pathname === '/communication/compose'
    }
    if (to === '/communication/gateways') {
      return location.pathname === '/communication/gateways' || location.pathname === '/communication/diagnostics'
    }
    return location.pathname === to || (location.pathname === '/communication' && location.search.includes(to.replace('/communication/', '')))
  }

  const isFormsActive = location.pathname.startsWith('/forms') || location.pathname.startsWith('/forms-documents')
  const isFormsSubActive = (to: string) => {
    if (to === '/forms/overview' || to === '/forms') {
      return (location.pathname === '/forms' || location.pathname === '/forms/overview' || location.pathname === '/forms-documents') && !location.search
    }
    return location.pathname === to || (location.pathname === '/forms' && location.search.includes(to.replace('/forms/', '')))
  }

  const canAccessHousekeeping =
    isUserSysAdmin(user) || isUserAdmin(user) || hasPermission(user, 'system:housekeeping')

  const isHousekeepingActive = location.pathname.startsWith('/housekeeping')
  const isHousekeepingSubActive = (to: string) => {
    if (to === '/housekeeping') {
      return (location.pathname === '/housekeeping' || location.pathname === '/housekeeping/overview') && !location.search
    }
    return location.pathname === to || (location.pathname === '/housekeeping' && location.search.includes(to.replace('/housekeeping/', '')))
  }

  const isTeachersActive = location.pathname.startsWith('/teachers') || location.pathname === '/teacher-management'
  const isTeachersSubActive = (to: string) => {
    if (to === '/teachers/overview' || to === '/teachers') {
      return (location.pathname === '/teachers' || location.pathname === '/teachers/overview' || location.pathname === '/teacher-management') && !location.search
    }
    return location.pathname === to || (location.pathname === '/teachers' && location.search.includes(to.replace('/teachers/', '')))
  }

  const isAttendanceActive = location.pathname.startsWith('/attendance')
  const isAttendanceSubActive = (to: string) => {
    if (to === '/attendance/overview' || to === '/attendance') {
      return (location.pathname === '/attendance' || location.pathname === '/attendance/overview') && !location.search
    }
    return location.pathname === to || (location.pathname === '/attendance' && location.search.includes(to.replace('/attendance/', '')))
  }

  const isExaminationsActive = location.pathname.startsWith('/examinations')

  const isExamSubActive = (subTo: string) => {
    if (subTo === '/examinations/overview') {
      return (
        (location.pathname === '/examinations' || location.pathname === '/examinations/overview') &&
        (!location.search || location.search === '' || location.search.includes('tab=overview'))
      )
    }
    const tabName = subTo.replace('/examinations/', '')
    return (
      location.pathname === subTo ||
      (location.pathname === '/examinations' && location.search.includes(`tab=${tabName}`))
    )
  }

  const isFeesActive =
    location.pathname.startsWith('/fees') ||
    location.pathname.startsWith('/receipts') ||
    location.pathname.startsWith('/payments')

  const isFeesSubActive = (subTo: string) => {
    if (subTo === '/fees/overview') {
      return (
        (location.pathname === '/fees' || location.pathname === '/fees/overview') &&
        (!location.search || location.search === '' || location.search.includes('tab=overview'))
      )
    }
    if (subTo === '/payments') {
      return location.pathname.startsWith('/payments') || location.pathname.startsWith('/receipts')
    }
    const tabName = subTo.replace('/fees/', '')
    return (
      location.pathname === subTo ||
      location.pathname.startsWith(`${subTo}/`) ||
      (location.pathname === '/fees' && location.search.includes(`tab=${tabName}`)) ||
      (subTo === '/fees/structures' && (location.pathname === '/fees/plans' || location.search.includes('tab=plans'))) ||
      (subTo === '/fees/invoicing' && (location.pathname === '/fees/register' || location.search.includes('tab=register'))) ||
      (subTo === '/fees/collection' && (
        location.pathname === '/fees/collect' ||
        location.pathname.startsWith('/fees/collect/') ||
        location.search.includes('tab=collect') ||
        location.search.includes('tab=collection')
      )) ||
      (subTo === '/fees/reports' && location.search.includes('tab=reports'))
    )
  }

  const isBudgetingActive =
    location.pathname.startsWith('/finance/budgets') ||
    location.pathname.startsWith('/finance/variance') ||
    location.pathname.startsWith('/finance/forecasts')

  const isBudgetingSubActive = (subTo: string) =>
    location.pathname === subTo || location.pathname.startsWith(`${subTo}/`)

  const isCrmActive =
    location.pathname.startsWith('/leads') ||
    location.pathname.startsWith('/crm')

  const isCrmSubActive = (subTo: string) => {
    if (subTo === '/leads') {
      return (
        (location.pathname === '/leads' || location.pathname === '/crm') &&
        (!location.search || location.search === '' || location.search === '?view=pipeline')
      )
    }
    if (subTo.includes('?view=')) {
      const viewParam = subTo.split('?view=')[1]
      return (
        (location.pathname === '/leads' || location.pathname === '/crm') &&
        location.search.includes(`view=${viewParam}`)
      )
    }
    if (subTo.includes('?tab=')) {
      const tabParam = subTo.split('?tab=')[1]
      return (
        (location.pathname === '/leads' || location.pathname === '/crm') &&
        location.search.includes(`tab=${tabParam}`)
      )
    }
    if (subTo.includes('?category=')) {
      const catParam = subTo.split('?category=')[1]
      return (
        location.pathname.startsWith('/reports') &&
        location.search.includes(`category=${catParam}`)
      )
    }
    return location.pathname + location.search === subTo
  }

  // Auto-expand the active section accordion based on current route
  useEffect(() => {
    if (isAcademicActive) setAcademicOpen(true)
    if (isStudentsActive) setStudentsOpen(true)
    if (isCrmActive) setCrmOpen(true)
    if (isTeachersActive) setTeachersOpen(true)
    if (isStaffActive) setStaffOpen(true)
    if (isAttendanceActive) setAttendanceOpen(true)
    if (isExaminationsActive) setExaminationsOpen(true)
    if (isFeesActive) setFeesOpen(true)
    if (isBudgetingActive) setBudgetingOpen(true)
    if (isCoursesActive) setCoursesOpen(true)
    if (isCommunicationActive) setCommunicationOpen(true)
    if (isFormsActive) setFormsOpen(true)
    if (isHousekeepingActive) setHousekeepingOpen(true)
  }, [
    isAcademicActive,
    isStudentsActive,
    isCrmActive,
    isTeachersActive,
    isStaffActive,
    isAttendanceActive,
    isExaminationsActive,
    isFeesActive,
    isBudgetingActive,
    isCoursesActive,
    isCommunicationActive,
    isFormsActive,
    isHousekeepingActive,
    setAcademicOpen,
    setStudentsOpen,
    setCrmOpen,
    setTeachersOpen,
    setStaffOpen,
    setAttendanceOpen,
    setExaminationsOpen,
    setFeesOpen,
    setBudgetingOpen,
    setCoursesOpen,
    setCommunicationOpen,
    setFormsOpen,
    setHousekeepingOpen,
  ])

  const isCollapsed = !isMobile && desktopState === 'collapsed'
  const isHidden = !isMobile && desktopState === 'hidden'

  const {
    navigationMode,
    setNavigationMode,
    pinnedItems,
    hiddenItems,
    customGroups,
    openCustomizer,
    openSearch,
    activeHybridTab,
    setActiveHybridTab,
  } = useNavigationStore()

  const { isModuleEnabled } = useLicenseModules()
  const authorizedModules = useMemo(() => getAuthorizedModules(user), [user])
  const authorizedDefaultPaths = useMemo(
    () => new Set(authorizedModules.map((m) => m.defaultPath)),
    [authorizedModules]
  )
  const moduleMap = useMemo(() => new Map(authorizedModules.map((m) => [m.id, m])), [authorizedModules])

  const renderPinnedItem = (itemId: string, inGroup = false) => {
    let to = ''
    let label = itemId
    let badge = ''
    let IconComp: any = LayoutDashboard

    const rootMod = moduleMap.get(itemId)
    if (rootMod) {
      to = rootMod.defaultPath
      label = rootMod.label
      IconComp = rootMod.icon
    } else {
      for (const m of authorizedModules) {
        const sub = m.subItems.find((s) => s.id === itemId)
        if (sub) {
          to = sub.to
          label = sub.label
          badge = m.label
          IconComp = m.icon
          break
        }
      }
    }

    if (!to) return null

    const isActive = location.pathname === to || (to !== '/dashboard' && location.pathname.startsWith(to))
    const isLicenseLocked = !isModuleEnabled(getPathLicenseModuleKey(to))

    return (
      <div key={itemId} className={`relative group ${isCollapsed ? 'w-full flex justify-center' : ''}`}>
        <NavLink
          to={to}
          aria-label={label}
          style={isActive ? { backgroundColor: branding.colors.primary } : undefined}
          className={`flex items-center ${
            isCollapsed ? 'w-11 h-11 justify-center' : inGroup ? 'gap-2.5 px-3 py-1.5 pl-6' : 'gap-3 px-3 py-2'
          } rounded-xl font-medium transition-all focus:outline-none focus:ring-2 focus:ring-primary-500 ${
            isActive
              ? 'text-white shadow-md'
              : isLicenseLocked
              ? 'text-slate-500 hover:bg-slate-800/60 hover:text-slate-300'
              : 'text-slate-300 hover:bg-slate-800/80 hover:text-white'
          }`}
        >
          <IconComp className="w-4 h-4 flex-shrink-0" />
          {!isCollapsed && (
            <div className="flex items-center justify-between flex-1 min-w-0">
              <span className="truncate">{label}</span>
              <span className="flex items-center gap-1 ml-1 shrink-0">
                {isLicenseLocked && <Lock className="w-3 h-3 text-amber-400" aria-label="Upgrade required" />}
                {badge && (
                  <span className="text-[9px] px-1.5 py-0.2 bg-slate-800 text-slate-400 rounded font-medium truncate">
                    {badge}
                  </span>
                )}
              </span>
            </div>
          )}
        </NavLink>

        {isCollapsed && (
          <div
            role="tooltip"
            className="absolute left-full ml-3 top-1/2 -translate-y-1/2 px-2.5 py-1.5 bg-slate-900 text-white text-xs font-semibold rounded-lg shadow-xl border border-slate-700 whitespace-nowrap opacity-0 group-hover:opacity-100 group-focus-within:opacity-100 transition-opacity duration-150 pointer-events-none z-50"
          >
            {label} {badge ? `(${badge})` : ''}
          </div>
        )}
      </div>
    )
  }

  const renderMyMenuSection = () => {
    const groupedItemIds = new Set(customGroups.flatMap((g) => g.items))
    const ungroupedPinned = pinnedItems.filter((id) => !groupedItemIds.has(id))

    return (
      <div className="space-y-1 w-full">
        {/* Render Custom Groups */}
        {customGroups.map((grp) => {
          if (grp.items.length === 0) return null
          return (
            <div key={grp.id} className="space-y-0.5 pt-1">
              {!isCollapsed && (
                <div className="px-3 py-1 text-[10px] font-bold text-slate-400 uppercase tracking-wider flex items-center gap-1.5">
                  <Folder className="w-3 h-3 text-primary-400" />
                  <span className="truncate">{grp.name}</span>
                </div>
              )}
              {grp.items.map((itId) => renderPinnedItem(itId, true))}
            </div>
          )
        })}

        {/* Render Ungrouped Pinned Items */}
        {ungroupedPinned.map((itId) => renderPinnedItem(itId, false))}

        {pinnedItems.length === 0 && (
          <div className="px-4 py-8 text-center text-slate-400">
            <Sliders className="w-8 h-8 mx-auto mb-2 text-slate-500" />
            <p className="text-xs font-bold text-slate-300">My Menu is Empty</p>
            <p className="text-[11px] text-slate-400 mt-1">Pin your frequently used modules for faster access</p>
            {!isCollapsed && (
              <button
                type="button"
                onClick={() => openCustomizer()}
                className="mt-3 px-3 py-1.5 rounded-xl bg-primary-600 hover:bg-primary-700 text-white text-xs font-bold shadow-xs inline-flex items-center gap-1.5"
              >
                <Plus className="w-3.5 h-3.5" />
                <span>Add Shortcuts</span>
              </button>
            )}
          </div>
        )}
      </div>
    )
  }

  // Student Portal Sidebar
  if (user?.role === 'student') {
    return (
      <>
        {/* Mobile Backdrop */}
        {mobileOpen && (
          <div
            className="fixed inset-0 bg-slate-950/70 backdrop-blur-sm z-40 md:hidden transition-opacity duration-300"
            onClick={closeMobile}
            aria-hidden="true"
          />
        )}

        <aside
          id="app-sidebar"
          ref={sidebarRef}
          role={isMobileDrawerOpen ? 'dialog' : 'navigation'}
          aria-modal={isMobileDrawerOpen ? true : undefined}
          aria-label="Student Navigation"
          aria-hidden={isMobile && !mobileOpen ? true : undefined}
          tabIndex={-1}
          className={`
            bg-[#0f172a] text-white flex flex-col shadow-2xl border-r border-slate-800 transition-all duration-300 ease-in-out z-50
            fixed inset-y-0 left-0 md:static md:translate-x-0 h-full md:h-full shrink-0
            ${mobileOpen ? 'translate-x-0' : '-translate-x-full md:translate-x-0'}
            ${
              isMobile
                ? 'w-72'
                : isHidden
                ? 'w-0 border-r-0 overflow-hidden opacity-0 pointer-events-none'
                : isCollapsed
                ? 'w-20'
                : 'w-64'
            }
          `}
        >
          {/* Header */}
          <div
            className={`px-4 py-4 border-b border-slate-800 flex items-center ${
              isCollapsed ? 'justify-center' : 'justify-between'
            }`}
          >
            <div className="flex items-center gap-3 min-w-0">
              <div
                className="w-9 h-9 rounded-xl bg-white p-1 shadow-md shadow-black/25 ring-1 ring-white/20 flex-shrink-0 flex items-center justify-center overflow-hidden"
              >
                {hasValidLogo ? (
                  <img
                    src={branding.assets.logoUrl}
                    alt={branding.academyName}
                    onError={() => setLogoLoadFailed(true)}
                    className="w-full h-full object-contain rounded-lg [filter:drop-shadow(0_1px_2px_rgba(0,0,0,0.12))]"
                  />
                ) : (
                  <div className="w-full h-full bg-primary-600 rounded-lg flex items-center justify-center font-bold text-xs text-white">
                    {branding.monogram}
                  </div>
                )}
              </div>
              {!isCollapsed && (
                <div className="min-w-0">
                  <p className="font-bold text-sm tracking-tight truncate">{branding.academyName}</p>
                  <p className="text-slate-400 text-xs font-medium truncate">Student Portal</p>
                </div>
              )}
            </div>

            {/* Collapse toggle / close button */}
            {isMobile ? (
              <button
                ref={mobileCloseButtonRef}
                onClick={closeMobile}
                className="h-11 w-11 flex items-center justify-center rounded-lg hover:bg-slate-800 text-slate-400 hover:text-white"
                aria-label="Close sidebar drawer"
              >
                <X className="w-5 h-5" />
              </button>
            ) : isCollapsed ? (
              <button
                onClick={expandSidebar}
                className="mt-2 p-1.5 rounded-lg hover:bg-slate-800 text-slate-400 hover:text-white"
                title="Expand sidebar (Ctrl+B)"
                aria-label="Expand sidebar"
              >
                <PanelLeftOpen className="w-4 h-4" />
              </button>
            ) : (
              <button
                onClick={toggleCollapse}
                className="p-1.5 rounded-lg hover:bg-slate-800 text-slate-400 hover:text-white transition-colors"
                title="Collapse sidebar (Ctrl+B)"
                aria-label="Collapse sidebar"
              >
                <PanelLeftClose className="w-4 h-4" />
              </button>
            )}
          </div>

          {/* Student Nav Container with Scroll Guard */}
          <div className="relative flex-1 min-h-0 flex flex-col overflow-hidden">
            <div className="pointer-events-none absolute top-0 inset-x-0 h-3 bg-gradient-to-b from-[#0f172a] to-transparent z-10" />
            <nav className="flex-1 px-3 py-3 space-y-1 overflow-y-auto custom-scrollbar scroll-pt-3">
            <div className={`relative group ${isCollapsed ? 'flex justify-center' : ''}`}>
              <NavLink
                to="/student-portal"
                style={({ isActive }) => (isActive ? { backgroundColor: branding.colors.primary } : undefined)}
                className={({ isActive }) =>
                  `flex items-center ${
                    isCollapsed ? 'w-11 h-11 justify-center' : 'gap-3 px-3 py-2.5'
                  } rounded-xl text-sm font-medium transition-all ${
                    isActive
                      ? 'text-white shadow-sm'
                      : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                  }`
                }
              >
                <GraduationCap className="w-5 h-5 flex-shrink-0" />
                {!isCollapsed && <span>Student Dashboard</span>}
              </NavLink>

              {isCollapsed && (
                <div
                  role="tooltip"
                  className="absolute left-full ml-3 top-1/2 -translate-y-1/2 px-2.5 py-1.5 bg-slate-900 text-white text-xs font-semibold rounded-lg shadow-xl border border-slate-700 whitespace-nowrap opacity-0 group-hover:opacity-100 transition-opacity duration-150 pointer-events-none z-50"
                >
                  Student Dashboard
                </div>
              )}
            </div>
            {/* Help & About Centre Link for Students */}
            <div className={`relative group ${isCollapsed ? 'w-full flex justify-center' : ''}`}>
              <NavLink
                to="/help"
                aria-label="Help & About Centre"
                style={({ isActive }) => (isActive ? { backgroundColor: branding.colors.primary } : undefined)}
                className={({ isActive }) =>
                  `flex items-center ${
                    isCollapsed ? 'w-11 h-11 justify-center' : 'gap-3 px-3 py-2.5'
                  } rounded-xl text-sm font-medium transition-all ${
                    isActive
                      ? 'text-white shadow-sm'
                      : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                  }`
                }
              >
                <HelpCircle className="w-5 h-5 flex-shrink-0" />
                {!isCollapsed && <span>Help &amp; About</span>}
              </NavLink>
            </div>
            {isInstitutionAdmin && (
              <div className={`relative group mt-2 pt-2 border-t border-slate-800 ${isCollapsed ? 'w-full flex justify-center' : ''}`}>
                <NavLink
                  to="/license-activation"
                  aria-label="Software License"
                  className={`flex items-center ${
                    isCollapsed ? 'w-11 h-11 justify-center' : 'gap-3 px-3 py-2'
                  } rounded-xl font-semibold transition-all focus:outline-none focus:ring-2 focus:ring-primary-500 ${
                    location.pathname === '/license-activation'
                      ? 'bg-white/10 text-white font-semibold shadow-sm border-l-4 border-[#F16906]'
                      : 'text-slate-300 hover:bg-slate-800 hover:text-white border border-slate-700'
                  }`}
                >
                  <KeyRound className="w-4 h-4 flex-shrink-0" />
                  {!isCollapsed && <span className="truncate">Software License</span>}
                </NavLink>

                {isCollapsed && (
                  <div
                    role="tooltip"
                    className="absolute left-full ml-3 top-1/2 -translate-y-1/2 px-2.5 py-1.5 bg-slate-900 text-white text-xs font-semibold rounded-lg shadow-xl border border-slate-700 whitespace-nowrap opacity-0 group-hover:opacity-100 group-focus-within:opacity-100 transition-opacity duration-150 pointer-events-none z-50"
                  >
                    Software License
                  </div>
                )}
              </div>
            )}
            {/* SysAdmin Superuser Link (only for sysadmin / superadmin) */}
          {isUserSysAdmin(user) && (
            <div className={`relative group mt-2 pt-2 border-t border-slate-800 ${isCollapsed ? 'w-full flex justify-center' : ''}`}>
              <NavLink
                to="/sysadmin"
                aria-label="SysAdmin Center"
                className={`flex items-center ${
                  isCollapsed ? 'w-11 h-11 justify-center' : 'gap-3 px-3 py-2'
                } rounded-xl font-bold transition-all focus:outline-none focus:ring-2 focus:ring-primary-500 ${
                  location.pathname === '/sysadmin'
                    ? 'bg-white/10 text-white font-semibold shadow-sm border-l-4 border-[#F16906]'
                    : 'text-violet-400 bg-violet-950/40 hover:bg-violet-900/60 hover:text-white border border-violet-800/40'
                }`}
              >
                <Terminal className="w-4 h-4 flex-shrink-0 text-violet-400" />
                {!isCollapsed && <span className="truncate">SysAdmin Center</span>}
              </NavLink>

              {isCollapsed && (
                <div
                  role="tooltip"
                  className="absolute left-full ml-3 top-1/2 -translate-y-1/2 px-2.5 py-1.5 bg-violet-950 text-violet-200 text-xs font-semibold rounded-lg shadow-xl border border-violet-700 whitespace-nowrap opacity-0 group-hover:opacity-100 group-focus-within:opacity-100 transition-opacity duration-150 pointer-events-none z-50"
                >
                  SysAdmin Center
                </div>
              )}
            </div>
          )}
        </nav>
        {/* Bottom smooth scroll fade mask */}
        <div className="pointer-events-none absolute bottom-0 inset-x-0 h-3 bg-gradient-to-t from-[#0f172a] to-transparent z-10" />
      </div>

          {/* Footer User Card */}
          <div className="px-3 py-4 border-t border-slate-800 bg-slate-950/40">
            {isCollapsed ? (
              <div className="flex flex-col items-center gap-3">
                <div
                  className="w-9 h-9 rounded-full bg-primary-600 flex items-center justify-center text-xs font-bold text-white shadow"
                  title={`${user?.first_name} ${user?.last_name}`}
                >
                  {user?.first_name?.[0]}{user?.last_name?.[0]}
                </div>
                <button
                  onClick={handleLogout}
                  title="Logout"
                  aria-label="Logout"
                  className="p-2 rounded-lg hover:bg-slate-800 text-slate-400 hover:text-red-400 transition-colors"
                >
                  <LogOut className="w-4 h-4" />
                </button>
              </div>
            ) : (
              <div className="flex items-center gap-3 px-3 py-2 rounded-xl bg-slate-800/80 border border-slate-700/60 shadow-sm">
                <div className="w-8 h-8 rounded-full bg-gradient-to-tr from-blue-600 to-indigo-600 flex items-center justify-center text-xs font-bold text-white shadow-md flex-shrink-0">
                  {user?.first_name?.[0]}{user?.last_name?.[0]}
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-semibold truncate text-white">
                    {user?.first_name} {user?.last_name}
                  </p>
                  <p className="text-xs text-slate-400 capitalize">{user?.role}</p>
                </div>
                <button
                  onClick={handleLogout}
                  title="Logout"
                  aria-label="Logout"
                  className="p-1 rounded-lg hover:bg-slate-700/80 text-slate-400 hover:text-red-400 transition-colors"
                >
                  <LogOut className="w-4 h-4" />
                </button>
              </div>
            )}
          </div>
          {/* PrathamOne EduOS Platform Footnote */}
          {!isCollapsed ? (
            <div className="px-3.5 py-2 border-t border-slate-800/60 bg-slate-950/70 flex items-center justify-between text-[10px] text-slate-400">
              <div className="flex items-center min-w-0 pr-2">
                <SoftwareBrandLogo
                  variant="full"
                  alt="PrathamOne EduOS"
                  className="h-6 w-auto max-w-[170px] object-contain"
                />
              </div>
              <span className="font-mono text-slate-400 text-[9.5px] shrink-0">{liveVersionDisplay}</span>
            </div>
          ) : (
            <div className="py-2.5 px-2 border-t border-slate-800/60 bg-slate-950/70 flex items-center justify-center" title={`${branding.suiteName} ${liveVersionDisplay}`}>
              <SoftwareBrandLogo
                variant="icon"
                alt="PrathamOne EduOS"
                className="h-5 w-auto max-w-[54px] object-contain opacity-90 hover:opacity-100 transition-opacity"
              />
            </div>
          )}
        </aside>
      </>
    )
  }

  // Administrator / Staff Sidebar
  return (
    <>
      {/* Mobile Drawer Backdrop */}
      {mobileOpen && (
        <div
          className="fixed inset-0 bg-slate-950/70 backdrop-blur-sm z-40 md:hidden transition-opacity duration-300"
          onClick={closeMobile}
          aria-hidden="true"
        />
      )}

      {/* Main Sidebar Shell */}
      <aside
        id="app-sidebar"
        ref={sidebarRef}
        role={isMobileDrawerOpen ? 'dialog' : 'navigation'}
        aria-modal={isMobileDrawerOpen ? true : undefined}
        aria-label="Main Navigation"
        aria-hidden={isMobile && !mobileOpen ? true : undefined}
        tabIndex={-1}
        className={`
          bg-[#0f172a] text-white flex flex-col shadow-2xl border-r border-slate-800 transition-all duration-300 ease-in-out z-50
          fixed inset-y-0 left-0 md:static md:translate-x-0 h-full md:h-full shrink-0
          ${mobileOpen ? 'translate-x-0' : '-translate-x-full md:translate-x-0'}
          ${
            isMobile
              ? 'w-72'
              : isHidden
              ? 'w-0 border-r-0 overflow-hidden opacity-0 pointer-events-none'
              : isCollapsed
              ? 'w-20'
              : 'w-64'
          }
        `}
      >
        {/* Brand Header */}
        <div
          className={`px-4 py-4 border-b border-slate-800/80 flex items-center ${
            isCollapsed ? 'justify-center flex-col gap-2' : 'justify-between'
          }`}
        >
          <div className="flex items-center gap-3 min-w-0">
            <div
              className="brand-logo-plate w-10 h-10 rounded-xl bg-white p-1 shadow-md shadow-black/25 ring-1 ring-white/20 flex-shrink-0 flex items-center justify-center overflow-hidden"
            >
              {hasValidLogo ? (
                <img
                  src={branding.assets.logoUrl}
                  alt={branding.academyName}
                  onError={() => setLogoLoadFailed(true)}
                  className="w-full h-full object-contain rounded-lg [filter:drop-shadow(0_1px_2px_rgba(0,0,0,0.12))]"
                />
              ) : (
                <div className="w-full h-full bg-primary-600 rounded-lg flex items-center justify-center font-black text-xs text-white">
                  {branding.monogram}
                </div>
              )}
            </div>
            {!isCollapsed && (
              <div className="min-w-0">
                <h1 className="font-extrabold text-sm tracking-tight text-white truncate">
                  {branding.academyName}
                </h1>
                <p className="text-[11px] font-medium text-slate-400 truncate">
                  {branding.tagline}
                </p>
              </div>
            )}
          </div>

          {/* Action buttons in header */}
          {isMobile ? (
            <button
              ref={mobileCloseButtonRef}
              onClick={closeMobile}
              className="h-11 w-11 flex items-center justify-center rounded-lg hover:bg-slate-800 text-slate-400 hover:text-white"
              aria-label="Close sidebar drawer"
            >
              <X className="w-5 h-5" />
            </button>
          ) : isCollapsed ? (
            <button
              onClick={expandSidebar}
              className="p-1.5 rounded-lg hover:bg-slate-800 text-slate-400 hover:text-white transition-colors"
              title="Expand sidebar (Ctrl+B)"
              aria-label="Expand sidebar"
            >
              <PanelLeftOpen className="w-4 h-4" />
            </button>
          ) : (
            <div className="flex items-center gap-1">
              <button
                onClick={toggleCollapse}
                className="p-1.5 rounded-lg hover:bg-slate-800 text-slate-400 hover:text-white transition-colors"
                title="Collapse sidebar (Ctrl+B)"
                aria-label="Collapse sidebar"
              >
                <PanelLeftClose className="w-4 h-4" />
              </button>
              <button
                onClick={() => setDesktopState('hidden')}
                className="p-1.5 rounded-lg hover:bg-slate-800 text-slate-400 hover:text-amber-400 transition-colors"
                title="Hide sidebar"
                aria-label="Hide sidebar completely"
              >
                <EyeOff className="w-4 h-4" />
              </button>
            </div>
          )}
        </div>

        {/* Navigation Items List with Boundary Scroll Guard */}
        <div className="relative flex-1 min-h-0 flex flex-col overflow-hidden">
          {/* Top smooth scroll fade mask: prevents text slicing against header line */}
          <div className="pointer-events-none absolute top-0 inset-x-0 h-3 bg-gradient-to-b from-[#0f172a] to-transparent z-10" />

          <nav
            className={`flex-1 px-3 py-3 space-y-1.5 overflow-y-auto custom-scrollbar text-sm scroll-pt-3 ${
              isCollapsed ? 'flex flex-col items-center' : ''
            }`}
          >
          {/* Quick Search & Menu Customization Control Bar */}
          {!isCollapsed ? (
            <div className="pb-2 space-y-1.5 border-b border-slate-800/80 mb-2">
              <button
                type="button"
                onClick={openSearch}
                className="w-full flex items-center justify-between px-2.5 py-1.5 bg-slate-800/80 hover:bg-slate-800 text-slate-400 hover:text-white rounded-xl text-xs font-medium transition-colors border border-slate-700/60 shadow-2xs"
                title="Search modules & shortcuts (Ctrl+K)"
              >
                <div className="flex items-center gap-2">
                  <Search className="w-3.5 h-3.5 text-slate-400" />
                  <span>Search modules...</span>
                </div>
                <kbd className="text-[10px] bg-slate-900 text-slate-400 px-1.5 py-0.2 rounded border border-slate-700 font-mono">
                  Ctrl+K
                </kbd>
              </button>

              <div className="flex items-center justify-between px-1 text-[11px]">
                <div className="flex items-center gap-1.5 text-slate-400">
                  <Compass className="w-3.5 h-3.5 text-amber-400" />
                  <span className="capitalize font-bold text-slate-300">
                    {navigationMode === 'my_menu_only'
                      ? 'My Menu Only'
                      : navigationMode === 'hybrid'
                      ? 'Hybrid Mode'
                      : 'Standard Menu'}
                  </span>
                </div>
                <button
                  type="button"
                  onClick={() => openCustomizer()}
                  className="text-amber-400 hover:text-amber-300 font-bold hover:underline flex items-center gap-1"
                  title="Customize My Menu"
                >
                  <Sliders className="w-3 h-3" />
                  <span>Customize</span>
                </button>
              </div>

              {/* Hybrid Mode Tab Switcher */}
              {navigationMode === 'hybrid' && (
                <div className="flex items-center p-0.5 rounded-xl bg-slate-900 border border-slate-800 text-xs mt-1">
                  <button
                    type="button"
                    onClick={() => setActiveHybridTab('my_menu')}
                    className={`flex-1 py-1 rounded-lg font-bold transition-all flex items-center justify-center gap-1.5 ${
                      activeHybridTab === 'my_menu'
                        ? 'bg-white/15 text-white shadow-xs'
                        : 'text-slate-400 hover:text-white'
                    }`}
                  >
                    <Star className="w-3 h-3 fill-current text-amber-400" />
                    <span>My Menu</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => setActiveHybridTab('all')}
                    className={`flex-1 py-1 rounded-lg font-bold transition-all flex items-center justify-center gap-1.5 ${
                      activeHybridTab === 'all'
                        ? 'bg-white/15 text-white shadow-xs'
                        : 'text-slate-400 hover:text-white'
                    }`}
                  >
                    <Layers className="w-3 h-3" />
                    <span>All Modules</span>
                  </button>
                </div>
              )}
            </div>
          ) : (
            <div className="pb-2 flex flex-col items-center gap-1 border-b border-slate-800/80 mb-2 w-full">
              <button
                type="button"
                onClick={openSearch}
                className="w-11 h-11 flex items-center justify-center rounded-xl bg-slate-800/60 hover:bg-slate-800 text-slate-400 hover:text-white transition-colors"
                title="Search modules (Ctrl+K)"
              >
                <Search className="w-4 h-4" />
              </button>
              <button
                type="button"
                onClick={() => openCustomizer()}
                className="w-11 h-11 flex items-center justify-center rounded-xl bg-slate-800/60 hover:bg-slate-800 text-slate-400 hover:text-white transition-colors"
                title="Customize My Menu"
              >
                <Sliders className="w-4 h-4" />
              </button>
            </div>
          )}

          {navigationMode === 'my_menu_only' ? (
            <div className="space-y-3 w-full">
              {renderMyMenuSection()}
              {!isCollapsed && (
                <div className="pt-4 px-1">
                  <button
                    type="button"
                    onClick={() => setNavigationMode('standard')}
                    className="w-full flex items-center justify-center gap-1.5 py-2 px-3 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 hover:text-white border border-slate-700 text-xs font-bold transition-colors shadow-2xs"
                    title="Restore Standard Menu"
                  >
                    <RotateCcw className="w-3.5 h-3.5 text-amber-400" />
                    <span>Restore Standard Menu</span>
                  </button>
                </div>
              )}
            </div>
          ) : navigationMode === 'hybrid' && activeHybridTab === 'my_menu' ? (
            <div className="space-y-3 w-full">
              {renderMyMenuSection()}
            </div>
          ) : (
            <>
          {/* Main Navigation Items (Dashboard & Master Catalogues Hub) */}
          {mainNavItems.map((item) => (
            <div key={item.to} className={`relative group ${isCollapsed ? 'w-full flex justify-center' : ''}`}>
              <NavLink
                to={item.to}
                aria-label={item.label}
                style={({ isActive }) => (isActive ? { backgroundColor: branding.colors.primary } : undefined)}
                className={({ isActive }) =>
                  `flex items-center ${
                    isCollapsed ? 'w-11 h-11 justify-center' : 'gap-3 px-3 py-2'
                  } rounded-xl font-medium transition-all focus:outline-none focus:ring-2 focus:ring-primary-500 ${
                    isActive
                      ? 'bg-white/10 text-white font-semibold shadow-sm border-l-4 border-[#F16906]'
                      : 'text-slate-300 hover:bg-slate-800/80 hover:text-white'
                  }`
                }
              >
                <item.icon className="w-4 h-4 flex-shrink-0" />
                {!isCollapsed && <span className="truncate">{item.label}</span>}
              </NavLink>

              {/* Floating Tooltip in Collapsed Mode */}
              {isCollapsed && (
                <div
                  role="tooltip"
                  className="absolute left-full ml-3 top-1/2 -translate-y-1/2 px-2.5 py-1.5 bg-slate-900 text-white text-xs font-semibold rounded-lg shadow-xl border border-slate-700 whitespace-nowrap opacity-0 group-hover:opacity-100 group-focus-within:opacity-100 transition-opacity duration-150 pointer-events-none z-50"
                >
                  {item.label}
                </div>
              )}
            </div>
          ))}

          {/* Academic Structure Item */}
          <div className={`relative group ${isCollapsed ? 'w-full flex justify-center' : 'pt-0.5'}`}>
            {isCollapsed ? (
              // Collapsed mode: icon with floating interactive flyout submenu
              <div className="relative group w-full flex justify-center">
                <NavLink
                  to="/academic"
                  aria-label="Academic Workspace"
                  
                  className={({ isActive }) =>
                    `w-11 h-11 flex items-center justify-center rounded-xl transition-all focus:outline-none focus:ring-2 focus:ring-primary-500 ${
                      isAcademicActive
                        ? 'text-white shadow-md'
                        : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                    }`
                  }
                >
                  <GraduationCap className="w-5 h-5" />
                </NavLink>

                {/* Floating Flyout Menu on Hover */}
                <div
                  role="group"
                  aria-label="Academic Workspace Menu"
                  className="absolute left-full ml-3 top-0 py-2.5 px-1.5 w-52 bg-slate-900 rounded-2xl shadow-2xl border border-slate-700/90 opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all duration-200 pointer-events-auto z-50 text-xs"
                >
                  <div className="px-3 py-1.5 border-b border-slate-800 text-[11px] font-bold text-slate-400 uppercase tracking-wider">
                    Academic Workspace
                  </div>
                  <div className="mt-1 space-y-0.5 max-h-72 overflow-y-auto custom-scrollbar">
                    {academicSubItems.map((sub) => {
                      const isSubActive =
                        sub.to === '/academic'
                          ? (location.pathname === '/academic' || location.pathname === '/academic/overview') && !location.search
                          : location.pathname === sub.to ||
                            (location.pathname === '/academic' && location.search.includes(sub.to.replace('/academic/', ''))) ||
                            (sub.to === '/academic/classes' && location.pathname === '/standards') ||
                            (sub.to === '/academic/batches' && location.pathname === '/batches') ||
                            (sub.to === '/academic/boards' && location.pathname === '/boards') ||
                            (sub.to === '/academic/subjects' && location.pathname === '/subjects') ||
                            (sub.to === '/academic/timetable' && location.pathname === '/timetable')

                      return (
                        <NavLink
                          key={sub.to}
                          to={sub.to}
                          className={`flex items-center gap-2.5 px-3 py-1.5 rounded-lg font-medium transition-all ${
                            isSubActive
                              ? 'bg-white/10 text-white font-semibold shadow-xs border-l-2 border-[#F16906]'
                              : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                          }`}
                        >
                          <span className="w-1.5 h-1.5 rounded-full bg-current opacity-70" />
                          <span>{sub.label}</span>
                        </NavLink>
                      )
                    })}
                  </div>
                </div>
              </div>
            ) : (
              // Expanded mode: Accordion button and nested collapsible sub-menu
              <div>
                <button
                  type="button"
                  onClick={toggleAcademicOpen}
                  aria-expanded={academicOpen}
                  aria-label="Academic Workspace"
                  className={`w-full flex items-center justify-between px-3 py-2 rounded-xl font-medium transition-all text-left focus:outline-none focus:ring-2 focus:ring-primary-500 ${
                    isAcademicActive
                      ? 'bg-white/10 text-white font-semibold shadow-sm border-l-4 border-[#F16906]'
                      : 'text-slate-300 hover:bg-slate-800/80 hover:text-white'
                  }`}
                >
                  <div className="flex items-center gap-3 min-w-0">
                    <GraduationCap className={`w-4 h-4 flex-shrink-0 ${isAcademicActive ? "text-[#F16906]" : "text-sky-400"}`} />
                    <span className="truncate">Academic</span>
                  </div>
                  {academicOpen ? (
                    <ChevronDown className="w-4 h-4 text-slate-400 flex-shrink-0" />
                  ) : (
                    <ChevronRight className="w-4 h-4 text-slate-400 flex-shrink-0" />
                  )}
                </button>

                {academicOpen && (
                  <div className="pl-5 pr-1 pt-1.5 space-y-1">
                    {academicSubItems.map((sub) => {
                      const isSubActive =
                        sub.to === '/academic'
                          ? (location.pathname === '/academic' || location.pathname === '/academic/overview') && !location.search
                          : location.pathname === sub.to ||
                            (location.pathname === '/academic' && location.search.includes(sub.to.replace('/academic/', ''))) ||
                            (sub.to === '/academic/classes' && location.pathname === '/standards') ||
                            (sub.to === '/academic/batches' && location.pathname === '/batches') ||
                            (sub.to === '/academic/boards' && location.pathname === '/boards') ||
                            (sub.to === '/academic/subjects' && location.pathname === '/subjects') ||
                            (sub.to === '/academic/timetable' && location.pathname === '/timetable')

                      return (
                        <NavLink
                          key={sub.to}
                          to={sub.to}
                          className={`flex items-center gap-2.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-all focus:outline-none focus:ring-2 focus:ring-primary-500 ${
                            isSubActive
                              ? 'bg-white/10 text-white font-semibold shadow-xs border-l-2 border-[#F16906]'
                              : 'text-slate-300 hover:bg-slate-800/80 hover:text-white'
                          }`}
                        >
                          <span className="w-1.5 h-1.5 rounded-full bg-current opacity-80" />
                          <span className="truncate">{sub.label}</span>
                        </NavLink>
                      )
                    })}
                  </div>
                )}
              </div>
            )}
          </div>

          {/* Students & Admissions Centre Nav Group */}
          <div className={`relative group ${isCollapsed ? 'w-full flex justify-center' : 'pt-0.5'}`}>
            {isCollapsed ? (
              // Collapsed mode: icon with floating interactive flyout popover
              <div className="relative group w-full flex justify-center">
                <NavLink
                  to="/students"
                  aria-label="Students"
                  
                  className={({ isActive }) =>
                    `w-11 h-11 flex items-center justify-center rounded-xl transition-all focus:outline-none focus:ring-2 focus:ring-primary-500 ${
                      isStudentsActive
                        ? 'text-white shadow-md'
                        : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                    }`
                  }
                >
                  <Users className="w-5 h-5" />
                </NavLink>

                {/* Tooltip */}
                <div
                  role="tooltip"
                  className="absolute left-full ml-3 top-1/2 -translate-y-1/2 px-2.5 py-1.5 bg-slate-900 text-white text-xs font-semibold rounded-lg shadow-xl border border-slate-700 whitespace-nowrap opacity-0 group-hover:opacity-100 group-focus-within:opacity-100 transition-opacity duration-150 pointer-events-none z-50"
                >
                  Students
                </div>

                {/* Floating Flyout Menu on Hover */}
                <div
                  role="group"
                  aria-label="Students & Admissions Menu"
                  className="absolute left-full ml-3 top-0 py-2.5 px-1.5 w-56 bg-slate-900 rounded-2xl shadow-2xl border border-slate-700/90 opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all duration-200 pointer-events-auto z-50 text-xs"
                >
                  <div className="px-3 py-1.5 border-b border-slate-800 text-[11px] font-bold text-slate-400 uppercase tracking-wider">
                    Students & Admissions
                  </div>
                  <div className="mt-1 space-y-0.5 max-h-72 overflow-y-auto custom-scrollbar">
                    {studentsSubItems.map((sub) => {
                      const isSubActive = isStudentsSubActive(sub.to)
                      return (
                        <NavLink
                          key={sub.to}
                          to={sub.to}
                          className={`flex items-center gap-2 px-2.5 py-1.5 rounded-lg font-medium transition-all ${
                            isSubActive
                              ? 'bg-white/10 text-white font-semibold shadow-xs border-l-2 border-[#F16906]'
                              : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                          }`}
                        >
                          <ChevronRight className={`w-3 h-3 flex-shrink-0 ${isSubActive ? 'text-white' : 'text-slate-400'}`} />
                          <span className="truncate">{sub.label}</span>
                        </NavLink>
                      )
                    })}
                  </div>
                </div>
              </div>
            ) : (
              // Expanded mode: Clickable parent link + chevron accordion toggle
              <div>
                <div
                  className={`w-full flex items-center justify-between rounded-xl font-medium transition-all ${
                    isStudentsActive
                      ? 'bg-primary-600 text-white shadow-md font-semibold'
                      : 'text-slate-300 hover:bg-slate-800/80 hover:text-white'
                  }`}
                >
                  <NavLink
                    to="/students"
                    aria-label="Students"
                    className="flex-1 flex items-center gap-3 px-3 py-2 min-w-0 focus:outline-none"
                  >
                    <Users className={`w-4 h-4 flex-shrink-0 ${isStudentsActive ? 'text-[#F16906]' : 'text-cyan-400'}`} />
                    <span className="truncate">Students</span>
                  </NavLink>
                  <button
                    type="button"
                    onClick={toggleStudentsOpen}
                    aria-expanded={studentsOpen}
                    aria-label="Toggle Students Submenu"
                    className="px-2.5 py-2 hover:bg-white/10 rounded-r-xl transition-colors focus:outline-none"
                  >
                    {studentsOpen ? (
                      <ChevronDown className={`w-4 h-4 flex-shrink-0 ${isStudentsActive ? 'text-white' : 'text-slate-400'}`} />
                    ) : (
                      <ChevronRight className={`w-4 h-4 flex-shrink-0 ${isStudentsActive ? 'text-white' : 'text-slate-400'}`} />
                    )}
                  </button>
                </div>

                {studentsOpen && (
                  <div className="pl-3 pr-1 pt-1.5 space-y-1">
                    {studentsSubItems.map((sub) => {
                      const isSubActive = isStudentsSubActive(sub.to)
                      return (
                        <NavLink
                          key={sub.to}
                          to={sub.to}
                          className={`flex items-center gap-2 px-3 py-1.5 rounded-xl text-xs transition-all focus:outline-none focus:ring-2 focus:ring-primary-500 ${
                            isSubActive
                              ? 'bg-white/10 text-white font-semibold shadow-xs border-l-2 border-[#F16906]'
                              : 'text-slate-300 hover:bg-slate-800/80 hover:text-white'
                          }`}
                        >
                          <ChevronRight className={`w-3.5 h-3.5 flex-shrink-0 ${isSubActive ? 'text-white font-bold' : 'text-slate-400'}`} />
                          <span className="truncate">{sub.label}</span>
                        </NavLink>
                      )
                    })}
                  </div>
                )}
              </div>
            )}
          </div>

          {/* Lead Management & CRM Nav Group */}
          <div className={`relative group ${isCollapsed ? 'w-full flex justify-center' : 'pt-0.5'}`}>
            {isCollapsed ? (
              // Collapsed mode: icon with floating interactive flyout popover
              <div className="relative group w-full flex justify-center">
                <NavLink
                  to="/leads"
                  aria-label="Lead Management & CRM"
                  
                    className={({ isActive }) =>
                    `w-11 h-11 flex items-center justify-center rounded-xl transition-all focus:outline-none focus:ring-2 focus:ring-primary-500 ${
                      isCrmActive
                        ? 'text-white shadow-md'
                        : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                    }`
                  }
                >
                  <Layers className="w-5 h-5" />
                </NavLink>

                {/* Floating Flyout Menu on Hover */}
                <div
                  role="group"
                  aria-label="Lead Management & CRM Menu"
                  className="absolute left-full ml-3 top-0 py-2.5 px-1.5 w-56 bg-slate-900 rounded-2xl shadow-2xl border border-slate-700/90 opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all duration-200 pointer-events-auto z-50 text-xs"
                >
                  <div className="px-3 py-1.5 border-b border-slate-800 text-[11px] font-bold text-slate-400 uppercase tracking-wider">
                    Lead Management & CRM
                  </div>
                  <div className="mt-1 space-y-0.5 max-h-72 overflow-y-auto custom-scrollbar">
                    {crmSubItems.map((sub) => {
                      const isSubActive = isCrmSubActive(sub.to)
                      return (
                        <NavLink
                          key={sub.to}
                          to={sub.to}
                          className={`flex items-center gap-2 px-2.5 py-1.5 rounded-lg font-medium transition-all ${
                            isSubActive
                              ? 'bg-white/10 text-white font-semibold shadow-xs border-l-2 border-[#F16906]'
                              : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                          }`}
                        >
                          <ChevronRight className={`w-3 h-3 flex-shrink-0 ${isSubActive ? 'text-white' : 'text-slate-400'}`} />
                          <span className="truncate">{sub.label}</span>
                        </NavLink>
                      )
                    })}
                  </div>
                </div>
              </div>
            ) : (
              // Expanded mode: Accordion button and nested collapsible sub-menu
              <div>
                <button
                  type="button"
                  onClick={toggleCrmOpen}
                  aria-expanded={crmOpen}
                  aria-label="Lead Management & CRM"
                  className={`w-full flex items-center justify-between px-3 py-2 rounded-xl font-medium transition-all text-left focus:outline-none focus:ring-2 focus:ring-primary-500 ${
                    isCrmActive
                      ? 'bg-white/10 text-white shadow-sm font-semibold border-l-4 border-[#F16906]'
                      : 'text-slate-300 hover:bg-slate-800/80 hover:text-white'
                  }`}
                >
                  <div className="flex items-center gap-3 min-w-0">
                    <Layers className={`w-4 h-4 flex-shrink-0 ${isCrmActive ? 'text-[#F16906]' : 'text-sky-400'}`} />
                    <span className="truncate text-xs font-semibold">Lead Management & CRM</span>
                  </div>
                  {crmOpen ? (
                    <ChevronDown className={`w-4 h-4 flex-shrink-0 ${isCrmActive ? 'text-white' : 'text-slate-400'}`} />
                  ) : (
                    <ChevronRight className={`w-4 h-4 flex-shrink-0 ${isCrmActive ? 'text-white' : 'text-slate-400'}`} />
                  )}
                </button>

                {crmOpen && (
                  <div className="pl-3 pr-1 pt-1.5 space-y-1">
                    {crmSubItems.map((sub) => {
                      const isSubActive = isCrmSubActive(sub.to)
                      return (
                        <NavLink
                          key={sub.to}
                          to={sub.to}
                          className={`flex items-center gap-2 px-3 py-1.5 rounded-xl text-xs transition-all focus:outline-none focus:ring-2 focus:ring-primary-500 ${
                            isSubActive
                              ? 'bg-white/10 text-white font-semibold shadow-xs border-l-2 border-[#F16906]'
                              : 'text-slate-300 hover:bg-slate-800/80 hover:text-white'
                          }`}
                        >
                          <ChevronRight className={`w-3.5 h-3.5 flex-shrink-0 ${isSubActive ? 'text-white font-bold' : 'text-slate-400'}`} />
                          <span className="truncate">{sub.label}</span>
                        </NavLink>
                      )
                    })}
                  </div>
                )}
              </div>
            )}
          </div>

          {/* Secondary Nav Items */}
          {secondaryNavItems
            .filter((item) => !user || authorizedDefaultPaths.has(item.to))
            .map((item) => {
            if (item.to === '/teachers') {
              return (
                <div key={item.to} className={`relative group ${isCollapsed ? 'w-full flex justify-center' : 'pt-0.5'}`}>
                  {isCollapsed ? (
                    // Collapsed mode: icon with floating interactive flyout popover
                    <div className="relative group w-full flex justify-center">
                      <NavLink
                        to="/teachers"
                        aria-label="Teachers"
                        
                        className={({ isActive }) =>
                          `w-11 h-11 flex items-center justify-center rounded-xl transition-all focus:outline-none focus:ring-2 focus:ring-primary-500 ${
                            isTeachersActive
                              ? 'text-white shadow-md'
                              : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                          }`
                        }
                      >
                        <item.icon className="w-5 h-5" />
                      </NavLink>

                      {/* Tooltip */}
                      <div
                        role="tooltip"
                        className="absolute left-full ml-3 top-1/2 -translate-y-1/2 px-2.5 py-1.5 bg-slate-900 text-white text-xs font-semibold rounded-lg shadow-xl border border-slate-700 whitespace-nowrap opacity-0 group-hover:opacity-100 group-focus-within:opacity-100 transition-opacity duration-150 pointer-events-none z-50"
                      >
                        Teachers & Faculty
                      </div>

                      {/* Floating Flyout Menu on Hover */}
                      <div
                        role="group"
                        aria-label="Teachers Menu"
                        className="absolute left-full ml-3 top-0 py-2.5 px-1.5 w-56 bg-slate-900 rounded-2xl shadow-2xl border border-slate-700/90 opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all duration-200 pointer-events-auto z-50 text-xs"
                      >
                        <div className="px-3 py-1.5 border-b border-slate-800 text-[11px] font-bold text-slate-400 uppercase tracking-wider">
                          Teachers & Faculty
                        </div>
                        <div className="mt-1 space-y-0.5 max-h-72 overflow-y-auto custom-scrollbar">
                          {teachersSubItems.map((sub) => {
                            const isSubActive = isTeachersSubActive(sub.to)
                            return (
                              <NavLink
                                key={sub.to}
                                to={sub.to}
                                className={`flex items-center gap-2 px-2.5 py-1.5 rounded-lg font-medium transition-all ${
                                  isSubActive
                                    ? 'bg-white/10 text-white font-semibold shadow-xs border-l-2 border-[#F16906]'
                                    : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                                }`}
                              >
                                <ChevronRight className={`w-3 h-3 flex-shrink-0 ${isSubActive ? 'text-white' : 'text-slate-400'}`} />
                                <span className="truncate">{sub.label}</span>
                              </NavLink>
                            )
                          })}
                        </div>
                      </div>
                    </div>
                  ) : (
                    // Expanded mode: Clickable parent link + chevron accordion toggle
                    <div>
                      <div
                        className={`w-full flex items-center justify-between rounded-xl font-medium transition-all ${
                          isTeachersActive
                            ? 'bg-white/10 text-white shadow-sm font-semibold border-l-4 border-[#F16906]'
                            : 'text-slate-300 hover:bg-slate-800/80 hover:text-white'
                        }`}
                      >
                        <NavLink
                          to="/teachers"
                          aria-label="Teachers"
                          className="flex-1 flex items-center gap-3 px-3 py-2 min-w-0 focus:outline-none"
                        >
                          <item.icon className={`w-4 h-4 flex-shrink-0 ${isTeachersActive ? 'text-[#F16906]' : 'text-indigo-400'}`} />
                          <span className="truncate text-xs font-semibold">Teachers</span>
                        </NavLink>
                        <button
                          type="button"
                          onClick={toggleTeachersOpen}
                          aria-expanded={teachersOpen}
                          aria-label="Toggle Teachers Submenu"
                          className="px-2.5 py-2 hover:bg-white/10 rounded-r-xl transition-colors focus:outline-none"
                        >
                          {teachersOpen ? (
                            <ChevronDown className={`w-4 h-4 flex-shrink-0 ${isTeachersActive ? 'text-white' : 'text-slate-400'}`} />
                          ) : (
                            <ChevronRight className={`w-4 h-4 flex-shrink-0 ${isTeachersActive ? 'text-white' : 'text-slate-400'}`} />
                          )}
                        </button>
                      </div>

                      {teachersOpen && (
                        <div className="pl-3 pr-1 pt-1.5 space-y-1">
                          {teachersSubItems.map((sub) => {
                            const isSubActive = isTeachersSubActive(sub.to)
                            return (
                              <NavLink
                                key={sub.to}
                                to={sub.to}
                                className={`flex items-center gap-2 px-3 py-1.5 rounded-xl text-xs transition-all focus:outline-none focus:ring-2 focus:ring-primary-500 ${
                                  isSubActive
                                    ? 'bg-white/10 text-white font-semibold shadow-xs border-l-2 border-[#F16906]'
                                    : 'text-slate-300 hover:bg-slate-800/80 hover:text-white'
                                }`}
                              >
                                <ChevronRight className={`w-3.5 h-3.5 flex-shrink-0 ${isSubActive ? 'text-white font-bold' : 'text-slate-400'}`} />
                                <span className="truncate">{sub.label}</span>
                              </NavLink>
                            )
                          })}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )
            }

if (item.to === '/staff') {
              return (
                <div key={item.to} className={`relative group ${isCollapsed ? 'w-full flex justify-center' : 'pt-0.5'}`}>
                  {isCollapsed ? (
                    // Collapsed mode: icon with floating interactive flyout popover
                    <div className="relative group w-full flex justify-center">
                      <NavLink
                        to="/staff"
                        aria-label="Staff Directory"
                        
                        className={({ isActive }) =>
                          `w-11 h-11 flex items-center justify-center rounded-xl transition-all focus:outline-none focus:ring-2 focus:ring-primary-500 ${
                            isStaffActive
                              ? 'text-white shadow-md'
                              : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                          }`
                        }
                      >
                        <item.icon className="w-5 h-5" />
                      </NavLink>

                      {/* Tooltip */}
                      <div
                        role="tooltip"
                        className="absolute left-full ml-3 top-1/2 -translate-y-1/2 px-2.5 py-1.5 bg-slate-900 text-white text-xs font-semibold rounded-lg shadow-xl border border-slate-700 whitespace-nowrap opacity-0 group-hover:opacity-100 group-focus-within:opacity-100 transition-opacity duration-150 pointer-events-none z-50"
                      >
                        Staff Directory
                      </div>

                      {/* Floating Flyout Menu on Hover */}
                      <div
                        role="group"
                        aria-label="Staff & HR Menu"
                        className="absolute left-full ml-3 top-0 py-2.5 px-1.5 w-56 bg-slate-900 rounded-2xl shadow-2xl border border-slate-700/90 opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all duration-200 pointer-events-auto z-50 text-xs"
                      >
                        <div className="px-3 py-1.5 border-b border-slate-800 text-[11px] font-bold text-slate-400 uppercase tracking-wider">
                          Staff & HR Directory
                        </div>
                        <div className="mt-1 space-y-0.5 max-h-72 overflow-y-auto custom-scrollbar">
                          {staffSubItems.map((sub) => {
                            const isSubActive = isStaffSubActive(sub.to)
                            return (
                              <NavLink
                                key={sub.to}
                                to={sub.to}
                                className={`flex items-center gap-2 px-2.5 py-1.5 rounded-lg font-medium transition-all ${
                                  isSubActive
                                    ? 'bg-white/10 text-white font-semibold shadow-xs border-l-2 border-[#F16906]'
                                    : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                                }`}
                              >
                                <ChevronRight className={`w-3 h-3 flex-shrink-0 ${isSubActive ? 'text-white' : 'text-slate-400'}`} />
                                <span className="truncate">{sub.label}</span>
                              </NavLink>
                            )
                          })}
                        </div>
                      </div>
                    </div>
                  ) : (
                    // Expanded mode: Clickable parent link + chevron accordion toggle
                    <div>
                      <div
                        className={`w-full flex items-center justify-between rounded-xl font-medium transition-all ${
                          isStaffActive
                            ? 'bg-white/10 text-white shadow-sm font-semibold border-l-4 border-[#F16906]'
                            : 'text-slate-300 hover:bg-slate-800/80 hover:text-white'
                        }`}
                      >
                        <NavLink
                          to="/staff"
                          aria-label="Staff Directory"
                          className="flex-1 flex items-center gap-3 px-3 py-2 min-w-0 focus:outline-none"
                        >
                          <item.icon className={`w-4 h-4 flex-shrink-0 ${isStaffActive ? 'text-[#F16906]' : 'text-amber-400'}`} />
                          <span className="truncate text-xs font-semibold">Staff Directory</span>
                        </NavLink>
                        <button
                          type="button"
                          onClick={toggleStaffOpen}
                          aria-expanded={staffOpen}
                          aria-label="Toggle Staff Submenu"
                          className="px-2.5 py-2 hover:bg-white/10 rounded-r-xl transition-colors focus:outline-none"
                        >
                          {staffOpen ? (
                            <ChevronDown className={`w-4 h-4 flex-shrink-0 ${isStaffActive ? 'text-white' : 'text-slate-400'}`} />
                          ) : (
                            <ChevronRight className={`w-4 h-4 flex-shrink-0 ${isStaffActive ? 'text-white' : 'text-slate-400'}`} />
                          )}
                        </button>
                      </div>

                      {staffOpen && (
                        <div className="pl-3 pr-1 pt-1.5 space-y-1">
                          {staffSubItems.map((sub) => {
                            const isSubActive = isStaffSubActive(sub.to)
                            return (
                              <NavLink
                                key={sub.to}
                                to={sub.to}
                                className={`flex items-center gap-2 px-3 py-1.5 rounded-xl text-xs transition-all focus:outline-none focus:ring-2 focus:ring-primary-500 ${
                                  isSubActive
                                    ? 'bg-white/10 text-white font-semibold shadow-xs border-l-2 border-[#F16906]'
                                    : 'text-slate-300 hover:bg-slate-800/80 hover:text-white'
                                }`}
                              >
                                <ChevronRight className={`w-3.5 h-3.5 flex-shrink-0 ${isSubActive ? 'text-white font-bold' : 'text-slate-400'}`} />
                                <span className="truncate">{sub.label}</span>
                              </NavLink>
                            )
                          })}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )
            }

            if (item.to === '/attendance') {
              return (
                <div key={item.to} className={`relative group ${isCollapsed ? 'w-full flex justify-center' : 'pt-0.5'}`}>
                  {isCollapsed ? (
                    // Collapsed mode: icon with floating interactive flyout popover
                    <div className="relative group w-full flex justify-center">
                      <NavLink
                        to="/attendance"
                        aria-label="Attendance"
                        
                        className={({ isActive }) =>
                          `w-11 h-11 flex items-center justify-center rounded-xl transition-all focus:outline-none focus:ring-2 focus:ring-primary-500 ${
                            isAttendanceActive
                              ? 'text-white shadow-md'
                              : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                          }`
                        }
                      >
                        <item.icon className="w-5 h-5" />
                      </NavLink>

                      {/* Tooltip */}
                      <div
                        role="tooltip"
                        className="absolute left-full ml-3 top-1/2 -translate-y-1/2 px-2.5 py-1.5 bg-slate-900 text-white text-xs font-semibold rounded-lg shadow-xl border border-slate-700 whitespace-nowrap opacity-0 group-hover:opacity-100 group-focus-within:opacity-100 transition-opacity duration-150 pointer-events-none z-50"
                      >
                        Attendance
                      </div>

                      {/* Floating Flyout Menu on Hover */}
                      <div
                        role="group"
                        aria-label="Attendance Menu"
                        className="absolute left-full ml-3 top-0 py-2.5 px-1.5 w-56 bg-slate-900 rounded-2xl shadow-2xl border border-slate-700/90 opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all duration-200 pointer-events-auto z-50 text-xs"
                      >
                        <div className="px-3 py-1.5 border-b border-slate-800 text-[11px] font-bold text-slate-400 uppercase tracking-wider">
                          Attendance Centre
                        </div>
                        <div className="mt-1 space-y-0.5 max-h-72 overflow-y-auto custom-scrollbar">
                          {attendanceSubItems.map((sub) => {
                            const isSubActive = isAttendanceSubActive(sub.to)
                            return (
                              <NavLink
                                key={sub.to}
                                to={sub.to}
                                className={`flex items-center gap-2 px-2.5 py-1.5 rounded-lg font-medium transition-all ${
                                  isSubActive
                                    ? 'bg-white/10 text-white font-semibold shadow-xs border-l-2 border-[#F16906]'
                                    : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                                }`}
                              >
                                <ChevronRight className={`w-3 h-3 flex-shrink-0 ${isSubActive ? 'text-white' : 'text-slate-400'}`} />
                                <span className="truncate">{sub.label}</span>
                              </NavLink>
                            )
                          })}
                        </div>
                      </div>
                    </div>
                  ) : (
                    // Expanded mode: Clickable parent link + chevron accordion toggle
                    <div>
                      <div
                        className={`w-full flex items-center justify-between rounded-xl font-medium transition-all ${
                          isAttendanceActive
                            ? 'bg-white/10 text-white shadow-sm font-semibold border-l-4 border-[#F16906]'
                            : 'text-slate-300 hover:bg-slate-800/80 hover:text-white'
                        }`}
                      >
                        <NavLink
                          to="/attendance"
                          aria-label="Attendance"
                          className="flex-1 flex items-center gap-3 px-3 py-2 min-w-0 focus:outline-none"
                        >
                          <item.icon className={`w-4 h-4 flex-shrink-0 ${isAttendanceActive ? 'text-[#F16906]' : 'text-emerald-400'}`} />
                          <span className="truncate text-xs font-semibold">Attendance</span>
                        </NavLink>
                        <button
                          type="button"
                          onClick={toggleAttendanceOpen}
                          aria-expanded={attendanceOpen}
                          aria-label="Toggle Attendance Submenu"
                          className="px-2.5 py-2 hover:bg-white/10 rounded-r-xl transition-colors focus:outline-none"
                        >
                          {attendanceOpen ? (
                            <ChevronDown className={`w-4 h-4 flex-shrink-0 ${isAttendanceActive ? 'text-white' : 'text-slate-400'}`} />
                          ) : (
                            <ChevronRight className={`w-4 h-4 flex-shrink-0 ${isAttendanceActive ? 'text-white' : 'text-slate-400'}`} />
                          )}
                        </button>
                      </div>

                      {attendanceOpen && (
                        <div className="pl-3 pr-1 pt-1.5 space-y-1">
                          {attendanceSubItems.map((sub) => {
                            const isSubActive = isAttendanceSubActive(sub.to)
                            return (
                              <NavLink
                                key={sub.to}
                                to={sub.to}
                                className={`flex items-center gap-2 px-3 py-1.5 rounded-xl text-xs transition-all focus:outline-none focus:ring-2 focus:ring-primary-500 ${
                                  isSubActive
                                    ? 'bg-white/10 text-white font-semibold shadow-xs border-l-2 border-[#F16906]'
                                    : 'text-slate-300 hover:bg-slate-800/80 hover:text-white'
                                }`}
                              >
                                <ChevronRight className={`w-3.5 h-3.5 flex-shrink-0 ${isSubActive ? 'text-white font-bold' : 'text-slate-400'}`} />
                                <span className="truncate">{sub.label}</span>
                              </NavLink>
                            )
                          })}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )
            }

            if (item.to === '/examinations') {
              return (
                <div key={item.to} className={`relative group ${isCollapsed ? 'w-full flex justify-center' : 'pt-0.5'}`}>
                  {isCollapsed ? (
                    // Collapsed mode: icon with floating interactive flyout popover
                    <div className="relative group w-full flex justify-center">
                      <NavLink
                        to="/examinations"
                        aria-label="Tests & Results"
                        
                        className={({ isActive }) =>
                          `w-11 h-11 flex items-center justify-center rounded-xl transition-all focus:outline-none focus:ring-2 focus:ring-primary-500 ${
                            isExaminationsActive
                              ? 'text-white shadow-md'
                              : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                          }`
                        }
                      >
                        <Award className="w-5 h-5" />
                      </NavLink>

                      {/* Tooltip */}
                      <div
                        role="tooltip"
                        className="absolute left-full ml-3 top-1/2 -translate-y-1/2 px-2.5 py-1.5 bg-slate-900 text-white text-xs font-semibold rounded-lg shadow-xl border border-slate-700 whitespace-nowrap opacity-0 group-hover:opacity-100 group-focus-within:opacity-100 transition-opacity duration-150 pointer-events-none z-50"
                      >
                        Tests & Results
                      </div>

                      {/* Floating Flyout Menu on Hover */}
                      <div
                        role="group"
                        aria-label="Tests & Results Menu"
                        className="absolute left-full ml-3 top-0 py-2.5 px-1.5 w-56 bg-slate-900 rounded-2xl shadow-2xl border border-slate-700/90 opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all duration-200 pointer-events-auto z-50 text-xs"
                      >
                        <div className="px-3 py-1.5 border-b border-slate-800 text-[11px] font-bold text-slate-400 uppercase tracking-wider">
                          Tests & Results
                        </div>
                        <div className="mt-1 space-y-0.5 max-h-72 overflow-y-auto custom-scrollbar">
                          {examSubItems.map((sub) => {
                            const isSubActive = isExamSubActive(sub.to)
                            return (
                              <NavLink
                                key={sub.to}
                                to={sub.to}
                                className={`flex items-center gap-2 px-2.5 py-1.5 rounded-lg font-medium transition-all ${
                                  isSubActive
                                    ? 'bg-white/10 text-white font-semibold shadow-xs border-l-2 border-[#F16906]'
                                    : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                                }`}
                              >
                                <ChevronRight className={`w-3 h-3 flex-shrink-0 ${isSubActive ? 'text-white' : 'text-slate-400'}`} />
                                <span className="truncate">{sub.label}</span>
                              </NavLink>
                            )
                          })}
                        </div>
                      </div>
                    </div>
                  ) : (
                    // Expanded mode: Clickable parent link + chevron accordion toggle
                    <div>
                      <div
                        className={`w-full flex items-center justify-between rounded-xl font-medium transition-all ${
                          isExaminationsActive
                            ? 'bg-white/10 text-white shadow-sm font-semibold border-l-4 border-[#F16906]'
                            : 'text-slate-300 hover:bg-slate-800/80 hover:text-white'
                        }`}
                      >
                        <NavLink
                          to="/examinations"
                          aria-label="Tests & Results"
                          className="flex-1 flex items-center gap-3 px-3 py-2 min-w-0 focus:outline-none"
                        >
                          <Award className={`w-4 h-4 flex-shrink-0 ${isExaminationsActive ? 'text-[#F16906]' : 'text-purple-400'}`} />
                          <span className="truncate text-xs font-semibold">Tests & Results</span>
                        </NavLink>
                        <button
                          type="button"
                          onClick={toggleExaminationsOpen}
                          aria-expanded={examinationsOpen}
                          aria-label="Toggle Tests & Results Submenu"
                          className="px-2.5 py-2 hover:bg-white/10 rounded-r-xl transition-colors focus:outline-none"
                        >
                          {examinationsOpen ? (
                            <ChevronDown className={`w-4 h-4 flex-shrink-0 ${isExaminationsActive ? 'text-white' : 'text-slate-400'}`} />
                          ) : (
                            <ChevronRight className={`w-4 h-4 flex-shrink-0 ${isExaminationsActive ? 'text-white' : 'text-slate-400'}`} />
                          )}
                        </button>
                      </div>

                      {examinationsOpen && (
                        <div className="pl-3 pr-1 pt-1.5 space-y-1">
                          {examSubItems.map((sub) => {
                            const isSubActive = isExamSubActive(sub.to)
                            return (
                              <NavLink
                                key={sub.to}
                                to={sub.to}
                                className={`flex items-center gap-2 px-3 py-1.5 rounded-xl text-xs transition-all focus:outline-none focus:ring-2 focus:ring-primary-500 ${
                                  isSubActive
                                    ? 'bg-white/10 text-white font-semibold shadow-xs border-l-2 border-[#F16906]'
                                    : 'text-slate-300 hover:bg-slate-800/80 hover:text-white'
                                }`}
                              >
                                <ChevronRight className={`w-3.5 h-3.5 flex-shrink-0 ${isSubActive ? 'text-white font-bold' : 'text-slate-400'}`} />
                                <span className="truncate">{sub.label}</span>
                              </NavLink>
                            )
                          })}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )
            }

            if (item.to === '/fees') {
              return (
                <div key={item.to} className={`relative group ${isCollapsed ? 'w-full flex justify-center' : 'pt-0.5'}`}>
                  {isCollapsed ? (
                    // Collapsed mode: icon with floating interactive flyout popover
                    <div className="relative group w-full flex justify-center">
                      <NavLink
                        to="/fees"
                        aria-label="Fees & Payments"
                        
                        className={({ isActive }) =>
                          `w-11 h-11 flex items-center justify-center rounded-xl transition-all focus:outline-none focus:ring-2 focus:ring-primary-500 ${
                            isFeesActive
                              ? 'text-white shadow-md'
                              : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                          }`
                        }
                      >
                        <CreditCard className="w-5 h-5" />
                      </NavLink>

                      {/* Tooltip */}
                      <div
                        role="tooltip"
                        className="absolute left-full ml-3 top-1/2 -translate-y-1/2 px-2.5 py-1.5 bg-slate-900 text-white text-xs font-semibold rounded-lg shadow-xl border border-slate-700 whitespace-nowrap opacity-0 group-hover:opacity-100 group-focus-within:opacity-100 transition-opacity duration-150 pointer-events-none z-50"
                      >
                        Fees & Payments
                      </div>

                      {/* Floating Flyout Menu on Hover */}
                      <div
                        role="group"
                        aria-label="Fees & Payments Menu"
                        className="absolute left-full ml-3 top-0 py-2.5 px-1.5 w-56 bg-slate-900 rounded-2xl shadow-2xl border border-slate-700/90 opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all duration-200 pointer-events-auto z-50 text-xs"
                      >
                        <div className="px-3 py-1.5 border-b border-slate-800 text-[11px] font-bold text-slate-400 uppercase tracking-wider">
                          Fees & Payments
                        </div>
                        <div className="mt-1 space-y-0.5 max-h-72 overflow-y-auto custom-scrollbar">
                          {feesSubItems.map((sub) => {
                            const isSubActive = isFeesSubActive(sub.to)
                            return (
                              <NavLink
                                key={sub.to}
                                to={sub.to}
                                className={`flex items-center gap-2 px-2.5 py-1.5 rounded-lg font-medium transition-all ${
                                  isSubActive
                                    ? 'bg-white/10 text-white font-semibold shadow-xs border-l-2 border-[#F16906]'
                                    : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                                }`}
                              >
                                <ChevronRight className={`w-3 h-3 flex-shrink-0 ${isSubActive ? 'text-white' : 'text-slate-400'}`} />
                                <span className="truncate">{sub.label}</span>
                              </NavLink>
                            )
                          })}
                        </div>
                      </div>
                    </div>
                  ) : (
                    // Expanded mode: Clickable parent link + chevron accordion toggle
                    <div>
                      <div
                        className={`w-full flex items-center justify-between rounded-xl font-medium transition-all ${
                          isFeesActive
                            ? 'bg-white/10 text-white shadow-sm font-semibold border-l-4 border-[#F16906]'
                            : 'text-slate-300 hover:bg-slate-800/80 hover:text-white'
                        }`}
                      >
                        <NavLink
                          to="/fees"
                          aria-label="Fees & Payments"
                          className="flex-1 flex items-center gap-3 px-3 py-2 min-w-0 focus:outline-none"
                        >
                          <CreditCard className={`w-4 h-4 flex-shrink-0 ${isFeesActive ? 'text-[#F16906]' : 'text-amber-400'}`} />
                          <span className="truncate text-xs font-semibold">Fees & Payments</span>
                        </NavLink>
                        <button
                          type="button"
                          onClick={toggleFeesOpen}
                          aria-expanded={feesOpen}
                          aria-label="Toggle Fees & Payments Submenu"
                          className="px-2.5 py-2 hover:bg-white/10 rounded-r-xl transition-colors focus:outline-none"
                        >
                          {feesOpen ? (
                            <ChevronDown className={`w-4 h-4 flex-shrink-0 ${isFeesActive ? 'text-white' : 'text-slate-400'}`} />
                          ) : (
                            <ChevronRight className={`w-4 h-4 flex-shrink-0 ${isFeesActive ? 'text-white' : 'text-slate-400'}`} />
                          )}
                        </button>
                      </div>

                      {feesOpen && (
                        <div className="pl-3 pr-1 pt-1.5 space-y-1">
                          {feesSubItems.map((sub) => {
                            const isSubActive = isFeesSubActive(sub.to)
                            return (
                              <NavLink
                                key={sub.to}
                                to={sub.to}
                                className={`flex items-center gap-2 px-3 py-1.5 rounded-xl text-xs transition-all focus:outline-none focus:ring-2 focus:ring-primary-500 ${
                                  isSubActive
                                    ? 'bg-white/10 text-white font-semibold shadow-xs border-l-2 border-[#F16906]'
                                    : 'text-slate-300 hover:bg-slate-800/80 hover:text-white'
                                }`}
                              >
                                <ChevronRight className={`w-3.5 h-3.5 flex-shrink-0 ${isSubActive ? 'text-white font-bold' : 'text-slate-400'}`} />
                                <span className="truncate">{sub.label}</span>
                              </NavLink>
                            )
                          })}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )
            }

            if (item.to === '/finance/budgets') {
              return (
                <div key={item.to} className={`relative group ${isCollapsed ? 'w-full flex justify-center' : 'pt-0.5'}`}>
                  {isCollapsed ? (
                    <div className="relative group w-full flex justify-center">
                      <NavLink
                        to="/finance/budgets"
                        aria-label="Budgeting & Forecasting"
                        className={() =>
                          `w-11 h-11 flex items-center justify-center rounded-xl transition-all focus:outline-none focus:ring-2 focus:ring-primary-500 ${
                            isBudgetingActive
                              ? 'text-white shadow-md'
                              : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                          }`
                        }
                      >
                        <TrendingUp className="w-5 h-5" />
                      </NavLink>

                      <div
                        role="tooltip"
                        className="absolute left-full ml-3 top-1/2 -translate-y-1/2 px-2.5 py-1.5 bg-slate-900 text-white text-xs font-semibold rounded-lg shadow-xl border border-slate-700 whitespace-nowrap opacity-0 group-hover:opacity-100 group-focus-within:opacity-100 transition-opacity duration-150 pointer-events-none z-50"
                      >
                        Budgeting &amp; Forecasting
                      </div>

                      <div
                        role="group"
                        aria-label="Budgeting & Forecasting Menu"
                        className="absolute left-full ml-3 top-0 py-2.5 px-1.5 w-56 bg-slate-900 rounded-2xl shadow-2xl border border-slate-700/90 opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all duration-200 pointer-events-auto z-50 text-xs"
                      >
                        <div className="px-3 py-1.5 border-b border-slate-800 text-[11px] font-bold text-slate-400 uppercase tracking-wider">
                          Budgeting &amp; Forecasting
                        </div>
                        <div className="mt-1 space-y-0.5 max-h-72 overflow-y-auto custom-scrollbar">
                          {budgetingSubItems.map((sub) => {
                            const isSubActive = isBudgetingSubActive(sub.to)
                            return (
                              <NavLink
                                key={sub.to}
                                to={sub.to}
                                className={`flex items-center gap-2 px-2.5 py-1.5 rounded-lg font-medium transition-all ${
                                  isSubActive
                                    ? 'bg-white/10 text-white font-semibold shadow-xs border-l-2 border-[#F16906]'
                                    : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                                }`}
                              >
                                <ChevronRight className={`w-3 h-3 flex-shrink-0 ${isSubActive ? 'text-white' : 'text-slate-400'}`} />
                                <span className="truncate">{sub.label}</span>
                              </NavLink>
                            )
                          })}
                        </div>
                      </div>
                    </div>
                  ) : (
                    <div>
                      <div
                        className={`w-full flex items-center justify-between rounded-xl font-medium transition-all ${
                          isBudgetingActive
                            ? 'bg-white/10 text-white shadow-sm font-semibold border-l-4 border-[#F16906]'
                            : 'text-slate-300 hover:bg-slate-800/80 hover:text-white'
                        }`}
                      >
                        <NavLink
                          to="/finance/budgets"
                          aria-label="Budgeting & Forecasting"
                          className="flex-1 flex items-center gap-3 px-3 py-2 min-w-0 focus:outline-none"
                        >
                          <TrendingUp className={`w-4 h-4 flex-shrink-0 ${isBudgetingActive ? 'text-[#F16906]' : 'text-emerald-400'}`} />
                          <span className="truncate text-xs font-semibold">Budgeting &amp; Forecasting</span>
                        </NavLink>
                        <button
                          type="button"
                          onClick={toggleBudgetingOpen}
                          aria-expanded={budgetingOpen}
                          aria-label="Toggle Budgeting & Forecasting Submenu"
                          className="px-2.5 py-2 hover:bg-white/10 rounded-r-xl transition-colors focus:outline-none"
                        >
                          {budgetingOpen ? (
                            <ChevronDown className={`w-4 h-4 flex-shrink-0 ${isBudgetingActive ? 'text-white' : 'text-slate-400'}`} />
                          ) : (
                            <ChevronRight className={`w-4 h-4 flex-shrink-0 ${isBudgetingActive ? 'text-white' : 'text-slate-400'}`} />
                          )}
                        </button>
                      </div>

                      {budgetingOpen && (
                        <div className="pl-3 pr-1 pt-1.5 space-y-1">
                          {budgetingSubItems.map((sub) => {
                            const isSubActive = isBudgetingSubActive(sub.to)
                            return (
                              <NavLink
                                key={sub.to}
                                to={sub.to}
                                className={`flex items-center gap-2 px-3 py-1.5 rounded-xl text-xs transition-all focus:outline-none focus:ring-2 focus:ring-primary-500 ${
                                  isSubActive
                                    ? 'bg-white/10 text-white font-semibold shadow-xs border-l-2 border-[#F16906]'
                                    : 'text-slate-300 hover:bg-slate-800/80 hover:text-white'
                                }`}
                              >
                                <ChevronRight className={`w-3.5 h-3.5 flex-shrink-0 ${isSubActive ? 'text-white font-bold' : 'text-slate-400'}`} />
                                <span className="truncate">{sub.label}</span>
                              </NavLink>
                            )
                          })}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )
            }

            if (item.to === '/courses') {
              return (
                <div key={item.to} className={`relative group ${isCollapsed ? 'w-full flex justify-center' : 'pt-0.5'}`}>
                  {isCollapsed ? (
                    // Collapsed mode: icon with floating interactive flyout popover
                    <div className="relative group w-full flex justify-center">
                      <NavLink
                        to="/courses"
                        aria-label="Study Materials"
                        
                        className={({ isActive }) =>
                          `w-11 h-11 flex items-center justify-center rounded-xl transition-all focus:outline-none focus:ring-2 focus:ring-primary-500 ${
                            isCoursesActive
                              ? 'text-white shadow-md'
                              : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                          }`
                        }
                      >
                        <BookOpen className="w-5 h-5" />
                      </NavLink>

                      {/* Tooltip */}
                      <div
                        role="tooltip"
                        className="absolute left-full ml-3 top-1/2 -translate-y-1/2 px-2.5 py-1.5 bg-slate-900 text-white text-xs font-semibold rounded-lg shadow-xl border border-slate-700 whitespace-nowrap opacity-0 group-hover:opacity-100 group-focus-within:opacity-100 transition-opacity duration-150 pointer-events-none z-50"
                      >
                        Study Materials
                      </div>

                      {/* Floating Flyout Menu on Hover */}
                      <div
                        role="group"
                        aria-label="Study Materials Menu"
                        className="absolute left-full ml-3 top-0 py-2.5 px-1.5 w-56 bg-slate-900 rounded-2xl shadow-2xl border border-slate-700/90 opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all duration-200 pointer-events-auto z-50 text-xs"
                      >
                        <div className="px-3 py-1.5 border-b border-slate-800 text-[11px] font-bold text-slate-400 uppercase tracking-wider">
                          Study Materials & Content
                        </div>
                        <div className="mt-1 space-y-0.5 max-h-72 overflow-y-auto custom-scrollbar">
                          {coursesSubItems.map((sub) => {
                            const isSubActive = isCoursesSubActive(sub.to)
                            return (
                              <NavLink
                                key={sub.to}
                                to={sub.to}
                                className={`flex items-center gap-2 px-2.5 py-1.5 rounded-lg font-medium transition-all ${
                                  isSubActive
                                    ? 'bg-white/10 text-white font-semibold shadow-xs border-l-2 border-[#F16906]'
                                    : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                                }`}
                              >
                                <ChevronRight className={`w-3 h-3 flex-shrink-0 ${isSubActive ? 'text-white' : 'text-slate-400'}`} />
                                <span className="truncate">{sub.label}</span>
                              </NavLink>
                            )
                          })}
                        </div>
                      </div>
                    </div>
                  ) : (
                    // Expanded mode: Accordion parent button + sub-items
                    <div>
                      <div
                        className={`w-full flex items-center justify-between rounded-xl font-medium transition-all ${
                          isCoursesActive
                            ? 'bg-white/10 text-white shadow-sm font-semibold border-l-4 border-[#F16906]'
                            : 'text-slate-300 hover:bg-slate-800/80 hover:text-white'
                        }`}
                      >
                        <NavLink
                          to="/courses"
                          aria-label="Study Materials"
                          className="flex-1 flex items-center gap-3 px-3 py-2 min-w-0 focus:outline-none"
                        >
                          <item.icon className={`w-4 h-4 flex-shrink-0 ${isCoursesActive ? 'text-[#F16906]' : 'text-sky-400'}`} />
                          <span className="truncate text-xs font-semibold">Study Materials</span>
                        </NavLink>
                        <button
                          type="button"
                          onClick={toggleCoursesOpen}
                          aria-expanded={coursesOpen}
                          aria-label="Toggle Courses Submenu"
                          className="px-2.5 py-2 hover:bg-white/10 rounded-r-xl transition-colors focus:outline-none"
                        >
                          {coursesOpen ? (
                            <ChevronDown className={`w-4 h-4 flex-shrink-0 ${isCoursesActive ? 'text-white' : 'text-slate-400'}`} />
                          ) : (
                            <ChevronRight className={`w-4 h-4 flex-shrink-0 ${isCoursesActive ? 'text-white' : 'text-slate-400'}`} />
                          )}
                        </button>
                      </div>

                      {coursesOpen && (
                        <div className="pl-3 pr-1 pt-1.5 space-y-1">
                          {coursesSubItems.map((sub) => {
                            const isSubActive = isCoursesSubActive(sub.to)
                            return (
                              <NavLink
                                key={sub.to}
                                to={sub.to}
                                className={`flex items-center gap-2 px-3 py-1.5 rounded-xl text-xs transition-all focus:outline-none focus:ring-2 focus:ring-primary-500 ${
                                  isSubActive
                                    ? 'bg-white/10 text-white font-semibold shadow-xs border-l-2 border-[#F16906]'
                                    : 'text-slate-300 hover:bg-slate-800/80 hover:text-white'
                                }`}
                              >
                                <ChevronRight className={`w-3.5 h-3.5 flex-shrink-0 ${isSubActive ? 'text-white font-bold' : 'text-slate-400'}`} />
                                <span className="truncate">{sub.label}</span>
                              </NavLink>
                            )
                          })}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )
            }

            if (item.to === '/communication') {
              return (
                <div key={item.to} className={`relative group ${isCollapsed ? 'w-full flex justify-center' : 'pt-0.5'}`}>
                  {isCollapsed ? (
                    // Collapsed mode: icon with floating interactive flyout popover
                    <div className="relative group w-full flex justify-center">
                      <NavLink
                        to="/communication"
                        aria-label="Communication Center"
                        
                        className={({ isActive }) =>
                          `w-11 h-11 flex items-center justify-center rounded-xl transition-all focus:outline-none focus:ring-2 focus:ring-primary-500 ${
                            isCommunicationActive
                              ? 'text-white shadow-md'
                              : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                          }`
                        }
                      >
                        <MessageSquare className="w-5 h-5" />
                      </NavLink>

                      {/* Tooltip */}
                      <div
                        role="tooltip"
                        className="absolute left-full ml-3 top-1/2 -translate-y-1/2 px-2.5 py-1.5 bg-slate-900 text-white text-xs font-semibold rounded-lg shadow-xl border border-slate-700 whitespace-nowrap opacity-0 group-hover:opacity-100 group-focus-within:opacity-100 transition-opacity duration-150 pointer-events-none z-50"
                      >
                        Communication Center
                      </div>

                      {/* Floating Flyout Menu on Hover */}
                      <div
                        role="group"
                        aria-label="Communication Center Menu"
                        className="absolute left-full ml-3 top-0 py-2.5 px-1.5 w-56 bg-slate-900 rounded-2xl shadow-2xl border border-slate-700/90 opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all duration-200 pointer-events-auto z-50 text-xs"
                      >
                        <div className="px-3 py-1.5 border-b border-slate-800 text-[11px] font-bold text-slate-400 uppercase tracking-wider">
                          Communication Center
                        </div>
                        <div className="mt-1 space-y-0.5 max-h-72 overflow-y-auto custom-scrollbar">
                          {communicationSubItems.map((sub) => {
                            const isSubActive = isCommunicationSubActive(sub.to)
                            return (
                              <NavLink
                                key={sub.to}
                                to={sub.to}
                                className={`flex items-center gap-2 px-2.5 py-1.5 rounded-lg font-medium transition-all ${
                                  isSubActive
                                    ? 'bg-white/10 text-white font-semibold shadow-xs border-l-2 border-[#F16906]'
                                    : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                                }`}
                              >
                                <ChevronRight className={`w-3 h-3 flex-shrink-0 ${isSubActive ? 'text-white' : 'text-slate-400'}`} />
                                <span className="truncate">{sub.label}</span>
                              </NavLink>
                            )
                          })}
                        </div>
                      </div>
                    </div>
                  ) : (
                    // Expanded mode: Accordion parent button + sub-items
                    <div>
                      <div
                        className={`w-full flex items-center justify-between rounded-xl font-medium transition-all ${
                          isCommunicationActive
                            ? 'bg-white/10 text-white shadow-sm font-semibold border-l-4 border-[#F16906]'
                            : 'text-slate-300 hover:bg-slate-800/80 hover:text-white'
                        }`}
                      >
                        <NavLink
                          to="/communication"
                          aria-label="Communication Center"
                          className="flex-1 flex items-center gap-3 px-3 py-2 min-w-0 focus:outline-none"
                        >
                          <item.icon className={`w-4 h-4 flex-shrink-0 ${isCommunicationActive ? 'text-[#F16906]' : 'text-violet-400'}`} />
                          <span className="truncate text-xs font-semibold">Communication Center</span>
                        </NavLink>
                        <button
                          type="button"
                          onClick={toggleCommunicationOpen}
                          aria-expanded={communicationOpen}
                          aria-label="Toggle Communication Submenu"
                          className="px-2.5 py-2 hover:bg-white/10 rounded-r-xl transition-colors focus:outline-none"
                        >
                          {communicationOpen ? (
                            <ChevronDown className={`w-4 h-4 flex-shrink-0 ${isCommunicationActive ? 'text-white' : 'text-slate-400'}`} />
                          ) : (
                            <ChevronRight className={`w-4 h-4 flex-shrink-0 ${isCommunicationActive ? 'text-white' : 'text-slate-400'}`} />
                          )}
                        </button>
                      </div>

                      {communicationOpen && (
                        <div className="pl-3 pr-1 pt-1.5 space-y-1">
                          {communicationSubItems.map((sub) => {
                            const isSubActive = isCommunicationSubActive(sub.to)
                            return (
                              <NavLink
                                key={sub.to}
                                to={sub.to}
                                className={`flex items-center gap-2 px-3 py-1.5 rounded-xl text-xs transition-all focus:outline-none focus:ring-2 focus:ring-primary-500 ${
                                  isSubActive
                                    ? 'bg-white/10 text-white font-semibold shadow-xs border-l-2 border-[#F16906]'
                                    : 'text-slate-300 hover:bg-slate-800/80 hover:text-white'
                                }`}
                              >
                                <ChevronRight className={`w-3.5 h-3.5 flex-shrink-0 ${isSubActive ? 'text-white font-bold' : 'text-slate-400'}`} />
                                <span className="truncate">{sub.label}</span>
                              </NavLink>
                            )
                          })}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )
            }

            if (item.to === '/forms') {
              return (
                <div key={item.to} className={`relative group ${isCollapsed ? 'w-full flex justify-center' : 'pt-0.5'}`}>
                  {isCollapsed ? (
                    // Collapsed mode: icon with floating interactive flyout popover
                    <div className="relative group w-full flex justify-center">
                      <NavLink
                        to="/forms"
                        aria-label="Print Forms & KYC"
                        
                        className={({ isActive }) =>
                          `w-11 h-11 flex items-center justify-center rounded-xl transition-all focus:outline-none focus:ring-2 focus:ring-primary-500 ${
                            isFormsActive
                              ? 'text-white shadow-md'
                              : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                          }`
                        }
                      >
                        <Printer className="w-5 h-5" />
                      </NavLink>

                      {/* Tooltip */}
                      <div
                        role="tooltip"
                        className="absolute left-full ml-3 top-1/2 -translate-y-1/2 px-2.5 py-1.5 bg-slate-900 text-white text-xs font-semibold rounded-lg shadow-xl border border-slate-700 whitespace-nowrap opacity-0 group-hover:opacity-100 group-focus-within:opacity-100 transition-opacity duration-150 pointer-events-none z-50"
                      >
                        Print Forms & KYC
                      </div>

                      {/* Floating Flyout Menu on Hover */}
                      <div
                        role="group"
                        aria-label="Print Forms Menu"
                        className="absolute left-full ml-3 top-0 py-2.5 px-1.5 w-60 bg-slate-900 rounded-2xl shadow-2xl border border-slate-700/90 opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all duration-200 pointer-events-auto z-50 text-xs"
                      >
                        <div className="px-3 py-1.5 border-b border-slate-800 text-[11px] font-bold text-slate-400 uppercase tracking-wider">
                          Print Forms Studio
                        </div>
                        <div className="mt-1 space-y-0.5 max-h-72 overflow-y-auto custom-scrollbar">
                          {formsSubItems.map((sub) => {
                            const isSubActive = isFormsSubActive(sub.to)
                            return (
                              <NavLink
                                key={sub.to}
                                to={sub.to}
                                className={`flex items-center gap-2 px-2.5 py-1.5 rounded-lg font-medium transition-all ${
                                  isSubActive
                                    ? 'bg-white/10 text-white font-semibold shadow-xs border-l-2 border-[#F16906]'
                                    : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                                }`}
                              >
                                <ChevronRight className={`w-3.5 h-3.5 flex-shrink-0 ${isSubActive ? 'text-white' : 'text-slate-400'}`} />
                                <span className="truncate">{sub.label}</span>
                              </NavLink>
                            )
                          })}
                        </div>
                      </div>
                    </div>
                  ) : (
                    // Expanded mode: collapsible accordion
                    <div className="space-y-0.5">
                      <div
                        className={`w-full flex items-center justify-between rounded-xl font-medium transition-all ${
                          isFormsActive
                            ? 'bg-white/10 text-white shadow-sm font-semibold border-l-4 border-[#F16906]'
                            : 'text-slate-300 hover:bg-slate-800/80 hover:text-white'
                        }`}
                      >
                        <NavLink
                          to="/forms"
                          aria-label="Print Forms & KYC"
                          className="flex-1 flex items-center gap-3 px-3 py-2 min-w-0 focus:outline-none"
                        >
                          <item.icon className={`w-4 h-4 flex-shrink-0 ${isFormsActive ? 'text-[#F16906]' : 'text-emerald-400'}`} />
                          <span className="truncate text-xs font-semibold">Print Forms & KYC</span>
                        </NavLink>
                        <button
                          type="button"
                          onClick={toggleFormsOpen}
                          aria-expanded={formsOpen}
                          aria-label="Toggle Forms Submenu"
                          className="px-2.5 py-2 hover:bg-white/10 rounded-r-xl transition-colors focus:outline-none"
                        >
                          {formsOpen ? (
                            <ChevronDown className={`w-4 h-4 flex-shrink-0 ${isFormsActive ? 'text-white' : 'text-slate-400'}`} />
                          ) : (
                            <ChevronRight className={`w-4 h-4 flex-shrink-0 ${isFormsActive ? 'text-white' : 'text-slate-400'}`} />
                          )}
                        </button>
                      </div>

                      {formsOpen && (
                        <div className="pl-3 pr-1 pt-1.5 space-y-1">
                          {formsSubItems.map((sub) => {
                            const isSubActive = isFormsSubActive(sub.to)
                            return (
                              <NavLink
                                key={sub.to}
                                to={sub.to}
                                className={`flex items-center gap-2 px-3 py-1.5 rounded-xl text-xs transition-all focus:outline-none focus:ring-2 focus:ring-primary-500 ${
                                  isSubActive
                                    ? 'bg-white/10 text-white font-semibold shadow-xs border-l-2 border-[#F16906]'
                                    : 'text-slate-300 hover:bg-slate-800/80 hover:text-white'
                                }`}
                              >
                                <ChevronRight className={`w-3.5 h-3.5 flex-shrink-0 ${isSubActive ? 'text-white font-bold' : 'text-slate-400'}`} />
                                <span className="truncate">{sub.label}</span>
                              </NavLink>
                            )
                          })}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )
            }

            if (item.to === '/housekeeping') {
              if (!canAccessHousekeeping) return null
              return (
                <div key={item.to} className={`relative group ${isCollapsed ? 'w-full flex justify-center' : 'pt-0.5'}`}>
                  {isCollapsed ? (
                    <div className="relative group w-full flex justify-center">
                      <NavLink
                        to="/housekeeping"
                        aria-label="Housekeeping"
                        
                        className={() =>
                          `w-11 h-11 flex items-center justify-center rounded-xl transition-all focus:outline-none focus:ring-2 focus:ring-primary-500 ${
                            isHousekeepingActive
                              ? 'text-white shadow-md'
                              : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                          }`
                        }
                      >
                        <HardDrive className={`w-5 h-5 ${isHousekeepingActive ? 'text-white' : 'text-emerald-400'}`} />
                      </NavLink>

                      <div
                        role="tooltip"
                        className="absolute left-full ml-3 top-1/2 -translate-y-1/2 px-2.5 py-1.5 bg-slate-900 text-white text-xs font-semibold rounded-lg shadow-xl border border-slate-700 whitespace-nowrap opacity-0 group-hover:opacity-100 group-focus-within:opacity-100 transition-opacity duration-150 pointer-events-none z-50"
                      >
                        Housekeeping
                      </div>

                      <div
                        role="group"
                        aria-label="Housekeeping Menu"
                        className="absolute left-full ml-3 top-0 py-2.5 px-1.5 w-56 bg-slate-900 rounded-2xl shadow-2xl border border-slate-700/90 opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all duration-200 pointer-events-auto z-50 text-xs"
                      >
                        <div className="px-3 py-1.5 border-b border-slate-800 text-[11px] font-bold text-slate-400 uppercase tracking-wider">
                          Housekeeping
                        </div>
                        <div className="mt-1 space-y-0.5 max-h-72 overflow-y-auto custom-scrollbar">
                          {housekeepingSubItems.map((sub) => {
                            const isSubActive = isHousekeepingSubActive(sub.to)
                            return (
                              <NavLink
                                key={sub.to}
                                to={sub.to}
                                className={`flex items-center gap-2 px-2.5 py-1.5 rounded-lg font-medium transition-all ${
                                  isSubActive
                                    ? 'bg-white/10 text-white font-semibold shadow-xs border-l-2 border-[#F16906]'
                                    : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                                }`}
                              >
                                <ChevronRight className={`w-3 h-3 flex-shrink-0 ${isSubActive ? 'text-white' : 'text-slate-400'}`} />
                                <span className="truncate">{sub.label}</span>
                              </NavLink>
                            )
                          })}
                        </div>
                      </div>
                    </div>
                  ) : (
                    <div>
                      <div
                        className={`w-full flex items-center justify-between rounded-xl font-medium transition-all ${
                          isHousekeepingActive
                            ? 'bg-white/10 text-white shadow-sm font-semibold border-l-4 border-[#F16906]'
                            : 'text-slate-300 hover:bg-slate-800/80 hover:text-white'
                        }`}
                      >
                        <NavLink
                          to="/housekeeping"
                          aria-label="Housekeeping"
                          className="flex-1 flex items-center gap-3 px-3 py-2 min-w-0 focus:outline-none"
                        >
                          <HardDrive className={`w-4 h-4 flex-shrink-0 ${isHousekeepingActive ? 'text-[#F16906]' : 'text-emerald-400'}`} />
                          <span className="truncate text-xs font-semibold">Housekeeping</span>
                        </NavLink>
                        <button
                          type="button"
                          onClick={toggleHousekeepingOpen}
                          aria-expanded={housekeepingOpen}
                          aria-label="Toggle Housekeeping Submenu"
                          className="px-2.5 py-2 hover:bg-white/10 rounded-r-xl transition-colors focus:outline-none"
                        >
                          {housekeepingOpen ? (
                            <ChevronDown className={`w-4 h-4 flex-shrink-0 ${isHousekeepingActive ? 'text-white' : 'text-slate-400'}`} />
                          ) : (
                            <ChevronRight className={`w-4 h-4 flex-shrink-0 ${isHousekeepingActive ? 'text-white' : 'text-slate-400'}`} />
                          )}
                        </button>
                      </div>

                      {housekeepingOpen && (
                        <div className="pl-3 pr-1 pt-1.5 space-y-1">
                          {housekeepingSubItems.map((sub) => {
                            const isSubActive = isHousekeepingSubActive(sub.to)
                            return (
                              <NavLink
                                key={sub.to}
                                to={sub.to}
                                className={`flex items-center gap-2 px-3 py-1.5 rounded-xl text-xs transition-all focus:outline-none focus:ring-2 focus:ring-primary-500 ${
                                  isSubActive
                                    ? 'bg-white/10 text-white font-semibold shadow-xs border-l-2 border-[#F16906]'
                                    : 'text-slate-300 hover:bg-slate-800/80 hover:text-white'
                                }`}
                              >
                                <ChevronRight className={`w-3.5 h-3.5 flex-shrink-0 ${isSubActive ? 'text-white font-bold' : 'text-slate-400'}`} />
                                <span className="truncate">{sub.label}</span>
                              </NavLink>
                            )
                          })}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )
            }

            const isItemActive =
              item.to.includes('?')
                ? location.pathname === '/academic' && location.search.includes('settings')
                : location.pathname === item.to || location.pathname.startsWith(`${item.to}/`)

            return (
              <div key={item.to} className={`relative group ${isCollapsed ? 'w-full flex justify-center' : ''}`}>
                <NavLink
                  to={item.to}
                  aria-label={item.label}
                  
                  className={`flex items-center ${
                    isCollapsed ? 'w-11 h-11 justify-center' : 'gap-3 px-3 py-2'
                  } rounded-xl font-medium transition-all focus:outline-none focus:ring-2 focus:ring-primary-500 ${
                    isItemActive
                      ? 'bg-white/10 text-white shadow-sm font-semibold border-l-4 border-[#F16906]'
                      : 'text-slate-300 hover:bg-slate-800/80 hover:text-white'
                  }`}
                >
                  <item.icon className="w-4 h-4 flex-shrink-0" />
                  {!isCollapsed && <span className="truncate">{item.label}</span>}
                </NavLink>

                {/* Tooltip in Collapsed Mode */}
                {isCollapsed && (
                  <div
                    role="tooltip"
                    className="absolute left-full ml-3 top-1/2 -translate-y-1/2 px-2.5 py-1.5 bg-slate-900 text-white text-xs font-semibold rounded-lg shadow-xl border border-slate-700 whitespace-nowrap opacity-0 group-hover:opacity-100 group-focus-within:opacity-100 transition-opacity duration-150 pointer-events-none z-50"
                  >
                    {item.label}
                  </div>
                )}
              </div>
            )
          })}
          </>
          )}
          {isInstitutionAdmin && (
            <div className={`relative group mt-2 pt-2 border-t border-slate-800 ${isCollapsed ? 'w-full flex justify-center' : ''}`}>
              <NavLink
                to="/license-activation"
                aria-label="Software License"
                className={`flex items-center ${
                  isCollapsed ? 'w-11 h-11 justify-center' : 'gap-3 px-3 py-2'
                } rounded-xl font-semibold transition-all focus:outline-none focus:ring-2 focus:ring-primary-500 ${
                  location.pathname === '/license-activation'
                    ? 'bg-white/10 text-white font-semibold shadow-sm border-l-4 border-[#F16906]'
                    : 'text-slate-300 hover:bg-slate-800 hover:text-white border border-slate-700'
                }`}
              >
                <KeyRound className="w-4 h-4 flex-shrink-0" />
                {!isCollapsed && <span className="truncate">Software License</span>}
              </NavLink>

              {isCollapsed && (
                <div
                  role="tooltip"
                  className="absolute left-full ml-3 top-1/2 -translate-y-1/2 px-2.5 py-1.5 bg-slate-900 text-white text-xs font-semibold rounded-lg shadow-xl border border-slate-700 whitespace-nowrap opacity-0 group-hover:opacity-100 group-focus-within:opacity-100 transition-opacity duration-150 pointer-events-none z-50"
                >
                  Software License
                </div>
              )}
            </div>
          )}
          {/* SysAdmin Superuser Link (only for sysadmin / superadmin) */}
          {isUserSysAdmin(user) && (
            <div className={`relative group mt-2 pt-2 border-t border-slate-800 ${isCollapsed ? 'w-full flex justify-center' : ''}`}>
              <NavLink
                to="/sysadmin"
                aria-label="SysAdmin Center"
                className={`flex items-center ${
                  isCollapsed ? 'w-11 h-11 justify-center' : 'gap-3 px-3 py-2'
                } rounded-xl font-bold transition-all focus:outline-none focus:ring-2 focus:ring-primary-500 ${
                  location.pathname === '/sysadmin'
                    ? 'bg-white/10 text-white font-semibold shadow-sm border-l-4 border-[#F16906]'
                    : 'text-violet-400 bg-violet-950/40 hover:bg-violet-900/60 hover:text-white border border-violet-800/40'
                }`}
              >
                <Terminal className="w-4 h-4 flex-shrink-0 text-violet-400" />
                {!isCollapsed && <span className="truncate">SysAdmin Center</span>}
              </NavLink>

              {isCollapsed && (
                <div
                  role="tooltip"
                  className="absolute left-full ml-3 top-1/2 -translate-y-1/2 px-2.5 py-1.5 bg-violet-950 text-violet-200 text-xs font-semibold rounded-lg shadow-xl border border-violet-700 whitespace-nowrap opacity-0 group-hover:opacity-100 group-focus-within:opacity-100 transition-opacity duration-150 pointer-events-none z-50"
                >
                  SysAdmin Center
                </div>
              )}
            </div>
          )}
        </nav>
        {/* Bottom smooth scroll fade mask */}
        <div className="pointer-events-none absolute bottom-0 inset-x-0 h-3 bg-gradient-to-t from-[#0f172a] to-transparent z-10" />
      </div>

        <div className={`px-3 py-2 border-t border-slate-800 ${isCollapsed ? 'flex justify-center' : ''}`}>
          <label
            htmlFor="appearance-preference"
            className={`block text-[11px] font-semibold text-slate-400 mb-1 ${isCollapsed ? 'sr-only' : ''}`}
          >
            Appearance
          </label>
          <select
            id="appearance-preference"
            aria-label="Appearance"
            title="Choose light, dark, or system appearance"
            value={appearancePreference}
            onChange={(event) => {
              if (isAppearancePreference(event.target.value)) {
                setAppearancePreference(event.target.value)
              }
            }}
            className={`h-9 rounded-lg border border-slate-700 bg-slate-800 text-xs text-white focus:outline-none focus:ring-2 focus:ring-orange-400 ${
              isCollapsed ? 'w-12 px-1' : 'w-full px-2'
            }`}
          >
            <option value="light">Light</option>
            <option value="dark">Dark</option>
            <option value="system">System</option>
          </select>
        </div>

        {/* User Profile Footer Card */}
        <div className="px-3 py-4 border-t border-slate-800 bg-slate-950/40">
          {isCollapsed ? (
            <div className="flex flex-col items-center gap-2">
              <div
                className="w-10 h-10 rounded-full bg-gradient-to-tr from-blue-600 to-indigo-600 flex items-center justify-center text-xs font-bold text-white shadow-md cursor-pointer"
                title={`${user?.first_name || 'Admin'} ${user?.last_name || 'User'} (${user?.role || 'admin'})`}
              >
                {user?.first_name?.[0] || 'A'}{user?.last_name?.[0] || 'U'}
              </div>
              <button
                onClick={handleLogout}
                title="Logout"
                aria-label="Logout"
                className="p-2 rounded-xl hover:bg-slate-800 text-slate-400 hover:text-red-400 transition-colors focus:outline-none focus:ring-2 focus:ring-red-500"
              >
                <LogOut className="w-4 h-4" />
              </button>
            </div>
          ) : (
            <div className="flex items-center gap-3 px-3 py-2 rounded-xl bg-slate-800/80 border border-slate-700/60 shadow-sm">
              <div className="w-8 h-8 rounded-full bg-gradient-to-tr from-blue-600 to-indigo-600 flex items-center justify-center text-xs font-bold text-white shadow-md flex-shrink-0">
                {user?.first_name?.[0] || 'A'}{user?.last_name?.[0] || 'U'}
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-semibold truncate text-white">
                  {user?.first_name} {user?.last_name}
                </p>
                <p className="text-xs text-slate-400 capitalize truncate">{user?.role}</p>
              </div>
              <button
                onClick={handleLogout}
                title="Logout"
                aria-label="Logout"
                className="p-1.5 rounded-lg hover:bg-slate-700/80 text-slate-400 hover:text-red-400 transition-colors focus:outline-none focus:ring-2 focus:ring-red-500"
              >
                <LogOut className="w-4 h-4" />
              </button>
            </div>
          )}
        </div>
        {/* PrathamOne EduOS Platform Footnote */}
        {!isCollapsed ? (
          <div className="px-3.5 py-2 border-t border-slate-800/60 bg-slate-950/70 flex items-center justify-between text-[10px] text-slate-400">
            <div className="flex items-center min-w-0 pr-2">
              <SoftwareBrandLogo
                variant="full"
                alt="PrathamOne EduOS"
                className="h-6 w-auto max-w-[170px] object-contain"
              />
            </div>
            <span className="font-mono text-slate-400 text-[9.5px] shrink-0">{liveVersionDisplay}</span>
          </div>
        ) : (
          <div className="py-2.5 px-2 border-t border-slate-800/60 bg-slate-950/70 flex items-center justify-center" title={`${branding.suiteName} ${liveVersionDisplay}`}>
            <SoftwareBrandLogo
              variant="icon"
              alt="PrathamOne EduOS"
              className="h-5 w-auto max-w-[54px] object-contain opacity-90 hover:opacity-100 transition-opacity"
            />
          </div>
        )}
      </aside>
    </>
  )
}
