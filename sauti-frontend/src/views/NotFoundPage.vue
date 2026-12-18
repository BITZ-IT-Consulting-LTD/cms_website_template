<template>
  <div class="bg-neutral-white section-padding min-h-[80vh] flex items-center">
    <div class="container-custom max-w-3xl text-center pt-10">
      <p class="text-7xl md:text-8xl font-black text-primary leading-none mb-4">404</p>
      <h1 class="text-2xl md:text-4xl font-bold text-secondary mb-4">Page not found</h1>
      <p class="text-base md:text-lg font-semibold text-black/60 max-w-xl mx-auto mb-8">
        The page you are looking for has moved or does not exist. You can go back to the home page or use one of the links below.
      </p>

      <div class="flex flex-col sm:flex-row gap-3 justify-center mb-10">
        <BaseCTA to="/" variant="primary" class="!rounded-full">Go to the home page</BaseCTA>
        <BaseCTA to="/report" variant="outline" class="!rounded-full">Report a case</BaseCTA>
      </div>

      <div class="rounded-2xl bg-neutral-offwhite p-6 mb-8">
        <p class="font-bold text-secondary mb-1 !max-w-none">Need help now?</p>
        <p class="font-semibold text-black/70 !max-w-none">
          Call <a :href="`tel:${hotline}`" class="font-bold text-primary hover:underline">{{ hotline }}</a> free at any time, or email
          <a :href="`mailto:${EMAIL}`" class="font-bold text-primary hover:underline break-all">{{ EMAIL }}</a>.
        </p>
      </div>

      <nav aria-label="Helpful pages" class="flex flex-wrap justify-center gap-x-6 gap-y-2">
        <router-link v-for="link in LINKS" :key="link.to" :to="link.to" class="font-bold text-primary hover:underline">
          {{ link.label }}
        </router-link>
      </nav>
    </div>
  </div>
</template>

<script setup>
  import { computed } from 'vue'
  import BaseCTA from '@/components/common/BaseCTA.vue'
  import { useSettingsStore } from '@/store/settings'

  defineOptions({
    name: 'NotFoundPage'
  })

  const EMAIL = 'sautichl@mglsd.go.ug'
  const LINKS = [
    { to: '/about', label: 'Who We Are' },
    { to: '/news', label: 'News' },
    { to: '/resources', label: 'Resources' },
    { to: '/faqs', label: 'FAQs' },
    { to: '/contact', label: 'Contact Us' },
  ]

  const settingsStore = useSettingsStore()
  const hotline = computed(() => settingsStore.settings.hotline_number || '116')
</script>
