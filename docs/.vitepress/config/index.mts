// Project branding layered over the docsite-generated configuration.
import { defineConfig } from 'vitepress'
import managed from '../config.mts'

const name = 'UEAgentDevKit'
const base = managed.base ?? '/'
const repo = 'https://github.com/redtidev1918/UEAgentDevKit'

export default defineConfig({
  ...managed,
  title: name,
  head: [
    ...(managed.head ?? []).filter(([tag, attrs]) => tag !== 'link' || attrs.rel !== 'icon'),
    ['link', { rel: 'icon', type: 'image/svg+xml', href: base + 'logo.svg' }],
  ],
  themeConfig: {
    ...managed.themeConfig,
    logo: { src: '/logo.svg', alt: '' },
  },
  locales: {
    ...managed.locales,
    root: {
      ...managed.locales?.root,
      themeConfig: {
        ...managed.locales?.root?.themeConfig,
        nav: [
          { text: '快速开始', link: '/QUICKSTART' },
          { text: '编辑器连接', link: '/Guides/MCP' },
          { text: '兼容性', link: '/Reference/COMPATIBILITY' },
          { text: 'CLI', link: '/Reference/CLI' },
          { text: '下载', link: '/download' },
          { text: 'GitHub', link: repo },
        ],
      },
    },
    en: {
      ...managed.locales?.en,
      themeConfig: {
        ...managed.locales?.en?.themeConfig,
        nav: [
          { text: 'Quickstart', link: '/en/QUICKSTART' },
          { text: 'Editor & MCP', link: '/en/Guides/MCP' },
          { text: 'Compatibility', link: '/en/Reference/COMPATIBILITY' },
          { text: 'CLI', link: '/en/Reference/CLI' },
          { text: 'Download', link: '/en/download' },
          { text: 'GitHub', link: repo },
        ],
      },
    },
  },
})
