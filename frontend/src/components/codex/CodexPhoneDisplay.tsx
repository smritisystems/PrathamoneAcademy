/**
 * @file        CodexPhoneDisplay.tsx
 * @project     PrathamOne Academy Coaching Institute Management System
 * @module      frontend.components.codex
 *
 * @author      Jawahar R. Mallah
 * @organization Smritisys & AITDL Networks
 * @client      Prashant Academy Coaching Institute
 * @copyright   Copyright (c) 2026 PrathamOne EduOS
 * @license     Proprietary
 *
 * @version     1.0.0
 * @created     2026-12-04
 * @updated     2026-12-04
 *
 * @description Shared SSOT component rendering raw or CodeX CX-masked phone numbers and PIN-guarded dial/WhatsApp actions.
 */

import React, { useState } from 'react'
import { Lock, MessageSquare, Phone, PhoneCall, Unlock } from 'lucide-react'
import QuickDecoderModal from './QuickDecoderModal'

interface CodexPhoneDisplayProps {
  phone?: string | null
  phoneCoded?: string | null
  phoneMasked?: boolean
  canDecode?: boolean
  className?: string
  emptyLabel?: string
  onUnlocked?: (formattedPhone: string) => void
}

export default function CodexPhoneDisplay({
  phone,
  phoneCoded,
  phoneMasked = false,
  canDecode = false,
  className = '',
  emptyLabel = '—',
  onUnlocked,
}: CodexPhoneDisplayProps) {
  const [decoderOpen, setDecoderOpen] = useState(false)
  const [revealedPhone, setRevealedPhone] = useState<string | null>(null)

  const effectiveRaw = revealedPhone || phone
  const isLocked = Boolean(phoneMasked && !revealedPhone)

  if (!isLocked) {
    return (
      <span className={className}>
        {effectiveRaw || emptyLabel}
        {!phoneMasked && phoneCoded ? (
          <span className="ml-1.5 inline-flex items-center px-1.5 py-0.5 rounded bg-amber-50 text-amber-700 border border-amber-200 font-mono text-[10px]">
            {phoneCoded}
          </span>
        ) : null}
      </span>
    )
  }

  return (
    <>
      <span
        className={`inline-flex items-center gap-1 ${className}`}
        onClick={(e) => e.stopPropagation()}
      >
        <span
          className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded bg-amber-50 text-amber-800 border border-amber-200 font-mono text-[11px] font-semibold"
          title={canDecode ? 'Protected by CodeX Privacy Studio — click PIN to unlock' : 'Masked by CodeX Privacy Studio'}
        >
          <Lock className="w-3 h-3 text-amber-600 shrink-0" />
          <span>{phoneCoded || 'CX-HIDDEN'}</span>
        </span>
        {canDecode && phoneCoded && (
          <button
            type="button"
            onClick={() => setDecoderOpen(true)}
            className="inline-flex items-center gap-0.5 px-1.5 py-0.5 rounded bg-slate-100 hover:bg-indigo-50 text-slate-600 hover:text-indigo-700 text-[10px] font-semibold transition-colors"
            title="Unlock real phone number with CodeX PIN"
          >
            <Unlock className="w-2.5 h-2.5" />
            <span>PIN</span>
          </button>
        )}
      </span>

      {decoderOpen && phoneCoded && (
        <QuickDecoderModal
          isOpen={decoderOpen}
          onClose={() => setDecoderOpen(false)}
          initialCode={phoneCoded}
          valueType="phone"
          onDecoded={(formatted) => {
            setRevealedPhone(formatted)
            onUnlocked?.(formatted)
          }}
        />
      )}
    </>
  )
}

interface CodexPhoneActionsProps {
  phone?: string | null
  phoneCoded?: string | null
  phoneMasked?: boolean
  canDecode?: boolean
  variant?: 'icon' | 'dossier'
  iconClassName?: string
  callClassName?: string
  waClassName?: string
  iconSizeClass?: string
}

