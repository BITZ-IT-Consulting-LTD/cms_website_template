<template>
  <div class="p-6 space-y-6">
    <!-- Header -->
    <div class="flex flex-wrap justify-between items-start gap-4">
      <div class="flex items-center gap-4">
        <button @click="goBack" class="p-2 hover:bg-gray-100 rounded-md transition-colors">
          <ArrowLeftIcon class="h-6 w-6 text-gray-600" />
        </button>
        <div>
          <h1 class="text-2xl font-bold text-gray-900">Report Details</h1>
          <p class="text-gray-600 mt-1">{{ report.reference_number }}</p>
        </div>
      </div>
      <div v-if="report.id" class="flex flex-wrap gap-3">
        <button @click="downloadPdf" :disabled="exportingPdf"
          class="px-4 py-2 border border-gray-300 text-gray-700 bg-white rounded-md hover:bg-gray-50 transition-colors duration-200 flex items-center font-medium shadow-sm disabled:opacity-50">
          <ArrowDownTrayIcon class="h-5 w-5 mr-2" />
          {{ exportingPdf ? 'Preparing…' : 'Download PDF' }}
        </button>
        <button v-if="report.status !== 'ESCALATED' && report.status !== 'CLOSED'" @click="openStatusDialog('ESCALATED')"
          class="px-4 py-2 bg-red-600 text-white rounded-md hover:bg-red-700 transition-colors duration-200 flex items-center font-medium shadow-sm">
          <ExclamationTriangleIcon class="h-5 w-5 mr-2" />
          Escalate
        </button>
        <button v-if="report.openchs_connected && !report.openchs_case_id && report.status !== 'CLOSED'" @click="openCaseDialog"
          class="px-4 py-2 bg-purple-600 text-white rounded-md hover:bg-purple-700 transition-colors duration-200 flex items-center font-medium shadow-sm">
          <FolderPlusIcon class="h-5 w-5 mr-2" />
          Create Case
        </button>
        <!-- Without a helpline connection the hand-over can only be recorded -->
        <button v-else-if="!report.openchs_connected && report.status !== 'FORWARDED' && report.status !== 'CLOSED'" @click="openStatusDialog('FORWARDED')"
          class="px-4 py-2 bg-purple-600 text-white rounded-md hover:bg-purple-700 transition-colors duration-200 flex items-center font-medium shadow-sm">
          <ShareIcon class="h-5 w-5 mr-2" />
          Forward to OpenCHS
        </button>
        <button @click="editReport"
          class="px-4 py-2 bg-primary-500 text-white rounded-md hover:bg-primary-600 transition-colors duration-200 flex items-center font-medium shadow-sm">
          <PencilIcon class="h-5 w-5 mr-2" />
          Edit Report
        </button>
      </div>
    </div>

    <!-- Loading State -->
    <div v-if="loading" class="flex justify-center items-center py-12">
      <div class="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-500"></div>
    </div>

    <!-- Error Message -->
    <div v-else-if="error" class="bg-red-50 border-l-4 border-red-500 p-4 rounded-md">
      <div class="flex">
        <ExclamationTriangleIcon class="h-5 w-5 text-red-400 mr-3" />
        <p class="text-sm text-red-700">{{ error }}</p>
      </div>
    </div>

    <!-- Report Content -->
    <div v-else class="space-y-6">
      <!-- A report the helpline has not received needs someone to know about it -->
      <div v-if="report.helpline_status === 'PENDING' && report.helpline_error"
        class="bg-amber-50 border border-amber-200 rounded-lg p-4 text-sm text-amber-900">
        <p class="font-semibold">The helpline has not received this report yet.</p>
        <p class="mt-1">{{ report.helpline_error }}. The CMS keeps trying. If the case is urgent, contact the helpline directly.</p>
      </div>

      <!-- Where the case is now -->
      <div v-if="report.status === 'ESCALATED'" class="bg-red-50 border border-red-200 rounded-lg p-4 text-sm text-red-900">
        <p class="font-semibold">This case is in the escalation queue.</p>
        <p class="mt-1">
          <template v-if="report.assigned_to_name">It is with {{ report.assigned_to_name }}.</template>
          <template v-else>Nobody is assigned yet.</template>
          It stays under
          <router-link to="/reports?tab=escalated" class="underline font-medium">Reports &amp; Cases &gt; Escalated</router-link>
          until its status changes. Use Edit Report to change who it is assigned to.
        </p>
      </div>
      <div v-else-if="report.status === 'FORWARDED'" class="bg-purple-50 border border-purple-200 rounded-lg p-4 text-sm text-purple-900">
        <p class="font-semibold">{{ report.openchs_case_id ? 'This report is a case on the helpline.' : 'This case is marked as forwarded to OpenCHS.' }}</p>
        <p v-if="report.openchs_case_id" class="mt-1">
          Helpline case ID: <span class="font-mono font-semibold">{{ report.openchs_case_id }}</span>. Find it under Cases on the helpline.
        </p>
        <p v-else class="mt-1">
          No OpenCHS case ID is recorded.
          <template v-if="report.openchs_connected">Use Create Case to open it on the helpline.</template>
          <template v-else>
            The CMS is not connected to OpenCHS, so the case must be entered there by hand.
            Add the ID under Edit Report once the case is opened there.
          </template>
        </p>
      </div>

      <!-- Status and Category -->
      <div class="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div class="bg-white p-6 rounded-lg shadow-sm border border-gray-200">
          <p class="text-sm font-medium text-gray-600">Category</p>
          <span :class="getCategoryClass(report.category)"
            class="mt-2 px-3 py-1 inline-flex text-sm font-semibold rounded-full">
            {{ formatCategory(report.category) }}
          </span>
        </div>
        <div class="bg-white p-6 rounded-lg shadow-sm border border-gray-200">
          <p class="text-sm font-medium text-gray-600">Status</p>
          <span :class="getStatusClass(report.status)"
            class="mt-2 px-3 py-1 inline-flex text-sm font-semibold rounded-full">
            {{ formatStatus(report.status) }}
          </span>
        </div>
        <div class="bg-white p-6 rounded-lg shadow-sm border border-gray-200">
          <p class="text-sm font-medium text-gray-600">Anonymous</p>
          <p class="mt-2 text-lg font-bold text-gray-900">{{ report.is_anonymous ? 'Yes' : 'No' }}</p>
        </div>
      </div>
      <!-- Case Information. Every field the intake form can capture is rendered
           whether or not it was answered, so an agent can tell "the reporter
           skipped this" apart from "the system never asked". -->
      <div class="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div class="bg-white p-6 rounded-lg shadow-sm border border-gray-200">
          <p class="text-sm font-medium text-gray-600">Reporting For</p>
          <p class="mt-2 text-lg font-bold" :class="valueClass(report.reporting_for)">
            {{ REPORTING_FOR[report.reporting_for] || 'Not provided' }}
          </p>
        </div>
        <div class="bg-white p-6 rounded-lg shadow-sm border border-gray-200">
          <p class="text-sm font-medium text-gray-600">Incident Type</p>
          <p class="mt-2 text-lg font-bold" :class="valueClass(report.incident_type)">
            {{ incidentTypeLabel(report.incident_type) || 'Not provided' }}
          </p>
        </div>
        <div class="bg-white p-6 rounded-lg shadow-sm border border-gray-200">
          <p class="text-sm font-medium text-gray-600">Reporting About Self</p>
          <p class="mt-2 text-lg font-bold" :class="valueClass(report.is_self_report)">
            {{ formatBoolean(report.is_self_report) }}
          </p>
        </div>
      </div>

      <!-- Affected Persons: always rendered. Every captured person is listed
           (not just the first), and each field shows "Not provided" rather than
           being hidden, so nothing the reporter said is invisible here. -->
      <div class="bg-white p-6 rounded-lg shadow-sm border border-gray-200">
        <h2 class="text-lg font-semibold text-gray-900 mb-4">Affected Persons</h2>

        <div v-if="affectedPersons.length" class="space-y-4">
          <div v-for="(person, index) in affectedPersons" :key="index"
            class="bg-gray-50 p-4 rounded border border-gray-100">
            <h3 class="font-bold text-sm text-gray-700 mb-2">Person {{ index + 1 }}</h3>
            <dl class="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
              <div v-for="field in personFields.filter(f => f.key !== 'relationship' || person.relationship)" :key="field.key">
                <dt class="text-gray-500">{{ field.label }}</dt>
                <dd class="font-medium" :class="valueClass(person[field.key])">
                  {{ person[field.key] || 'Not provided' }}
                </dd>
              </div>
            </dl>
          </div>
        </div>

        <p v-else class="text-sm text-gray-400 italic">
          No per-person details were captured for this report.
        </p>

        <!-- Flat person fields kept on the report itself (older submissions, and
             the summary copy the intake serializer writes for the first person). -->
        <dl class="grid grid-cols-1 md:grid-cols-3 gap-4 mt-6 pt-6 border-t border-gray-100">
          <div>
            <dt class="text-sm font-medium text-gray-600">Age (report summary)</dt>
            <dd class="mt-1 text-sm" :class="valueClass(report.reported_person_age)">
              {{ report.reported_person_age || 'Not provided' }}
            </dd>
          </div>
          <div>
            <dt class="text-sm font-medium text-gray-600">Gender (report summary)</dt>
            <dd class="mt-1 text-sm" :class="valueClass(report.reported_person_gender)">
              {{ report.reported_person_gender || 'Not provided' }}
            </dd>
          </div>
          <div>
            <dt class="text-sm font-medium text-gray-600">Victim / Affected-Person Location</dt>
            <dd class="mt-1 text-sm" :class="valueClass(report.victim_location)">
              {{ report.victim_location || 'Not provided' }}
            </dd>
          </div>
        </dl>
      </div>

      <!-- Main Content -->
      <div class="bg-white p-6 rounded-lg shadow-sm border border-gray-200">
        <h2 class="text-lg font-semibold text-gray-900 mb-4">Report Description</h2>
        <p class="text-gray-700 whitespace-pre-wrap">{{ report.description || 'No description provided' }}</p>
        <dl class="mt-6 pt-6 border-t border-gray-100">
          <dt class="text-sm font-medium text-gray-600">Perpetrator's Name</dt>
          <dd class="mt-1 text-sm" :class="valueClass(report.perpetrator_name)">
            {{ report.perpetrator_name || 'Not provided' }}
          </dd>
        </dl>
      </div>

      <!-- Contact Information (always shown; unfilled fields are marked so
           agents can see what the reporter did and did not provide) -->
      <div class="bg-white p-6 rounded-lg shadow-sm border border-gray-200">
        <div class="flex items-center justify-between mb-4">
          <h2 class="text-lg font-semibold text-gray-900">Contact Information</h2>
          <span v-if="report.is_anonymous"
            class="px-3 py-1 text-xs font-semibold rounded-full bg-gray-100 text-gray-600">
            Submitted anonymously
          </span>
        </div>
        <dl class="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <dt class="text-sm font-medium text-gray-600">Name</dt>
            <dd class="mt-1 text-sm" :class="report.contact_name ? 'text-gray-900' : 'text-gray-400 italic'">
              {{ report.contact_name || 'Not provided' }}
            </dd>
          </div>
          <!-- On a self-report these are the affected person's details, above. -->
          <template v-if="report.reporting_for !== 'SELF'">
            <div>
              <dt class="text-sm font-medium text-gray-600">Reporter Age</dt>
              <dd class="mt-1 text-sm" :class="valueClass(report.reporter_age)">
                {{ report.reporter_age || 'Not provided' }}
              </dd>
            </div>
            <div>
              <dt class="text-sm font-medium text-gray-600">Reporter Gender</dt>
              <dd class="mt-1 text-sm" :class="valueClass(report.reporter_gender)">
                {{ report.reporter_gender || 'Not provided' }}
              </dd>
            </div>
            <div>
              <dt class="text-sm font-medium text-gray-600">Reporter's Relationship to Victim</dt>
              <dd class="mt-1 text-sm" :class="valueClass(report.relationship_to_victim)">
                {{ report.relationship_to_victim || 'Not provided' }}
              </dd>
            </div>
          </template>
          <div>
            <dt class="text-sm font-medium text-gray-600">Phone</dt>
            <dd class="mt-1 text-sm" :class="report.contact_phone ? 'text-gray-900' : 'text-gray-400 italic'">
              {{ report.contact_phone || 'Not provided' }}
            </dd>
          </div>
          <div>
            <dt class="text-sm font-medium text-gray-600">Alternative Contact</dt>
            <dd class="mt-1 text-sm" :class="valueClass(report.alternative_contact)">
              {{ report.alternative_contact || 'Not provided' }}
            </dd>
          </div>
          <div>
            <dt class="text-sm font-medium text-gray-600">Email</dt>
            <dd class="mt-1 text-sm" :class="report.contact_email ? 'text-gray-900' : 'text-gray-400 italic'">
              {{ report.contact_email || 'Not provided' }}
            </dd>
          </div>
          <div>
            <dt class="text-sm font-medium text-gray-600">Location</dt>
            <dd class="mt-1 text-sm" :class="report.location ? 'text-gray-900' : 'text-gray-400 italic'">
              {{ report.location || 'Not provided' }}
            </dd>
          </div>
          <div>
            <dt class="text-sm font-medium text-gray-600">Safe to Contact</dt>
            <dd class="mt-1 text-sm">
              <span :class="report.safe_to_contact ? 'text-green-600' : 'text-red-600'" class="font-bold">
                {{ report.safe_to_contact ? 'Yes' : 'No' }}
              </span>
            </dd>
          </div>
        </dl>
      </div>

      <!-- Assignment and Tracking -->
      <div class="bg-white p-6 rounded-lg shadow-sm border border-gray-200">
        <h2 class="text-lg font-semibold text-gray-900 mb-4">Tracking Information</h2>
        <dl class="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <dt class="text-sm font-medium text-gray-600">Assigned To</dt>
            <dd class="mt-1 text-sm" :class="valueClass(report.assigned_to_name)">
              {{ report.assigned_to_name || 'Unassigned' }}
            </dd>
          </div>
          <div>
            <dt class="text-sm font-medium text-gray-600">Sent to Helpline</dt>
            <dd class="mt-1 text-sm" :class="valueClass(report.helpline_status)">
              <template v-if="report.helpline_status === 'SENT'">
                {{ formatDateTime(report.helpline_sent_at) }} (message {{ report.helpline_message_id }})
              </template>
              <template v-else-if="report.helpline_status === 'PENDING'">Waiting to be sent</template>
              <template v-else>Not sent</template>
            </dd>
          </div>
          <div>
            <dt class="text-sm font-medium text-gray-600">OpenCHS Case ID</dt>
            <dd class="mt-1 text-sm font-mono" :class="valueClass(report.openchs_case_id)">
              {{ report.openchs_case_id || 'Not provided' }}
            </dd>
          </div>
          <div>
            <dt class="text-sm font-medium text-gray-600">Attachment</dt>
            <dd class="mt-1 text-sm">
              <a v-if="report.attachment" :href="report.attachment" target="_blank" rel="noopener noreferrer"
                class="text-primary-600 hover:underline font-medium">Download attachment</a>
              <span v-else class="text-gray-400 italic">Not provided</span>
            </dd>
          </div>
          <div>
            <dt class="text-sm font-medium text-gray-600">Created At</dt>
            <dd class="mt-1 text-sm" :class="valueClass(report.created_at)">
              {{ report.created_at ? formatDateTime(report.created_at) : 'Not provided' }}
            </dd>
          </div>
          <div>
            <dt class="text-sm font-medium text-gray-600">Last Updated</dt>
            <dd class="mt-1 text-sm" :class="valueClass(report.updated_at)">
              {{ report.updated_at ? formatDateTime(report.updated_at) : 'Not provided' }}
            </dd>
          </div>
          <div>
            <dt class="text-sm font-medium text-red-600">Escalated At</dt>
            <dd class="mt-1 text-sm" :class="valueClass(report.escalated_at)">
              {{ report.escalated_at ? formatDateTime(report.escalated_at) : 'Not escalated' }}
            </dd>
          </div>
          <div>
            <dt class="text-sm font-medium text-gray-600">Forwarded to OpenCHS At</dt>
            <dd class="mt-1 text-sm" :class="valueClass(report.forwarded_to_openchs_at)">
              {{ report.forwarded_to_openchs_at ? formatDateTime(report.forwarded_to_openchs_at) : 'Not forwarded' }}
            </dd>
          </div>
          <div>
            <dt class="text-sm font-medium text-gray-600">Resolved At</dt>
            <dd class="mt-1 text-sm" :class="valueClass(report.resolved_at)">
              {{ report.resolved_at ? formatDateTime(report.resolved_at) : 'Not resolved' }}
            </dd>
          </div>
        </dl>
      </div>

      <!-- Internal Notes -->
      <div class="bg-yellow-50 p-6 rounded-lg border border-yellow-200">
        <h2 class="text-lg font-semibold text-gray-900 mb-4">Internal Notes</h2>
        <p v-if="report.notes" class="text-gray-700 whitespace-pre-wrap">{{ report.notes }}</p>
        <p v-else class="text-gray-400 italic text-sm">No internal notes have been added.</p>
      </div>

      <!-- Follow-ups: includes the reason given when a case is escalated or forwarded -->
      <div v-if="report.followups?.length" class="bg-white p-6 rounded-lg shadow-sm border border-gray-200">
        <h2 class="text-lg font-semibold text-gray-900 mb-4">Follow-ups</h2>
        <ul class="space-y-4">
          <li v-for="item in report.followups" :key="item.id" class="border-l-2 border-gray-200 pl-4">
            <p class="text-gray-700 whitespace-pre-wrap">{{ item.action_taken }}</p>
            <p class="mt-1 text-xs text-gray-500">{{ item.created_by_name || 'Unknown' }} · {{ formatDateTime(item.created_at) }}</p>
          </li>
        </ul>
      </div>

      <!-- Audit History -->
      <AuditHistory :history="history" :loading="loadingHistory" />
    </div>

    <!-- Escalate / forward: says what will happen before it happens -->
    <FormModal :is-open="!!dialog.status" :title="dialogText.title" :submit-label="dialogText.title"
      loading-label="Saving…" :loading="dialog.saving" @close="closeStatusDialog" @submit="submitStatusDialog">
      <div class="space-y-4">
        <ul class="list-disc pl-5 space-y-1 text-sm text-gray-700">
          <li v-for="line in dialogText.lines" :key="line">{{ line }}</li>
        </ul>

        <div v-if="dialog.status === 'ESCALATED'">
          <label for="escalate-to" class="block text-sm font-medium text-gray-700 mb-2">Assign to</label>
          <select id="escalate-to" v-model="dialog.assignedTo"
            class="w-full px-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500">
            <option :value="null">Nobody yet (tell everyone who manages reports)</option>
            <option v-for="person in assignees" :key="person.id" :value="person.id">{{ person.name }}</option>
          </select>
        </div>

        <div v-if="dialog.status === 'FORWARDED'">
          <label for="openchs-id" class="block text-sm font-medium text-gray-700 mb-2">
            OpenCHS case ID <span class="text-gray-400 font-normal">(if you have it)</span>
          </label>
          <input id="openchs-id" v-model.trim="dialog.openchsCaseId" type="text" maxlength="100"
            class="w-full px-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500" />
        </div>

        <div>
          <label for="status-note" class="block text-sm font-medium text-gray-700 mb-2">
            Reason or note <span class="text-gray-400 font-normal">(optional, kept on the case)</span>
          </label>
          <textarea id="status-note" v-model.trim="dialog.note" rows="3" maxlength="2000"
            class="w-full px-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"></textarea>
        </div>

        <p v-if="dialog.error" role="alert" class="text-sm text-red-700 bg-red-50 rounded-md p-3">{{ dialog.error }}</p>
      </div>
    </FormModal>

    <!-- Create a case on the helpline -->
    <FormModal :is-open="caseForm.open" title="Create case" submit-label="Create Case" loading-label="Creating case…"
      :loading="caseForm.saving" :submit-disabled="!caseFormReady" @close="closeCaseDialog" @submit="submitCase">
      <div class="space-y-4">
        <p class="text-sm text-gray-700">
          This opens a case on the child helpline, under Cases. The reporter, the client (victim) and the case
          narrative are filled in from this report.
        </p>

        <p v-if="caseForm.loading" class="text-sm text-gray-500" role="status">Loading the helpline's categories…</p>

        <template v-else-if="caseForm.categories.length">
          <div>
            <label for="case-category" class="block text-sm font-medium text-gray-700 mb-2">Case category</label>
            <select id="case-category" v-model="caseForm.categoryId"
              class="w-full px-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500">
              <option value="" disabled>Choose a category</option>
              <option v-for="c in caseForm.categories" :key="c.id" :value="c.id">{{ c.name }}</option>
            </select>
            <p v-if="report.incident_type" class="mt-1 text-xs text-gray-500">
              The reporter chose "{{ incidentTypeLabel(report.incident_type) }}".
            </p>
          </div>

          <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label for="case-priority" class="block text-sm font-medium text-gray-700 mb-2">Priority</label>
              <select id="case-priority" v-model="caseForm.priority"
                class="w-full px-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500">
                <option v-for="p in caseForm.priorities" :key="p.id" :value="p.id">{{ p.name }}</option>
              </select>
            </div>
            <div>
              <label for="case-gbv" class="block text-sm font-medium text-gray-700 mb-2">GBV related</label>
              <select id="case-gbv" v-model="caseForm.gbvRelated"
                class="w-full px-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500">
                <option value="" disabled>Choose an answer</option>
                <option v-for="g in caseForm.gbvAnswers" :key="g.id" :value="g.id">{{ g.name }}</option>
              </select>
            </div>
          </div>

          <div>
            <label for="case-location" class="block text-sm font-medium text-gray-700 mb-2">Client's location</label>
            <select id="case-location" v-model="caseForm.locationId"
              class="w-full px-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500">
              <option value="">Not in the list (keep it as typed)</option>
              <option v-for="l in caseForm.locations" :key="l.id" :value="l.id">{{ l.name }}</option>
            </select>
            <p class="mt-1 text-xs text-gray-500">
              The reporter typed "{{ report.victim_location || 'nothing' }}".
              <span v-if="!caseForm.locationId && report.victim_location" class="text-amber-800 font-medium">
                No certain match was found. Please choose the district.
              </span>
            </p>
          </div>

          <div>
            <label for="case-plan" class="block text-sm font-medium text-gray-700 mb-2">
              Case plan <span class="text-gray-400 font-normal">(optional)</span>
            </label>
            <textarea id="case-plan" v-model.trim="caseForm.plan" rows="3" maxlength="2000"
              placeholder="What should happen next"
              class="w-full px-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"></textarea>
          </div>

          <div class="rounded-md border border-gray-200 bg-gray-50 p-4">
            <p class="text-sm font-semibold text-gray-900">What will be filled in</p>
            <dl class="mt-2 grid grid-cols-1 sm:grid-cols-[10rem_1fr] gap-x-4 gap-y-1 text-sm">
              <template v-for="row in casePreview" :key="row.label">
                <dt class="text-gray-600">{{ row.label }}</dt>
                <dd class="break-words" :class="row.value ? 'text-gray-900' : 'text-gray-500 italic'">{{ row.value || row.empty }}</dd>
              </template>
            </dl>
            <p class="mt-2 text-xs text-gray-500">If something is wrong, cancel and correct it with Edit Report first.</p>
          </div>
        </template>

        <p v-if="caseForm.error" role="alert" class="text-sm text-red-700 bg-red-50 rounded-md p-3">{{ caseForm.error }}</p>
      </div>
    </FormModal>
  </div>
