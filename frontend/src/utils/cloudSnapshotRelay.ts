/**
 * @file        cloudSnapshotRelay.ts
 * @project     PrathamOne Academy Coaching Institute Management System
 * @module      frontend.utils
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
 * @description Client-side Web Crypto (AES-256-GCM) helper for Zero-Knowledge off-campus parent document sharing via prathamone.com snapshot relay.
 */

const DEFAULT_SNAPSHOT_RELAY_ENDPOINT = 'https://prathamone.com/api/public/snapshot-relay'

function toBase64(bytes: Uint8Array): string {
  let bin = ''
  const chunkSize = 0x8000
  for (let i = 0; i < bytes.length; i += chunkSize) {
    bin += String.fromCharCode(...bytes.subarray(i, i + chunkSize))
  }
  return btoa(bin)
}

function toBase64Url(bytes: Uint8Array): string {
  return toBase64(bytes).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/g, '')
}

export interface CloudSnapshotUploadResult {
  shareUrl: string
  expiresAt: string
  token: string
}

export async function publishEncryptedParentSnapshot(params: {
  blob: Blob
  docType: string
  filename: string
  expiresInHours?: number
  relayEndpoint?: string
}): Promise<CloudSnapshotUploadResult> {
  if (typeof window === 'undefined' || !window.crypto?.subtle) {
    throw new Error('Web Crypto AES-GCM is unavailable in this browser context.')
  }

  const rawBytes = await params.blob.arrayBuffer()
  const rawKey = new Uint8Array(32)
  window.crypto.getRandomValues(rawKey)
  const iv = new Uint8Array(12)
  window.crypto.getRandomValues(iv)

  const aesKey = await window.crypto.subtle.importKey(
    'raw',
    rawKey,
    { name: 'AES-GCM' },
    false,
    ['encrypt'],
  )
  const encryptedBuffer = await window.crypto.subtle.encrypt(
    { name: 'AES-GCM', iv },
    aesKey,
    rawBytes,
  )

  const cipherB64 = toBase64(new Uint8Array(encryptedBuffer))
  const ivB64 = toBase64(iv)
  const keyFragment = toBase64Url(rawKey)

  const endpoint =
    params.relayEndpoint ||
    (typeof import.meta !== 'undefined' && (import.meta as any).env?.VITE_CLOUD_RELAY_URL) ||
    DEFAULT_SNAPSHOT_RELAY_ENDPOINT

  const res = await fetch(endpoint, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      docType: params.docType,
      filename: params.filename,
      mimeType: params.blob.type === 'text/html' ? 'text/html' : 'application/pdf',
      cipherB64,
      ivB64,
      expiresInHours: params.expiresInHours ?? 168,
    }),
  })

  const data = await res.json().catch(() => null)
  if (!res.ok || !data || !data.ok || !data.shareUrl) {
    throw new Error(data?.error || `Cloud snapshot relay returned HTTP ${res.status}`)
  }

  return {
    shareUrl: `${data.shareUrl}#k=${keyFragment}`,
    expiresAt: data.expiresAt,
    token: data.token,
  }
}
