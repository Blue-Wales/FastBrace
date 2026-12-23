import DefaultTheme from 'vitepress/theme'
import Layout from './Layout.vue'
import './custom.css'
// Import Star modal store first so its top-level capture listener registers before VitePress router init
import './star-modal-store'

export default {
  extends: DefaultTheme,
  Layout
}