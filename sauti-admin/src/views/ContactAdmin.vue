<template>
  <div class="p-6">
    <PageHeader title="Contact Channels" description="Manage the contact methods shown on the public Contact page" />
    <ContactItemList />
  </div>
</template>

<script setup>
import { PageHeader } from '@/components/admin';
import ContactItemList from '@/components/contacts/ContactItemList.vue';
</script>
