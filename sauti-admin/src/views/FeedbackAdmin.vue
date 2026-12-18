<template>
    <div class="p-6">
        <!-- Page Header -->
        <PageHeader title="General Feedback"
            description="View and manage messages submitted via the website contact form."
            action-label="Download All (CSV)" :action-icon="ArrowDownTrayIcon" @action="toggleExportPanel" />

        <!-- CSV Export: optional date range, defaults to everything when left blank -->
        <div v-if="showExportPanel" class="-mt-2 mb-6 bg-white border border-gray-200 rounded-2xl shadow-sm p-4 flex flex-wrap items-end gap-4">
            <div>
                <label class="block text-xs font-black uppercase tracking-wider text-gray-500 mb-1">From</label>
                <input type="date" v-model="exportDateFrom"
                    class="px-3 py-2 border border-gray-200 rounded-xl text-sm text-gray-700 focus:outline-none focus:ring-2 focus:ring-gray-900" />
            </div>
            <div>
                <label class="block text-xs font-black uppercase tracking-wider text-gray-500 mb-1">To</label>
                <input type="date" v-model="exportDateTo"
                    class="px-3 py-2 border border-gray-200 rounded-xl text-sm text-gray-700 focus:outline-none focus:ring-2 focus:ring-gray-900" />
            </div>
            <button @click="downloadAllCsv"
                class="px-4 py-2 bg-gray-900 text-white text-xs font-black uppercase tracking-wider rounded-xl hover:bg-gray-800 transition-all shadow-md">
                Download
            </button>
            <button @click="showExportPanel = false; exportDateFrom = ''; exportDateTo = ''"
                class="px-4 py-2 text-xs font-black uppercase tracking-wider rounded-xl text-gray-400 hover:text-gray-700 transition-all">
                Cancel
            </button>
            <p class="w-full text-xs text-gray-400">Leave both blank to download everything in the current status filter.</p>
        </div>

        <!-- Stats -->
        <StatsGrid>
            <StatCard label="May Need Help" :value="stats.urgent" :icon="ExclamationTriangleIcon" color="red" />
            <StatCard label="Total Messages" :value="stats.total" :icon="ChatBubbleLeftRightIcon" color="blue" />
            <StatCard label="Pending Review" :value="stats.pending" :icon="ClockIcon" color="amber" />
            <StatCard label="Reviewed" :value="stats.processed" :icon="CheckCircleIcon" color="green" />
        </StatsGrid>

        <!-- Status Filter -->
        <div class="flex flex-wrap items-center gap-2 mb-4">
            <button v-for="tab in statusTabs" :key="tab.key" @click="statusFilter = tab.key"
                class="px-4 py-2 rounded-xl text-xs font-black uppercase tracking-wider transition-all border"
                :class="statusFilter === tab.key
                    ? 'bg-gray-900 text-white border-gray-900 shadow-md'
                    : 'bg-white text-gray-500 border-gray-200 hover:border-gray-300'">
                {{ tab.label }}
                <span class="ml-1.5 px-1.5 py-0.5 rounded-full text-[10px]"
                    :class="statusFilter === tab.key ? 'bg-white/20' : 'bg-gray-100'">
                    {{ tab.count }}
                </span>
            </button>
        </div>

        <!-- Date and text filters -->
        <div class="flex flex-wrap items-center gap-3 mb-8">
            <input v-model="searchQuery" type="search" placeholder="Search name, email or message..."
                aria-label="Search messages"
                class="flex-1 min-w-[14rem] px-4 py-2 border border-gray-200 rounded-xl text-sm bg-white focus:outline-none focus:ring-2 focus:ring-gray-900" />
            <label for="feedback-from" class="text-sm text-gray-600">Received from</label>
            <input id="feedback-from" v-model="filterDateFrom" type="date" :max="filterDateTo || undefined"
                class="px-3 py-2 border border-gray-200 rounded-xl text-sm text-gray-700 bg-white focus:outline-none focus:ring-2 focus:ring-gray-900" />
            <label for="feedback-to" class="text-sm text-gray-600">to</label>
            <input id="feedback-to" v-model="filterDateTo" type="date" :min="filterDateFrom || undefined"
                class="px-3 py-2 border border-gray-200 rounded-xl text-sm text-gray-700 bg-white focus:outline-none focus:ring-2 focus:ring-gray-900" />
            <button v-if="hasFilters" type="button" @click="clearFilters"
                class="px-3 py-2 text-sm font-medium text-red-600 hover:text-red-800">
                Clear
            </button>
        </div>

        <!-- Possible requests for help -->
        <div v-if="stats.urgent" class="mb-8 bg-red-50 border border-red-200 rounded-2xl p-4 flex flex-wrap items-center gap-3" role="status">
            <ExclamationTriangleIcon class="h-6 w-6 text-red-600 shrink-0" />
            <p class="flex-1 min-w-[16rem] text-sm text-red-900">
                <strong>{{ stats.urgent }} {{ stats.urgent === 1 ? 'message looks' : 'messages look' }} like a request for help.</strong>
                Please read {{ stats.urgent === 1 ? 'it' : 'them' }} first. This check only looks for certain words, so it can miss one: read every message.
            </p>
            <button v-if="statusFilter !== 'urgent'" type="button" @click="statusFilter = 'urgent'"
                class="px-4 py-2 bg-red-600 text-white text-xs font-black rounded-xl hover:bg-red-700">Show</button>
        </div>

        <!-- Loading State -->
        <LoadingState v-if="loading" message="Loading messages..." />

        <!-- Empty State -->
        <EmptyState v-else-if="messages.length === 0" title="No Messages Found"
            message="When users submit feedback on the contact page, they will appear here."
            :icon="ChatBubbleLeftRightIcon" />

        <p v-else-if="filteredMessages.length === 0" class="text-center text-sm text-gray-500 py-12">
            No messages match these filters.
        </p>

        <!-- Messages List: grouped when "All" is selected, flat single list otherwise -->
        <div v-else class="space-y-10">
            <section v-for="group in visibleSections" :key="group.key">
                <h2 v-if="group.showHeading" class="text-sm font-black uppercase tracking-wider mb-4 flex items-center gap-2" :class="group.headingClass">
                    <span class="w-2 h-2 rounded-full" :class="group.dotClass"></span>
                    {{ group.title }} ({{ group.items.length }})
                </h2>
                <p v-if="group.items.length === 0" class="text-sm text-gray-400 italic px-1">{{ group.emptyText }}</p>
                <div v-else class="space-y-4">
                    <div v-for="msg in group.items" :key="msg.id"
                        class="bg-white rounded-3xl shadow-sm border overflow-hidden group hover:shadow-lg transition-all duration-300"
                        :class="msg.needs_urgent_attention ? 'border-red-300 bg-red-50/40' : msg.is_archived ? 'border-gray-200 bg-gray-50/40' : (msg.is_processed ? 'border-green-100 bg-green-50/20' : 'border-gray-100')">
                        <div class="p-6 flex flex-col md:flex-row gap-6">
                            <div class="flex-1 min-w-0">
                                <div class="flex flex-wrap items-center gap-3 mb-2">
                                    <h3 class="text-lg font-bold text-gray-900">
                                        <button type="button" class="text-left hover:underline" @click="openMessage(msg)">{{ msg.name || 'Anonymous User' }}</button>
                                    </h3>
                                    <span v-if="msg.needs_urgent_attention" class="text-xs font-bold px-2.5 py-1 rounded-full bg-red-600 text-white">May need help</span>
                                    <router-link v-if="msg.report" :to="`/reports/${msg.report}`"
                                        class="text-xs font-bold px-2.5 py-1 rounded-full bg-indigo-50 text-indigo-700 border border-indigo-100 hover:underline">
                                        Case {{ msg.report_reference }}
                                    </router-link>
                                    <span v-if="msg.email" class="text-sm text-blue-600 font-medium">{{ msg.email }}</span>
                                    <span class="text-xs text-gray-400 font-bold ml-auto">{{ formatDate(msg.submitted_at) }}</span>
                                </div>
                                <p class="text-gray-700 leading-relaxed bg-gray-50/50 p-4 rounded-2xl border border-gray-100 cursor-pointer hover:border-gray-300 whitespace-pre-line break-words line-clamp-4"
                                    @click="openMessage(msg)">{{ msg.message }}</p>
                                <button type="button" class="mt-2 text-xs font-bold text-blue-600 hover:underline" @click="openMessage(msg)">
                                    Open message
                                </button>
                                <p v-if="msg.is_processed && msg.reviewed_by_name" class="mt-2 text-xs text-green-700 font-semibold">
                                    Reviewed by {{ msg.reviewed_by_name }}<span v-if="msg.reviewed_at"> · {{ formatDate(msg.reviewed_at) }}</span>
                                </p>
                            </div>
                            <div class="flex md:flex-col justify-between items-end shrink-0 gap-4">
                                <span v-if="msg.is_archived" class="flex items-center gap-1.5 text-xs font-bold px-3 py-1.5 rounded-full bg-gray-100 text-gray-500 border border-gray-200">
                                    <span class="w-2 h-2 rounded-full bg-gray-400"></span>
                                    Archived
                                </span>
                                <span v-else class="flex items-center gap-1.5 text-xs font-bold px-3 py-1.5 rounded-full"
                                    :class="msg.is_processed ? 'bg-green-50 text-green-700 border border-green-100' : 'bg-amber-50 text-amber-700 border border-amber-100'">
                                    <span class="w-2 h-2 rounded-full"
                                        :class="msg.is_processed ? 'bg-green-500' : 'bg-amber-500 animate-pulse'"></span>
                                    {{ msg.is_processed ? 'Reviewed' : 'Pending' }}
                                </span>
                                <div class="flex flex-wrap justify-end gap-2">
                                    <button v-if="canCreateCases && !msg.report && !msg.is_archived" @click="openMessage(msg, true)"
                                        class="px-4 py-2 bg-red-600 text-white text-xs font-black rounded-xl hover:bg-red-700 transition-all">
                                        Create Case
                                    </button>
                                    <button @click="downloadOne(msg.id)"
                                        class="p-2 bg-blue-50 hover:bg-blue-100 rounded-xl text-blue-500 hover:text-blue-700 transition-all border border-transparent hover:border-blue-200"
                                        title="Download PDF">
                                        <ArrowDownTrayIcon class="h-5 w-5" />
                                    </button>
                                    <template v-if="!msg.is_archived">
                                        <button v-if="!msg.is_processed" @click="setProcessed(msg.id, true)"
                                            class="px-4 py-2 bg-blue-600 text-white text-xs font-black rounded-xl hover:bg-blue-700 transition-all shadow-md shadow-blue-100">
                                            Mark Reviewed
                                        </button>
                                        <button v-else @click="setProcessed(msg.id, false)"
                                            class="px-4 py-2 bg-gray-100 text-gray-600 text-xs font-black rounded-xl hover:bg-gray-200 transition-all">
                                            Mark Unreviewed
                                        </button>
                                        <button @click="setArchived(msg.id, true)"
                                            class="p-2 bg-gray-50 hover:bg-gray-200 rounded-xl text-gray-400 hover:text-gray-700 transition-all border border-transparent hover:border-gray-200"
                                            title="Archive">
                                            <ArchiveBoxIcon class="h-5 w-5" />
                                        </button>
                                    </template>
                                    <button v-else @click="setArchived(msg.id, false)"
                                        class="px-4 py-2 bg-gray-100 text-gray-600 text-xs font-black rounded-xl hover:bg-gray-200 transition-all">
                                        Unarchive
                                    </button>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </section>
        </div>

        <!-- Full message, and the form that turns it into a case -->
        <FormModal :is-open="!!selected" :title="creatingCase ? 'Create a case from this message' : 'Message'"
            :submit-label="modalSubmitLabel" :cancel-label="creatingCase ? 'Cancel' : 'Close'"
            :loading="savingCase" loading-label="Saving..." :submit-disabled="creatingCase && !caseForm.category"
            @close="closeMessage" @submit="submitModal">
            <div v-if="selected" class="space-y-5">
                <dl class="grid grid-cols-1 sm:grid-cols-2 gap-4 text-sm">
                    <div>
                        <dt class="text-gray-500">From</dt>
                        <dd class="font-medium text-gray-900">{{ selected.name || 'Anonymous User' }}</dd>
                    </div>
                    <div>
                        <dt class="text-gray-500">Email</dt>
                        <dd class="font-medium break-all">
                            <a v-if="selected.email" :href="`mailto:${selected.email}`" class="text-blue-600 hover:underline">{{ selected.email }}</a>
                            <span v-else class="text-gray-400 italic">Not provided</span>
                        </dd>
                    </div>
                    <div>
                        <dt class="text-gray-500">Received</dt>
                        <dd class="font-medium text-gray-900">{{ formatDate(selected.submitted_at) }}</dd>
                    </div>
                    <div>
                        <dt class="text-gray-500">Case</dt>
                        <dd class="font-medium">
                            <router-link v-if="selected.report" :to="`/reports/${selected.report}`" class="text-blue-600 hover:underline">{{ selected.report_reference }}</router-link>
                            <span v-else class="text-gray-400 italic">No case created</span>
                        </dd>
                    </div>
                </dl>

                <p class="text-gray-800 leading-relaxed whitespace-pre-line break-words bg-gray-50 border border-gray-200 rounded-xl p-4">{{ selected.message }}</p>

                <form v-if="creatingCase" class="space-y-4 border-t border-gray-200 pt-5" @submit.prevent="submitModal">
                    <p class="text-sm text-gray-600">
                        The message becomes the case description, and the name and email are copied over. The case appears in
                        Reports &amp; Cases as Pending Review, and this message is marked as reviewed.
                    </p>
                    <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
                        <div>
                            <label for="case-category" class="block text-sm font-medium text-gray-700 mb-1">Category *</label>
                            <select id="case-category" v-model="caseForm.category" required :class="inputClass">
                                <option value="" disabled>Choose one</option>
                                <option v-for="(label, value) in REPORT_CATEGORIES" :key="value" :value="value">{{ label }}</option>
                            </select>
                        </div>
                        <div>
                            <label for="case-for" class="block text-sm font-medium text-gray-700 mb-1">Reporting for</label>
                            <select id="case-for" v-model="caseForm.reporting_for" :class="inputClass">
                                <option v-for="(label, value) in REPORTING_FOR" :key="value" :value="value">{{ label }}</option>
                            </select>
                        </div>
                        <div>
                            <label for="case-phone" class="block text-sm font-medium text-gray-700 mb-1">Phone</label>
                            <input id="case-phone" v-model.trim="caseForm.contact_phone" type="tel" maxlength="20" :class="inputClass" />
                        </div>
                        <div>
                            <label for="case-location" class="block text-sm font-medium text-gray-700 mb-1">Location</label>
                            <input id="case-location" v-model.trim="caseForm.location" type="text" maxlength="200" :class="inputClass" />
                        </div>
                    </div>
                    <div>
                        <label for="case-notes" class="block text-sm font-medium text-gray-700 mb-1">Internal notes</label>
                        <textarea id="case-notes" v-model.trim="caseForm.notes" rows="3" :class="inputClass"></textarea>
                    </div>
                    <p v-if="caseError" role="alert" class="text-sm text-red-700 bg-red-50 rounded-lg p-3">{{ caseError }}</p>
                </form>
            </div>
        </FormModal>
    </div>