</template>

<script setup>
  import { ref, reactive, computed, onMounted } from 'vue'
  import { useRouter, useRoute } from 'vue-router'
  import { useToast } from 'vue-toastification'
  import { api, downloadBlobResponse } from '@/utils/api'
  import {
    ArrowLeftIcon,
    PencilIcon,
    ExclamationTriangleIcon,
    ShareIcon,
    FolderPlusIcon,
    ArrowDownTrayIcon
  } from '@heroicons/vue/24/outline'
  import AuditHistory from '@/components/common/AuditHistory.vue'
  import { FormModal } from '@/components/admin'
  import { apiErrorMessage } from '@/utils/filters'
  import { REPORT_CATEGORIES, REPORT_STATUSES, REPORTING_FOR, incidentTypeLabel } from '@/utils/reportLabels'

  const router = useRouter()
  const route = useRoute()
  const toast = useToast()

  const report = ref({})
  const history = ref([])
  const loading = ref(false)
  const loadingHistory = ref(false)
  const error = ref(null)
  const exportingPdf = ref(false)

  // The detail page deliberately renders every field the intake form can
  // capture, marking unanswered ones "Not provided" instead of hiding them, so
  // an agent can see what was asked as well as what was answered.
  const personFields = [
    { key: 'name', label: 'Name' },
    { key: 'age', label: 'Age' },
    { key: 'gender', label: 'Gender' },
    // Not asked per person any more; shown only for reports that have it. The
    // reporter's relationship to the victim is under Contact Information.
    { key: 'relationship', label: 'Relationship' },
    { key: 'location', label: 'Location' },
  ]

  const affectedPersons = computed(() => {
    const persons = report.value?.affected_persons
    return Array.isArray(persons) ? persons : []
  })

  // Greyed italics for an absent value, normal weight for a real one.
  const valueClass = (value) => {
    const missing = value === null || value === undefined || value === ''
    return missing ? 'text-gray-400 italic' : 'text-gray-900'
  }

  const formatBoolean = (value) => {
    if (value === null || value === undefined) return 'Not provided'
    return value ? 'Yes' : 'No'
  }

  async function fetchReport() {
    loading.value = true
    error.value = null

    try {
      const response = await api.reports.get(route.params.id)
      report.value = response.data
      fetchHistory()
    } catch (err) {
      console.error('❌ Error fetching report:', err)
      error.value = 'Failed to load report details.'

      if (err.response?.status === 404) {
        error.value = 'Report not found.'
      }
    } finally {
      loading.value = false
    }
  }

  async function fetchHistory() {
    loadingHistory.value = true
    try {
      const response = await api.reports.history(route.params.id)
      history.value = response.data
    } catch (err) {
      console.error('❌ Error fetching history:', err)
    } finally {
      loadingHistory.value = false
    }
  }

  const formatCategory = (category) => REPORT_CATEGORIES[category] || category
  const formatStatus = (status) => REPORT_STATUSES[status] || status

  function getCategoryClass(category) {
    const map = {
      'CHILD_PROTECTION': 'bg-blue-100 text-blue-800',
      'GBV': 'bg-purple-100 text-purple-800',
      'MIGRANT': 'bg-teal-100 text-teal-800',
      'PSEA': 'bg-orange-100 text-orange-800'
    }
    return map[category] || 'bg-gray-100 text-gray-800'
  }

  function getStatusClass(status) {
    const map = {
      'PENDING': 'bg-yellow-100 text-yellow-800',
      'IN_PROGRESS': 'bg-orange-100 text-orange-800',
      'ESCALATED': 'bg-red-100 text-red-800',
      'FORWARDED': 'bg-purple-100 text-purple-800',
      'RESOLVED': 'bg-green-100 text-green-800',
      'CLOSED': 'bg-gray-100 text-gray-800'
    }
    return map[status] || 'bg-gray-100 text-gray-800'
  }

  function formatDateTime(dateStr) {
    if (!dateStr) return 'N/A'
    const date = new Date(dateStr)
    return date.toLocaleString('en-US', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    })
  }

  function goBack() {
    router.push('/reports')
  }

  function editReport() {
    router.push(`/reports/${route.params.id}/edit`)
  }

  async function downloadPdf() {
    exportingPdf.value = true
    try {
      const response = await api.reports.exportPdf(route.params.id)
      const refNumber = report.value.reference_number || route.params.id
      downloadBlobResponse(response, `report-${refNumber}.pdf`)
    } catch (err) {
      console.error('Failed to download report PDF:', err)
      toast.error('Failed to download PDF')
    } finally {
      exportingPdf.value = false
    }
  }

  // ---- Escalate / forward dialog ----
  const assignees = ref([])
  const dialog = reactive({
    status: '', assignedTo: null, openchsCaseId: '', note: '', error: '', saving: false
  })

  const dialogText = computed(() => {
    if (dialog.status === 'ESCALATED') {
      return {
        title: 'Escalate case',
        lines: [
          'The case moves to Reports & Cases > Escalated and stays there until its status changes.',
          'The person you assign is emailed. If you assign nobody, everyone who manages reports is emailed.'
        ]
      }
    }
    return {
      title: 'Forward to OpenCHS',
      lines: [
        'OpenCHS is the child helpline case system.',
        'The CMS is not connected to it yet, so nothing is sent. This only records that the case was handed over, with today\'s date.',
        'Please enter the case in OpenCHS yourself and record its case ID below.'
      ]
    }
  })

  async function openStatusDialog(status) {
    Object.assign(dialog, {
      status,
      assignedTo: null,
      openchsCaseId: report.value.openchs_case_id || '',
      note: '', error: '', saving: false
    })
    if (status !== 'ESCALATED') return
    if (!assignees.value.length) {
      try {
        assignees.value = (await api.reports.assignees()).data
      } catch (err) {
        dialog.error = 'The list of people could not be loaded. You can still escalate without assigning anyone.'
      }
    }
    // Start from whoever already has the case, if they can still be assigned.
    if (assignees.value.some(p => p.id === report.value.assigned_to)) {
      dialog.assignedTo = report.value.assigned_to
    }
  }

  function closeStatusDialog() {
    if (!dialog.saving) dialog.status = ''
  }

  async function submitStatusDialog() {
    const { status } = dialog
    const payload = { status, status_note: dialog.note }
    if (status === 'ESCALATED') payload.assigned_to = dialog.assignedTo
    if (status === 'FORWARDED') payload.openchs_case_id = dialog.openchsCaseId

    dialog.saving = true
    dialog.error = ''
    try {
      await api.reports.update(report.value.id, payload)
      dialog.status = ''
      toast.success(status === 'ESCALATED' ? 'Case escalated. It is now in the escalation queue.' : 'Case marked as forwarded to OpenCHS.')
      await fetchReport()
    } catch (err) {
      console.error('Failed to update status:', err)
      dialog.error = apiErrorMessage(err, 'The status could not be changed. Please try again.')
    } finally {
      dialog.saving = false
    }
  }

  // ---- Create a helpline case ----
  const caseForm = reactive({
    open: false, loading: false, saving: false, error: '',
    categories: [], priorities: [], gbvAnswers: [],
    locations: [], preview: null,
    categoryId: '', priority: '', gbvRelated: '', locationId: '', plan: ''
  })

  const casePreview = computed(() => {
    if (!caseForm.preview) return []
    const { reporter, clients, reporter_is_client: isSelf } = caseForm.preview
    // Says so when something was typed but is not a usable number.
    const missing = (typed) => typed ? `Only in the narrative: "${typed}"` : 'Not given'
    const alternative = report.value.alternative_contact
    return [
      {
        label: 'Reporter',
        value: isSelf ? `${reporter.fname} (also the client)` : [
          reporter.fname, reporter.age && `${reporter.age} years`,
          { MALE: 'Male', FEMALE: 'Female' }[report.value.reporter_gender]
        ].filter(Boolean).join(', ')
      },
      { label: 'Reporter phone', value: reporter.phone, empty: missing(report.value.contact_phone) },
      { label: 'Alternative phone', value: reporter.phone2, empty: missing(reporter.email ? '' : alternative) },
      { label: 'Email', value: reporter.email, empty: 'Not given' },
      ...clients.map((c, i) => ({
        label: clients.length > 1 ? `Client ${i + 1}` : 'Client (victim)',
        value: [c.fname, c.age && `${c.age} years`, c.sex].filter(Boolean).join(', ')
      })),
      ...(isSelf ? [] : [{ label: 'Relationship to client', value: report.value.relationship_to_victim, empty: 'Not given' }]),
      { label: 'Perpetrator', value: report.value.perpetrator_name, empty: 'Not given' },
      { label: 'Incident location', value: report.value.location && `${report.value.location} (in the narrative)`, empty: 'Not given' }
    ]
  })

  const caseFormReady = computed(() =>
    !caseForm.loading && !!caseForm.categoryId && !!caseForm.priority && !!caseForm.gbvRelated)

  async function openCaseDialog() {
    Object.assign(caseForm, {
      open: true, loading: true, saving: false, error: '', categories: [],
      locations: [], preview: null, categoryId: '', priority: '', gbvRelated: '', locationId: '', plan: ''
    })
    try {
      const { data } = await api.reports.helplineCaseOptions(report.value.id)
      Object.assign(caseForm, {
        locations: data.locations, preview: data.preview, locationId: data.suggested.location_id,
        categories: data.categories, priorities: data.priorities, gbvAnswers: data.gbv_answers,
        categoryId: data.suggested.category_id, priority: data.suggested.priority,
        gbvRelated: data.suggested.gbv_related
      })
    } catch (err) {
      caseForm.error = apiErrorMessage(err, 'The helpline could not be reached. Please try again in a few minutes.')
    } finally {
      caseForm.loading = false
    }
  }

  function closeCaseDialog() {
    if (!caseForm.saving) caseForm.open = false
  }

  async function submitCase() {
    if (caseForm.saving || !caseFormReady.value) return
    caseForm.saving = true
    caseForm.error = ''
    try {
      const { data } = await api.reports.createHelplineCase(report.value.id, {
        category_id: caseForm.categoryId, priority: caseForm.priority,
        gbv_related: caseForm.gbvRelated, location_id: caseForm.locationId, plan: caseForm.plan
      })
      caseForm.open = false
      toast.success(data.created
        ? `Helpline case ${data.case_id} created.`
        : `Helpline case ${data.case_id} was already open for this report, so it is now linked.`)
      await fetchReport()
    } catch (err) {
      caseForm.error = apiErrorMessage(err, 'The case could not be created. Please try again.')
    } finally {
      caseForm.saving = false
    }
  }

  onMounted(() => {
    fetchReport()
  })
</script>

<style scoped>
  .animate-spin {
    animation: spin 1s linear infinite;
  }

  @keyframes spin {
    from {
      transform: rotate(0deg);
    }

    to {
      transform: rotate(360deg);
    }
  }
</style>
