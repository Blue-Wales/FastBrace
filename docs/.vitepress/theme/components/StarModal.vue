<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { useData } from 'vitepress'
import {
  GITHUB_URL,
  dismissBanner,
  dismissed,
  initBannerState
} from '../star-modal-store'

const { lang } = useData()
const isEn = computed(() => lang.value.toLowerCase().startsWith('en'))

const copy = computed(() =>
  isEn.value
    ? {
        closeAria: 'Dismiss banner',
        text: 'If FastBrace speeds up your backend workflow, consider starring us on GitHub.',
        cta: 'Star on GitHub'
      }
    : {
        closeAria: '关闭提示',
        text: '开源不易，如果 FastBrace 对你的项目有帮助，欢迎在 GitHub 点亮一颗 Star 支持我们。',
        cta: '前往 GitHub Star'
      }
)

onMounted(() => {
  initBannerState()
})
</script>

<template>
  <!-- Non-blocking, dismissible GitHub Star callout banner -->
  <div v-if="!dismissed" class="star-banner-wrap">
    <div class="star-banner" role="region" aria-label="GitHub Star">
      <span class="star-banner-icon" aria-hidden="true">⭐</span>
      <span class="star-banner-text">{{ copy.text }}</span>
      <a
        class="star-banner-cta"
        :href="GITHUB_URL"
        target="_blank"
        rel="noopener"
      >
        {{ copy.cta }} →
      </a>
      <button
        type="button"
        class="star-banner-close"
        :aria-label="copy.closeAria"
        @click="dismissBanner"
      >
        ×
      </button>
    </div>
  </div>
</template>

<style scoped>
.star-banner-wrap {
  padding: 0 24px 20px;
}

.star-banner {
  position: relative;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: center;
  gap: 10px 14px;
  max-width: 1152px;
  margin: 0 auto;
  padding: 10px 40px 10px 18px;
  border-radius: 12px;
  border: 1px solid var(--vp-c-divider);
  background: var(--vp-c-bg-soft);
  font-size: 14px;
  color: var(--vp-c-text-2);
}

.star-banner-icon {
  font-size: 16px;
  line-height: 1;
}

.star-banner-text {
  line-height: 1.5;
}

.star-banner-cta {
  font-weight: 600;
  color: var(--vp-c-brand-1);
  text-decoration: none;
  white-space: nowrap;
}

.star-banner-cta:hover {
  text-decoration: underline;
}

.star-banner-close {
  position: absolute;
  right: 12px;
  top: 50%;
  transform: translateY(-50%);
  padding: 2px 6px;
  font-size: 18px;
  line-height: 1;
  color: var(--vp-c-text-3);
  background: none;
  border: none;
  cursor: pointer;
}

.star-banner-close:hover {
  color: var(--vp-c-text-1);
}
</style>
