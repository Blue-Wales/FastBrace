<script setup lang="ts">
import { computed } from 'vue'
import { useData } from 'vitepress'

const { lang } = useData()
const isEn = computed(() => lang.value.toLowerCase().startsWith('en'))

interface ChannelItem {
  name: string
  href: string
  desc: string
  logo?: string
  icon?: 'discussions' | 'issues' | 'releases' | 'contributing'
}

const copy = computed<{
  title: string
  subtitle: string
  channels: ChannelItem[]
}>(() =>
  isEn.value
    ? {
        title: 'Community & Resources',
        subtitle:
          'Join architecture discussions, report issues, and follow FastBrace releases on GitHub',
        channels: [
          {
            name: 'GitHub Discussions',
            icon: 'discussions',
            href: 'https://github.com/Blue-Wales/FastBrace/discussions',
            desc: 'Q&A, design proposals & showcase'
          },
          {
            name: 'GitHub Issues',
            icon: 'issues',
            href: 'https://github.com/Blue-Wales/FastBrace/issues',
            desc: 'Bug reports & feature requests'
          },
          {
            name: 'Releases',
            icon: 'releases',
            href: 'https://github.com/Blue-Wales/FastBrace/releases',
            desc: 'Changelogs & version updates'
          },
          {
            name: 'Contributing',
            icon: 'contributing',
            href: 'https://github.com/Blue-Wales/FastBrace/blob/main/CONTRIBUTING.md',
            desc: 'Dev guide & pull request workflow'
          }
        ]
      }
    : {
        title: '关注我们',
        subtitle: '关注官方账号，获取 FastBrace 最新教程、实战视频与版本动态',
        channels: [
          {
            name: 'Bilibili',
            logo: '/media/bilibili.svg',
            href: '#',
            desc: '敬请期待！'
          },
          {
            name: '小红书',
            logo: '/media/xiaohongshu.svg',
            href: '#',
            desc: '敬请期待！'
          },
          {
            name: '抖音',
            logo: '/media/douyin.svg',
            href: '#',
            desc: '敬请期待！'
          },
          {
            name: '微信公众号',
            logo: '/media/wechat-mp.svg',
            href: '#',
            desc: '敬请期待！'
          }
        ]
      }
)
</script>

<template>
  <section class="media-channels">
    <div class="media-channels-container">
      <h2 class="media-channels-title">{{ copy.title }}</h2>
      <p class="media-channels-subtitle">
        {{ copy.subtitle }}
      </p>
      <div class="media-channels-grid">
        <component
          :is="channel.href === '#' ? 'div' : 'a'"
          v-for="channel in copy.channels"
          :key="channel.name"
          class="media-channel-card"
          :class="{ 'is-placeholder': channel.href === '#' }"
          :href="channel.href === '#' ? undefined : channel.href"
          :target="channel.href === '#' ? undefined : '_blank'"
          :rel="channel.href === '#' ? undefined : 'noopener'"
        >
          <img
            v-if="channel.logo"
            class="media-channel-logo"
            :src="channel.logo"
            :alt="channel.name"
          />
          <span v-else class="media-channel-svg" aria-hidden="true">
            <svg
              v-if="channel.icon === 'discussions'"
              viewBox="0 0 24 24"
              width="28"
              height="28"
              fill="none"
              stroke="currentColor"
              stroke-width="1.8"
              stroke-linecap="round"
              stroke-linejoin="round"
            >
              <path
                d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"
              />
            </svg>
            <svg
              v-else-if="channel.icon === 'issues'"
              viewBox="0 0 24 24"
              width="28"
              height="28"
              fill="none"
              stroke="currentColor"
              stroke-width="1.8"
              stroke-linecap="round"
              stroke-linejoin="round"
            >
              <circle cx="12" cy="12" r="10" />
              <circle cx="12" cy="12" r="1.5" fill="currentColor" />
            </svg>
            <svg
              v-else-if="channel.icon === 'releases'"
              viewBox="0 0 24 24"
              width="28"
              height="28"
              fill="none"
              stroke="currentColor"
              stroke-width="1.8"
              stroke-linecap="round"
              stroke-linejoin="round"
            >
              <path
                d="M20.59 13.41 13.42 20.58a2 2 0 0 1-2.83 0L2 12V2h10l8.59 8.59a2 2 0 0 1 0 2.82z"
              />
              <line x1="7" y1="7" x2="7.01" y2="7" />
            </svg>
            <svg
              v-else
              viewBox="0 0 24 24"
              width="28"
              height="28"
              fill="none"
              stroke="currentColor"
              stroke-width="1.8"
              stroke-linecap="round"
              stroke-linejoin="round"
            >
              <circle cx="18" cy="18" r="3" />
              <circle cx="6" cy="6" r="3" />
              <path d="M13 6h3a2 2 0 0 1 2 2v7" />
              <line x1="6" y1="9" x2="6" y2="21" />
            </svg>
          </span>
          <span class="media-channel-name">{{ channel.name }}</span>
          <span class="media-channel-desc">{{ channel.desc }}</span>
        </component>
      </div>
    </div>
  </section>
</template>

<style scoped>
.media-channels {
  padding: 24px 24px 64px;
}

.media-channels-container {
  margin: 0 auto;
  max-width: 1152px;
  text-align: center;
}

.media-channels-title {
  margin: 0 0 8px;
  font-size: 24px;
  font-weight: 700;
  color: var(--vp-c-text-1);
}

.media-channels-subtitle {
  margin: 0 0 28px;
  font-size: 14px;
  color: var(--vp-c-text-2);
}

.media-channels-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
}

.media-channel-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  padding: 24px 16px;
  border-radius: 12px;
  border: 1px solid var(--vp-c-divider, rgba(60, 60, 67, 0.12));
  background: var(--vp-c-bg-soft);
  text-decoration: none;
  transition: transform 0.25s ease, box-shadow 0.25s ease, border-color 0.25s ease;
}

.media-channel-card:not(.is-placeholder):hover {
  transform: translateY(-4px);
  border-color: var(--vp-c-brand-1, #3451b2);
  box-shadow: 0 12px 28px rgba(0, 0, 0, 0.12);
}

.media-channel-card.is-placeholder {
  cursor: default;
  opacity: 0.85;
}

.media-channel-logo {
  width: 48px;
  height: 48px;
  border-radius: 12px;
}

.media-channel-svg {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 48px;
  height: 48px;
  border-radius: 12px;
  background: var(--vp-c-default-soft);
  color: var(--vp-c-brand-1);
}

.media-channel-name {
  font-size: 15px;
  font-weight: 600;
  color: var(--vp-c-text-1);
}

.media-channel-desc {
  font-size: 12px;
  color: var(--vp-c-text-2);
}

@media (max-width: 768px) {
  .media-channels-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}
</style>
