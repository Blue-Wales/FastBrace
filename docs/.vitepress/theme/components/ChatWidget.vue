<script setup lang="ts">
import { onMounted } from 'vue'

// Base URL of the chat service (replace placeholder with actual endpoint)
const CHAT_BASE_URL = 'http://xx.xx.xx.xx:8081'.replace(/\/+$/, '')

const SCRIPT_ID = 'FastBrace-chat-widget'

onMounted(() => {
  // Prevent duplicate script injection across SPA route transitions
  if (document.getElementById(SCRIPT_ID)) return

  const script = document.createElement('script')
  script.id = SCRIPT_ID
  script.type = 'text/javascript'
  script.src = `${CHAT_BASE_URL}/static/js/chat-widget.js`
  script.onload = () => {
    // chat-widget.js declares top-level const CHAT_WIDGET (not attached to window),
    // so invoke it via an inline classic script in the global lexical scope.
    const init = document.createElement('script')
    init.textContent = `CHAT_WIDGET.initialize({ API_URL: '${CHAT_BASE_URL}', AGENT_ID: 'agent' });`
    document.head.appendChild(init)
  }
  script.onerror = () => {
    // Fail gracefully without blocking documentation browsing
    console.warn(`[FastBrace Docs] Failed to load chat widget: ${script.src}`)
  }
  document.head.appendChild(script)
})
</script>

<template>
  <!-- Rendered dynamically by chat-widget.js; this component only injects the script -->
</template>