import { ref } from 'vue'

// Lightweight, non-blocking home Star callout state backed by localStorage.
export const GITHUB_URL = 'https://github.com/Blue-Wales/FastBrace'

const STORAGE_KEY = 'fastbrace-star-banner-dismissed-v1'

export const dismissed = ref(false)

export function initBannerState() {
  if (typeof window === 'undefined') return
  try {
    dismissed.value = window.localStorage.getItem(STORAGE_KEY) === '1'
  } catch {
    dismissed.value = false
  }
}

export function dismissBanner() {
  dismissed.value = true
  if (typeof window === 'undefined') return
  try {
    window.localStorage.setItem(STORAGE_KEY, '1')
  } catch {
    // Ignore storage quota or private-mode restrictions
  }
}
