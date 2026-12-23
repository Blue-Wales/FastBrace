<script setup lang="ts">
import DefaultTheme from 'vitepress/theme'
import { useData } from 'vitepress'
import StarModal from './components/StarModal.vue'
import MediaChannels from './components/MediaChannels.vue'
import ChatWidget from './components/ChatWidget.vue'

const { frontmatter } = useData()
</script>

<template>
  <DefaultTheme.Layout>
    <!-- Home page: non-blocking, dismissible Star callout banner -->
    <template v-if="frontmatter.layout === 'home'" #home-hero-after>
      <StarModal />
    </template>
    <!-- Home page: community & media channels section below features -->
    <template v-if="frontmatter.layout === 'home'" #home-features-after>
      <MediaChannels />
    </template>
  </DefaultTheme.Layout>

  <!-- Site-wide floating support chat widget (only loads when VITE_CHAT_BASE_URL is configured) -->
  <ChatWidget />
</template>
