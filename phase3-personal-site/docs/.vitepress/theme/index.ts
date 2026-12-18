import { h } from 'vue'
import DefaultTheme from 'vitepress/theme'
import type { Theme } from 'vitepress'
import HomeLanding from './components/HomeLanding.vue'
import BlogIndex from './components/BlogIndex.vue'
import LabIndex from './components/LabIndex.vue'
import AirLinkShowcase from './components/AirLinkShowcase.vue'
import AiSettingsModal from './components/AiSettingsModal.vue'
import AiSettingsTrigger from './components/AiSettingsTrigger.vue'
import GitAvatarLink from './components/GitAvatarLink.vue'
import PageBackNav from './components/PageBackNav.vue'
import Stm32Calc from './components/Stm32Calc.vue'
import Stm32ManualSearch from './components/Stm32ManualSearch.vue'
import './custom.css'

export default {
  extends: DefaultTheme,
  Layout() {
    return h(DefaultTheme.Layout, null, {
      'nav-bar-content-after': () => [h(AiSettingsTrigger), h(GitAvatarLink)],
      'layout-bottom': () => h(AiSettingsModal),
      'doc-before': () => h(PageBackNav),
      'doc-after': () => h('div', { style: 'margin-top: 2.5rem;' }, [h(PageBackNav)])
    })
  },
  enhanceApp({ app }) {
    app.component('HomeLanding', HomeLanding)
    app.component('BlogIndex', BlogIndex)
    app.component('LabIndex', LabIndex)
    app.component('AirLinkShowcase', AirLinkShowcase)
    app.component('PageBackNav', PageBackNav)
    app.component('Stm32Calc', Stm32Calc)
    app.component('Stm32ManualSearch', Stm32ManualSearch)
  }
} satisfies Theme
