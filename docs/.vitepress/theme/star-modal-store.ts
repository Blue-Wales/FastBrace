import { ref } from 'vue'

// Shared state and global click interceptor for the Star modal.
// Registered at module top-level (before VitePress createRouter registers its capture-phase
// click listener) so preventDefault() takes effect prior to SPA navigation.

export const GITHUB_URL = 'https://github.com/Blue-Wales/FastBrace'

export const visible = ref(false)
export const quickStartHref = ref('/intro/getting-started')

// Match both Chinese and English Getting Started button labels
const QUICK_START_LABELS = ['快速开始', 'Getting Started']

function onQuickStartClick(e: MouseEvent) {
  const target = (e.target as HTMLElement | null)?.closest(
    '.VPHero a.VPButton'
  ) as HTMLAnchorElement | null
  if (!target) return

  const href = target.getAttribute('href') || ''
  const text = (target.textContent || '').trim()
  const isQuickStart =
    QUICK_START_LABELS.some((label) => text.includes(label)) ||
    href.includes('/intro/getting-started')

  if (isQuickStart) {
    e.preventDefault()
    e.stopPropagation()
    quickStartHref.value = href || '/intro/getting-started'
    visible.value = true
  }
}

if (typeof window !== 'undefined') {
  window.addEventListener('click', onQuickStartClick, true)
}

export function close() {
  visible.value = false
}