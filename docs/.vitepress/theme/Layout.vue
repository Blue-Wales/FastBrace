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
    <!-- Home page: Star support modal (intercepts Getting Started button) -->
    <template v-if="frontmatter.layout === 'home'" #home-hero-after>
      <StarModal />
    </template>
    <!-- Home page: media channels section below features -->
    <template v-if="frontmatter.layout === 'home'" #home-features-after>
      <MediaChannels />
    </template>
  </DefaultTheme.Layout>

  <!-- Site-wide floating support chat widget -->
  <ChatWidget />
</template>