export function CodexPhoneActions({
  phone,
  phoneCoded,
  phoneMasked = false,
  canDecode = false,
  variant = 'icon',
  callClassName = 'inline-block p-1 rounded-md text-slate-400 hover:text-primary-600 hover:bg-slate-100',
  waClassName = 'inline-block p-1 rounded-md text-slate-400 hover:text-emerald-600 hover:bg-slate-100',
  iconSizeClass = 'w-3.5 h-3.5',
}: CodexPhoneActionsProps) {
  const [decoderOpen, setDecoderOpen] = useState(false)
  const [revealedPhone, setRevealedPhone] = useState<string | null>(null)

  const activePhone = revealedPhone || (!phoneMasked ? phone : null)
  const digits = activePhone?.replace(/[^\d]/g, '') || ''

  if (phoneMasked && !revealedPhone) {
    if (variant === 'dossier') {
      return (
        <>
          <button
            type="button"
            disabled={!canDecode || !phoneCoded}
            onClick={() => setDecoderOpen(true)}
            className="col-span-2 flex items-center justify-center gap-2 px-3 py-2 bg-amber-50 hover:bg-amber-100 disabled:opacity-60 text-amber-800 rounded-xl text-xs font-bold border border-amber-200 transition-colors"
            title={canDecode ? 'Unlock phone number with Director PIN to Call / WhatsApp' : 'Masked by CodeX Privacy Policy'}
          >
            <Lock className="w-3.5 h-3.5 text-amber-600" />
            <span>
              {canDecode && phoneCoded
                ? `Unlock ${phoneCoded} with PIN to Call / WhatsApp`
                : `Contact Protected (${phoneCoded || 'CX-HIDDEN'})`}
            </span>
          </button>
          {decoderOpen && phoneCoded && (
            <QuickDecoderModal
              isOpen={decoderOpen}
              onClose={() => setDecoderOpen(false)}
              initialCode={phoneCoded}
              valueType="phone"
              onDecoded={(formatted) => setRevealedPhone(formatted)}
            />
          )}
        </>
      )
    }

    return (
      <>
        <button
          type="button"
          disabled={!canDecode || !phoneCoded}
          onClick={() => setDecoderOpen(true)}
          className="inline-flex items-center gap-1 px-1.5 py-1 rounded-md bg-amber-50 text-amber-700 hover:bg-amber-100 disabled:opacity-60 text-[10px] font-semibold"
          title={canDecode ? 'Enter CodeX PIN to reveal phone for calling' : 'Phone masked by CodeX Privacy Policy'}
        >
          <Lock className="w-3 h-3" />
          <span>{canDecode ? 'Unlock' : 'Masked'}</span>
        </button>
        {decoderOpen && phoneCoded && (
          <QuickDecoderModal
            isOpen={decoderOpen}
            onClose={() => setDecoderOpen(false)}
            initialCode={phoneCoded}
            valueType="phone"
            onDecoded={(formatted) => setRevealedPhone(formatted)}
          />
        )}
      </>
    )
  }

  if (variant === 'dossier') {
    return (
      <>
        <a
          href={`tel:${activePhone || ''}`}
          className="flex items-center justify-center gap-2 px-3 py-2 bg-emerald-50 hover:bg-emerald-100 text-emerald-800 rounded-xl text-xs font-bold border border-emerald-200 transition-colors"
        >
          <PhoneCall className="w-3.5 h-3.5 text-emerald-600" />
          <span>Call ({activePhone || 'N/A'})</span>
        </a>
        <a
          href={`https://wa.me/${digits}`}
          target="_blank"
          rel="noreferrer"
          className="flex items-center justify-center gap-2 px-3 py-2 bg-emerald-600 hover:bg-emerald-700 text-white rounded-xl text-xs font-bold shadow-xs transition-colors"
        >
          <MessageSquare className="w-3.5 h-3.5" />
          <span>WhatsApp</span>
        </a>
      </>
    )
  }

  return (
    <>
      <a href={`tel:${activePhone || ''}`} className={callClassName} title="Call Prospect">
        <Phone className={iconSizeClass} />
      </a>
      <a
        href={`https://wa.me/${digits}`}
        target="_blank"
        rel="noreferrer"
        className={waClassName}
        title="WhatsApp"
      >
        <MessageSquare className={iconSizeClass} />
      </a>
    </>
  )
}
