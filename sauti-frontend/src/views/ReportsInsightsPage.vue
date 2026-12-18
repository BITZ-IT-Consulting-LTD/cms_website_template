<template>
  <div class="min-h-screen">
    <header class="page-header">
      <div class="container-custom">
        <h1 class="page-header-title">
          Reports <span class="text-primary">&amp;</span> Insights
        </h1>
        <p class="page-header-subtitle">
          Real-time data and statistics from the Sauti 116 Helpline.
        </p>
      </div>
    </header>

    <div class="section-padding !pt-0">
      <div class="container-custom">
        <HelplineStatistics :site-content="siteContent" />
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted } from 'vue'
import HelplineStatistics from '@/components/statistics/HelplineStatistics.vue'
import { useSiteContent } from '@/composables/useSiteContent'

// Same figures and wording as the Resources page.
const siteContent = useSiteContent('resources')
onMounted(() => siteContent.fetchContent())
</script>
