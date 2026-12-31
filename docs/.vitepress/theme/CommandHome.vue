<script setup lang="ts">
import { useData, withBase } from 'vitepress'
import { computed, onBeforeUnmount, ref } from 'vue'

type LinkItem = {
  label: string
  link: string
  external?: boolean
}

type WorkflowItem = {
  goal: string
  action: string
  requirement: string
  requirementTone?: 'ready' | 'optional'
  link: string
}

type Landing = {
  name: string
  tagline: string
  description: string
  subdescription: string
  primaryAction: LinkItem
  secondaryAction: LinkItem
  repository: LinkItem
  installCommand: string
  copy: string
  copied: string
  platform: string
  workflows: {
    heading: string
    goalHeader: string
    startHeader: string
    items: WorkflowItem[]
    note: string
  }
  footerLinks: LinkItem[]
}

const { frontmatter } = useData()
const landing = computed(() => frontmatter.value.landing as Landing)
const copied = ref(false)
let copyTimer: ReturnType<typeof setTimeout> | undefined

function resolveHref(item: { link: string; external?: boolean }) {
  return item.external ? item.link : withBase(item.link)
}

async function copyInstall() {
  try {
    await navigator.clipboard.writeText(landing.value.installCommand)
    copied.value = true
    if (copyTimer) clearTimeout(copyTimer)
    copyTimer = setTimeout(() => {
      copied.value = false
    }, 2000)
  } catch {
    copied.value = false
  }
}

onBeforeUnmount(() => {
  if (copyTimer) clearTimeout(copyTimer)
})
</script>

<template>
  <main class="devkit-home">
    <section class="devkit-hero">
      <div class="devkit-hero-inner">
        <h1 class="devkit-tagline">{{ landing.name }}</h1>
        <p class="devkit-description">{{ landing.tagline }}</p>
        <p class="devkit-subdescription">{{ landing.description }}</p>
        <p class="devkit-subdescription">{{ landing.subdescription }}</p>

        <div class="devkit-actions">
          <a class="devkit-btn devkit-btn-primary" :href="resolveHref(landing.primaryAction)">
            <span id="journey-heading">{{ landing.primaryAction.label }}</span>
          </a>
          <a class="devkit-btn devkit-btn-secondary" :href="resolveHref(landing.secondaryAction)">
            {{ landing.secondaryAction.label }}
          </a>
          <a
            class="devkit-btn devkit-btn-ghost"
            :href="landing.repository.link"
            target="_blank"
            rel="noreferrer"
          >
            {{ landing.repository.label }} <span aria-hidden="true">↗</span>
          </a>
        </div>

        <div class="devkit-install-row">
          <div class="devkit-install-box">
            <span class="devkit-prompt" aria-hidden="true">$</span>
            <code>{{ landing.installCommand }}</code>
            <button
              type="button"
              class="devkit-copy-btn"
              @click="copyInstall"
              aria-live="polite"
            >
              {{ copied ? landing.copied : landing.copy }}
            </button>
          </div>
          <p class="devkit-platform">{{ landing.platform }}</p>
        </div>
      </div>
    </section>

    <section class="devkit-section devkit-workflows" aria-labelledby="workflows-heading">
      <div class="devkit-section-head">
        <h2 id="workflows-heading">{{ landing.workflows.heading }}</h2>
      </div>

      <div class="devkit-workflow-table">
        <div class="devkit-workflow-head" aria-hidden="true">
          <span>{{ landing.workflows.goalHeader }}</span>
          <span>{{ landing.workflows.startHeader }}</span>
        </div>
        <ul class="devkit-workflow-list">
          <li v-for="item in landing.workflows.items" :key="item.link">
            <a class="devkit-workflow-row" :href="withBase(item.link)">
              <span class="devkit-workflow-goal">{{ item.goal }}</span>
              <span class="devkit-workflow-dest">
                <span class="devkit-workflow-action">
                  {{ item.action }} <span class="devkit-arrow" aria-hidden="true">→</span>
                </span>
                <span
                  class="devkit-req-pill"
                  :class="item.requirementTone === 'ready' ? 'devkit-req-ready' : 'devkit-req-optional'"
                >
                  {{ item.requirement }}
                </span>
              </span>
            </a>
          </li>
        </ul>
      </div>

      <p class="devkit-workflows-note">{{ landing.workflows.note }}</p>
    </section>

    <footer class="devkit-footer">
      <span class="devkit-footer-meta">{{ landing.platform }}</span>
      <nav id="showcase-heading" class="devkit-footer-nav" aria-label="Footer">
        <a
          v-for="item in landing.footerLinks"
          :key="item.link"
          :href="resolveHref(item)"
          :target="item.external ? '_blank' : undefined"
          :rel="item.external ? 'noreferrer' : undefined"
        >
          {{ item.label }}<span v-if="item.external" aria-hidden="true"> ↗</span>
        </a>
      </nav>
    </footer>
  </main>
</template>