</template>

<script setup>
    import { ref, reactive, computed, onMounted, watch } from 'vue';
    import { useRouter, useRoute } from 'vue-router';
    import { api, downloadBlobResponse } from '@/utils/api';
    import { useToast } from 'vue-toastification';
    import { PageHeader, StatsGrid, StatCard, LoadingState, EmptyState, FormModal } from '@/components/admin';
    import { useAuthStore } from '@/stores/auth';
    import { apiErrorMessage, inDateRange, searchText } from '@/utils/filters';
    import { REPORT_CATEGORIES, REPORTING_FOR } from '@/utils/reportLabels';
    import {
        ChatBubbleLeftRightIcon,
        ClockIcon,
        CheckCircleIcon,
        ArchiveBoxIcon,
        ExclamationTriangleIcon,
        ArrowDownTrayIcon
    } from '@heroicons/vue/24/outline';

    const router = useRouter();
    const route = useRoute();
    const toast = useToast();
    const messages = ref([]);
    const loading = ref(true);
    const showExportPanel = ref(false);
    const exportDateFrom = ref('');
    const exportDateTo = ref('');

    const searchQuery = ref('');
    const filterDateFrom = ref('');
    const filterDateTo = ref('');
    const hasFilters = computed(() => !!(searchQuery.value || filterDateFrom.value || filterDateTo.value));
    const clearFilters = () => {
        searchQuery.value = '';
        filterDateFrom.value = '';
        filterDateTo.value = '';
    };

    const VALID_STATUSES = ['all', 'urgent', 'pending', 'reviewed', 'archived'];
    const statusFilter = ref(VALID_STATUSES.includes(route.query.status) ? route.query.status : 'all');

    // Keep the selection in the URL so a refresh (or navigating away and back)
    // doesn't bounce the admin back to "All" while working through the archive.
    watch(statusFilter, (value) => {
        router.replace({ query: { ...route.query, status: value === 'all' ? undefined : value } });
    });

    const stats = computed(() => {
        const active = messages.value.filter(m => !m.is_archived);
        return {
            urgent: messages.value.filter(m => m.needs_urgent_attention).length,
            total: messages.value.length,
            pending: active.filter(m => !m.is_processed).length,
            processed: active.filter(m => m.is_processed).length,
        };
    });

    const filteredMessages = computed(() => {
        const search = searchQuery.value.trim().toLowerCase();
        return messages.value.filter(m =>
            inDateRange(m.submitted_at, filterDateFrom.value, filterDateTo.value) &&
            (!search || searchText(m.name, m.email, m.message, m.report_reference).includes(search))
        );
    });
    const urgentMessages = computed(() => filteredMessages.value.filter(m => m.needs_urgent_attention));
    const pendingMessages = computed(() => filteredMessages.value.filter(m => !m.is_processed && !m.is_archived));
    const reviewedMessages = computed(() => filteredMessages.value.filter(m => m.is_processed && !m.is_archived));
    const archivedMessages = computed(() => filteredMessages.value.filter(m => m.is_archived));

    const statusTabs = computed(() => [
        { key: 'all', label: 'All', count: filteredMessages.value.length },
        { key: 'urgent', label: 'May need help', count: urgentMessages.value.length },
        { key: 'pending', label: 'Pending', count: pendingMessages.value.length },
        { key: 'reviewed', label: 'Reviewed', count: reviewedMessages.value.length },
        { key: 'archived', label: 'Archived', count: archivedMessages.value.length },
    ]);

    // The three groups, reused both for the "All" grouped view and (filtered
    // to a single entry) for a specific status's flat view, so the card
    // markup is defined exactly once.
    const groups = computed(() => [
        {
            key: 'pending',
            title: 'Pending Review',
            items: pendingMessages.value,
            headingClass: 'text-amber-600',
            dotClass: 'bg-amber-500 animate-pulse',
            emptyText: 'No feedback is waiting to be reviewed.',
        },
        {
            key: 'reviewed',
            title: 'Reviewed / Read',
            items: reviewedMessages.value,
            headingClass: 'text-green-600',
            dotClass: 'bg-green-500',
            emptyText: 'No messages have been reviewed yet.',
        },
        {
            key: 'archived',
            title: 'Archived',
            items: archivedMessages.value,
            headingClass: 'text-gray-500',
            dotClass: 'bg-gray-400',
            emptyText: 'No messages have been archived.',
        },
    ]);

    const visibleSections = computed(() => {
        if (statusFilter.value === 'all') {
            return groups.value.map(g => ({ ...g, showHeading: true }));
        }
        if (statusFilter.value === 'urgent') {
            return [{ key: 'urgent', showHeading: false, items: urgentMessages.value, emptyText: 'No unread message looks like a request for help. The check only looks for certain words, so please still read every message.' }];
        }
        const match = groups.value.find(g => g.key === statusFilter.value);
        return match ? [{ ...match, showHeading: false, emptyText: 'No messages in this status.' }] : [];
    });

    const fetchMessages = async () => {
        loading.value = true;
        try {
            const response = await api.feedback.list();
            messages.value = response.data.results || response.data;
        } catch (error) {
            console.error('Error fetching feedback:', error);
            toast.error('Failed to load feedback messages');
        } finally {
            loading.value = false;
        }
    };

    // ---- Message dialog and "create case" ----
    const authStore = useAuthStore();
    const canCreateCases = computed(() => authStore.hasPermission('manage_reports'));
    const inputClass = 'w-full px-3 py-2 border border-gray-300 rounded-lg text-sm bg-white focus:outline-none focus:ring-2 focus:ring-gray-900';

    const selected = ref(null);
    const creatingCase = ref(false);
    const savingCase = ref(false);
    const caseError = ref('');
    const caseForm = reactive({});

    const modalSubmitLabel = computed(() => {
        if (creatingCase.value) return 'Create Case';
        if (selected.value?.report) return 'Open Case';
        if (canCreateCases.value) return 'Create Case from Message';
        return selected.value?.is_processed ? 'Mark Unreviewed' : 'Mark Reviewed';
    });

    const openMessage = (msg, startCase = false) => {
        selected.value = msg;
        creatingCase.value = startCase;
        caseError.value = '';
        Object.assign(caseForm, { category: '', reporting_for: 'UNSPECIFIED', contact_phone: '', location: '', notes: '' });
    };

    const closeMessage = () => {
        selected.value = null;
        creatingCase.value = false;
    };

    const submitModal = async () => {
        const msg = selected.value;
        if (!creatingCase.value) {
            if (msg.report) return router.push(`/reports/${msg.report}`);
            if (canCreateCases.value) {
                creatingCase.value = true;
                return;
            }
            await setProcessed(msg.id, !msg.is_processed);
            return closeMessage();
        }

        savingCase.value = true;
        caseError.value = '';
        try {
            const { data } = await api.feedback.convert(msg.id, { ...caseForm });
            toast.success(`Case ${data.report_reference} created`);
            closeMessage();
            await fetchMessages();
        } catch (error) {
            console.error('Error creating case from feedback:', error);
            caseError.value = apiErrorMessage(error, 'The case could not be created. Please try again.');
        } finally {
            savingCase.value = false;
        }
    };

    const setProcessed = async (id, value) => {
        try {
            await api.feedback.update(id, { is_processed: value });
            toast.success(value ? 'Message marked as reviewed' : 'Message moved back to pending');
            await fetchMessages();
        } catch (error) {
            console.error('Error updating message:', error);
            toast.error('Failed to update message');
        }
    };

    const setArchived = async (id, value) => {
        try {
            await api.feedback.update(id, { is_archived: value });
            toast.success(value ? 'Message archived' : 'Message restored');
            await fetchMessages();
        } catch (error) {
            console.error('Error updating message:', error);
            toast.error('Failed to update message');
        }
    };

    const downloadOne = async (id) => {
        try {
            const response = await api.feedback.exportPdf(id);
            downloadBlobResponse(response, `feedback-${id}.pdf`);
        } catch (error) {
            console.error('Error downloading feedback PDF:', error);
            toast.error('Failed to download PDF');
        }
    };

    // The download starts from the dates the list is filtered by.
    const toggleExportPanel = () => {
        showExportPanel.value = !showExportPanel.value;
        if (showExportPanel.value) {
            exportDateFrom.value = filterDateFrom.value;
            exportDateTo.value = filterDateTo.value;
        }
    };

    const downloadAllCsv = async () => {
        try {
            // The server has no "may need help" filter, so that tab downloads everything.
            const exportStatus = statusFilter.value === 'urgent' ? 'all' : statusFilter.value;
            const params = { status: exportStatus };
            if (exportDateFrom.value) params.date_from = exportDateFrom.value;
            if (exportDateTo.value) params.date_to = exportDateTo.value;

            const response = await api.feedback.exportCsv(params);

            let fallbackName;
            if (exportDateFrom.value || exportDateTo.value) {
                const from = exportDateFrom.value || 'start';
                const to = exportDateTo.value || 'present';
                fallbackName = `general-feedback-${exportStatus}-${from}_to_${to}.csv`;
            } else {
                const today = new Date().toISOString().split('T')[0];
                fallbackName = `general-feedback-${exportStatus}-${today}.csv`;
            }
            downloadBlobResponse(response, fallbackName);
        } catch (error) {
            console.error('Error downloading feedback CSV:', error);
            toast.error('Failed to download CSV');
        }
    };

    const formatDate = (dateStr) => {
        if (!dateStr) return '';
        const date = new Date(dateStr);
        return date.toLocaleString('en-US', {
            month: 'short',
            day: 'numeric',
            year: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        });
    };

    onMounted(fetchMessages);
</script>
