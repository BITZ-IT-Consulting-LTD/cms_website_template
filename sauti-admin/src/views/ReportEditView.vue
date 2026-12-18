<template>
  <div class="p-6 space-y-6">
    <!-- Header -->
    <div class="flex justify-between items-start">
      <div class="flex items-center gap-4">
        <button @click="goBack" class="p-2 hover:bg-gray-100 rounded-md transition-colors">
          <ArrowLeftIcon class="h-6 w-6 text-gray-600" />
        </button>
        <div>
          <h1 class="text-2xl font-bold text-gray-900">Edit Report</h1>
          <p class="text-gray-600 mt-1">{{ report.reference_number }}</p>
        </div>
      </div>
    </div>

    <!-- Loading State -->
    <div v-if="loading" class="flex justify-center items-center py-12">
      <div class="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-500"></div>
    </div>

    <!-- Error Message -->
    <div v-if="error" class="bg-red-50 border-l-4 border-red-500 p-4 rounded-md">
      <div class="flex">
        <ExclamationTriangleIcon class="h-5 w-5 text-red-400 mr-3" />
        <p class="text-sm text-red-700">{{ error }}</p>
      </div>
    </div>

    <!-- Edit Form -->
    <div v-if="!loading && report.id" class="space-y-6">
      <div class="bg-white p-6 rounded-lg shadow-sm border border-gray-200">
        <h2 class="text-lg font-semibold text-gray-900 mb-4">Report Management</h2>

        <form @submit.prevent="saveReport" class="space-y-4">
          <!-- Status & Category -->
          <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label for="status" class="block text-sm font-medium text-gray-700 mb-2">
                Status
              </label>
              <select id="status" v-model="form.status"
                class="w-full px-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
                required>
                <option value="PENDING">Pending Review</option>
                <option value="IN_PROGRESS">In Progress</option>
                <option value="ESCALATED">Escalated</option>
                <option value="FORWARDED">Forwarded to OpenCHS</option>
                <option value="RESOLVED">Resolved</option>
                <option value="CLOSED">Closed</option>
              </select>
            </div>
            <div>
              <label for="category" class="block text-sm font-medium text-gray-700 mb-2">
                Category
              </label>
              <select id="category" v-model="form.category"
                class="w-full px-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
                required>
                <option value="CHILD_PROTECTION">Child Protection</option>
                <option value="GBV">Gender-Based Violence</option>
                <option value="MIGRANT">Migrant Worker</option>
                <option value="PSEA">PSEA</option>
              </select>
            </div>
          </div>

          <!-- Assignment & OpenCHS -->
          <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label for="assigned_to" class="block text-sm font-medium text-gray-700 mb-2">Assigned To</label>
              <select id="assigned_to" v-model="form.assigned_to"
                class="w-full px-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500">
                <option :value="null">Unassigned</option>
                <option v-for="person in assigneeOptions" :key="person.id" :value="person.id">{{ person.name }}</option>
              </select>
              <p v-if="form.status === 'ESCALATED' && report.status !== 'ESCALATED'" class="mt-1 text-xs text-gray-500">
                Saving emails this person, or everyone who manages reports if nobody is assigned.
              </p>
            </div>
            <div>
              <label for="openchs_case_id" class="block text-sm font-medium text-gray-700 mb-2">OpenCHS Case ID</label>
              <input id="openchs_case_id" v-model.trim="form.openchs_case_id" type="text" maxlength="100"
                class="w-full px-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500" />
              <p class="mt-1 text-xs text-gray-500">The number this case has in OpenCHS, once it has been entered there.</p>
            </div>
          </div>

          <!-- Case Description -->
          <div>
            <label for="description" class="block text-sm font-medium text-gray-700 mb-2">
              Description
            </label>
            <textarea id="description" v-model="form.description" rows="5"
              placeholder="Incident description"
              class="w-full px-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500 resize-none"></textarea>
          </div>

          <!-- Location -->
          <div>
            <label for="location" class="block text-sm font-medium text-gray-700 mb-2">
              Location
            </label>
            <input id="location" v-model="form.location" type="text"
              class="w-full px-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500" />
          </div>

          <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label for="victim_location" class="block text-sm font-medium text-gray-700 mb-2">Victim / Affected-Person Location</label>
              <input id="victim_location" v-model="form.victim_location" type="text" maxlength="200"
                class="w-full px-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500" />
            </div>
            <div>
              <label for="incident_type" class="block text-sm font-medium text-gray-700 mb-2">Incident Type</label>
              <input id="incident_type" v-model="form.incident_type" type="text" maxlength="200"
                class="w-full px-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500" />
            </div>
          </div>

          <!-- Contact Information -->
          <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label for="alternative_contact" class="block text-sm font-medium text-gray-700 mb-2">Alternative Contact</label>
              <input id="alternative_contact" v-model="form.alternative_contact" type="text" maxlength="100"
                class="w-full px-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500" />
            </div>
            <div>
              <label for="contact_name" class="block text-sm font-medium text-gray-700 mb-2">
                Contact Name
              </label>
              <input id="contact_name" v-model="form.contact_name" type="text"
                class="w-full px-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500" />
            </div>
            <div>
              <label for="contact_phone" class="block text-sm font-medium text-gray-700 mb-2">
                Contact Phone
              </label>
              <input id="contact_phone" v-model="form.contact_phone" type="text"
                class="w-full px-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500" />
            </div>
            <div>
              <label for="contact_email" class="block text-sm font-medium text-gray-700 mb-2">
                Contact Email
              </label>
              <input id="contact_email" v-model="form.contact_email" type="email"
                class="w-full px-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500" />
            </div>
          </div>

          <!-- Optional questions on the website form -->
          <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label for="perpetrator_name" class="block text-sm font-medium text-gray-700 mb-2">Perpetrator's Name</label>
              <input id="perpetrator_name" v-model="form.perpetrator_name" type="text" maxlength="200"
                class="w-full px-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500" />
            </div>
            <template v-if="form.is_self_report !== true">
              <div>
                <label for="relationship_to_victim" class="block text-sm font-medium text-gray-700 mb-2">Reporter's Relationship to Victim</label>
                <select id="relationship_to_victim" v-model="form.relationship_to_victim"
                  class="w-full px-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500">
                  <option value="">Not selected</option>
                  <option v-for="name in RELATIONSHIPS" :key="name" :value="name">{{ name }}</option>
                </select>
              </div>
              <div>
                <label for="reporter_age" class="block text-sm font-medium text-gray-700 mb-2">Reporter Age</label>
                <input id="reporter_age" v-model.number="form.reporter_age" type="number" min="0" max="130"
                  class="w-full px-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500" />
              </div>
              <div>
                <label for="reporter_gender" class="block text-sm font-medium text-gray-700 mb-2">Reporter Gender</label>
                <select id="reporter_gender" v-model="form.reporter_gender"
                  class="w-full px-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500">
                  <option value="">Not selected</option>
                  <option value="MALE">Male</option>
                  <option value="FEMALE">Female</option>
                  <option value="OTHER">Other</option>
                  <option value="UNKNOWN">Unknown</option>
                </select>
              </div>
            </template>
          </div>

          <!-- Safe to Contact -->
          <div>
            <label for="safe_to_contact" class="block text-sm font-medium text-gray-700 mb-2">
              Safe to Contact
            </label>
            <select id="safe_to_contact" v-model="form.safe_to_contact"
              class="w-full px-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500">
              <option :value="true">Yes</option>
              <option :value="false">No</option>
            </select>
          </div>

          <!-- Demographic Data -->
          <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <label for="is_self_report" class="block text-sm font-medium text-gray-700 mb-2">
                Reported For
              </label>
              <select id="is_self_report" v-model="form.is_self_report"
                class="w-full px-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500">
                <option :value="null">Unknown</option>
                <option :value="true">Self</option>
                <option :value="false">Another Person</option>
              </select>
            </div>
            <div>
              <label for="reported_person_age" class="block text-sm font-medium text-gray-700 mb-2">
                Person Age
              </label>
              <input id="reported_person_age" v-model.number="form.reported_person_age" type="number" min="0" max="130"
                class="w-full px-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500" />
            </div>
            <div>
              <label for="reported_person_gender" class="block text-sm font-medium text-gray-700 mb-2">
                Person Gender
              </label>
              <select id="reported_person_gender" v-model="form.reported_person_gender"
                class="w-full px-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500">
                <option value="">Not selected</option>
                <option value="MALE">Male</option>
                <option value="FEMALE">Female</option>
                <option value="OTHER">Other</option>
                <option value="UNKNOWN">Unknown</option>
              </select>
            </div>
          </div>

          <!-- Internal Notes -->
          <div>
            <label for="notes" class="block text-sm font-medium text-gray-700 mb-2">
              Internal Notes
            </label>
            <textarea id="notes" v-model="form.notes" rows="6"
              placeholder="Add internal notes about this case (not visible to reporter)"
              class="w-full px-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500 resize-none"></textarea>
          </div>

          <!-- Action Buttons -->
          <div class="flex justify-end gap-3 pt-4">
            <button type="button" @click="goBack"
              class="px-6 py-2 border border-gray-300 text-gray-700 rounded-md hover:bg-gray-50 transition-colors duration-200">
              Cancel
            </button>
            <button type="submit" :disabled="saving"
              class="px-6 py-2 bg-primary-500 text-white rounded-md hover:bg-primary-600 transition-colors duration-200 disabled:opacity-50 disabled:cursor-not-allowed">
              <span v-if="!saving">Save Changes</span>
              <span v-else class="flex items-center">
                <span class="animate-spin w-5 h-5 mr-2 border-2 border-white border-t-transparent rounded-full"></span>
                Saving...
              </span>
            </button>
          </div>
        </form>
      </div>

      <!-- Read-Only Report Information -->
      <div class="bg-gray-50 p-6 rounded-lg border border-gray-200">
        <h2 class="text-lg font-semibold text-gray-900 mb-4">Report Information (Read-Only)</h2>
        <dl class="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div>
            <dt class="text-sm font-medium text-gray-600">Reference Number</dt>
            <dd class="mt-1 text-sm text-gray-900">{{ report.reference_number }}</dd>
          </div>
          <div>
            <dt class="text-sm font-medium text-gray-600">Submitted</dt>
            <dd class="mt-1 text-sm text-gray-900">{{ formatDateTime(report.created_at) }}</dd>
          </div>
          <div>
            <dt class="text-sm font-medium text-gray-600">Anonymous</dt>
            <dd class="mt-1 text-sm text-gray-900">{{ report.is_anonymous ? 'Yes' : 'No' }}</dd>
          </div>
        </dl>
      </div>
    </div>

    <!-- Success Modal -->
    <div v-if="showSuccess" class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black bg-opacity-50">
      <div class="bg-white rounded-lg shadow-xl max-w-md w-full p-6 text-center">
        <div class="bg-green-100 w-16 h-16 rounded-full flex items-center justify-center mx-auto mb-4">
          <CheckCircleIcon class="w-10 h-10 text-green-600" />
        </div>
        <h2 class="text-2xl font-bold text-gray-900 mb-2">Report Updated</h2>
        <p class="text-gray-600 mb-6">The report has been successfully updated.</p>
        <button @click="goBack"
          class="px-6 py-2 bg-primary-500 text-white rounded-md hover:bg-primary-600 transition-colors duration-200">
          Back to Reports
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
  import { ref, reactive, computed, onMounted } from 'vue'
  import { useRouter, useRoute } from 'vue-router'
  import { api } from '@/utils/api'
  import { apiErrorMessage } from '@/utils/filters'
  import {
    ArrowLeftIcon,
    ExclamationTriangleIcon,
    CheckCircleIcon
  } from '@heroicons/vue/24/outline'

  const router = useRouter()
  const route = useRoute()

  const report = ref({})
  const loading = ref(false)
  const saving = ref(false)
  const error = ref(null)
  const showSuccess = ref(false)

  // The helpline's own names; keep in step with Report.Relationship.
  const RELATIONSHIPS = [
    'Mother', 'Father', 'Step Mother', 'Step Father', 'Sister', 'Brother', 'Grandmother', 'Grandfather',
    'Aunt', 'Uncle', 'Daughter', 'Son', 'Wife', 'Husband', 'Other Family', 'Friend', 'Neighbor',
    'Teacher', 'Health Worker', 'Police officer', 'LC', 'Other/Not related'
  ]

  const form = reactive({
    status: '',
    notes: '',
    is_self_report: null,
    reported_person_age: null,
    reported_person_gender: '',
    reporting_for: '',
    affected_persons: [],
    safe_to_contact: true,
    category: '',
    description: '',
    contact_name: '',
    contact_phone: '',
    contact_email: '',
    location: '',
    victim_location: '',
    incident_type: '',
    alternative_contact: '',
    perpetrator_name: '',
    relationship_to_victim: '',
    reporter_age: null,
    reporter_gender: '',
    assigned_to: null,
    openchs_case_id: ''
  })

  const assignees = ref([])
  // Keep the current assignee in the list even if they have since lost access
  // (or the list failed to load), so saving doesn't quietly unassign the case.
  const assigneeOptions = computed(() => {
    const { assigned_to: id, assigned_to_name: name } = report.value
    return id && !assignees.value.some(p => p.id === id)
      ? [...assignees.value, { id, name }]
      : assignees.value
  })

  async function fetchReport() {
    loading.value = true
    error.value = null

    try {
      const response = await api.reports.get(route.params.id)
      report.value = response.data

      // Populate form with current values
      form.status = report.value.status
      form.notes = report.value.notes || ''
      form.is_self_report = report.value.is_self_report
      form.reported_person_age = report.value.reported_person_age
      form.reported_person_gender = report.value.reported_person_gender || ''

      // New Fields Loading
      form.reporting_for = report.value.reporting_for
      form.affected_persons = report.value.affected_persons || []
      form.safe_to_contact = report.value.safe_to_contact

      // Full case fields
      form.category = report.value.category || ''
      form.description = report.value.description || ''
      form.contact_name = report.value.contact_name || ''
      form.contact_phone = report.value.contact_phone || ''
      form.contact_email = report.value.contact_email || ''
      form.location = report.value.location || ''
      form.victim_location = report.value.victim_location || ''
      form.incident_type = report.value.incident_type || ''
      form.alternative_contact = report.value.alternative_contact || ''
      form.perpetrator_name = report.value.perpetrator_name || ''
      form.relationship_to_victim = report.value.relationship_to_victim || ''
      form.reporter_age = report.value.reporter_age
      form.reporter_gender = report.value.reporter_gender || ''
      form.assigned_to = report.value.assigned_to ?? null
      form.openchs_case_id = report.value.openchs_case_id || ''

      // Map from new structure if legacy fields are empty
      if (form.affected_persons.length > 0) {
        const p1 = form.affected_persons[0]
        if (!form.reported_person_age) form.reported_person_age = p1.age
        if (!form.reported_person_gender) form.reported_person_gender = p1.gender
      }

      if (!form.is_self_report && form.reporting_for === 'SELF') form.is_self_report = true
      if (form.is_self_report === null && (form.reporting_for === 'ADULT_OTHER' || form.reporting_for === 'CHILD')) form.is_self_report = false

      console.log('✅ Fetched report:', report.value)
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

  async function saveReport() {
    saving.value = true
    error.value = null

    try {
      // Sync back to new structure
      let persons = form.affected_persons ? JSON.parse(JSON.stringify(form.affected_persons)) : []
      // An emptied number box gives '' rather than null, which the server refuses.
      const age = form.reported_person_age === '' ? null : form.reported_person_age
      const gender = form.reported_person_gender || null

      // Update first person with form values
      if (persons.length === 0 && (age !== null || gender)) persons.push({})
      if (persons.length) {
        persons[0].age = age
        persons[0].gender = gender
      }

      // Sync reporting_for
      let r_for = form.reporting_for
      if (form.is_self_report === true) r_for = 'SELF'
      else if (form.is_self_report === false && (!r_for || r_for === 'SELF')) r_for = 'ADULT_OTHER'

      const changes = {
        status: form.status,
        notes: form.notes,
        is_self_report: form.is_self_report,
        reported_person_age: age,
        reported_person_gender: gender,
        affected_persons: persons,
        reporting_for: r_for,
        category: form.category,
        description: form.description,
        contact_name: form.contact_name,
        contact_phone: form.contact_phone,
        contact_email: form.contact_email,
        location: form.location,
        safe_to_contact: form.safe_to_contact,
        victim_location: form.victim_location,
        incident_type: form.incident_type,
        alternative_contact: form.alternative_contact,
        perpetrator_name: form.perpetrator_name,
        relationship_to_victim: form.relationship_to_victim,
        reporter_age: form.reporter_age === '' ? null : form.reporter_age,
        reporter_gender: form.reporter_gender,
        openchs_case_id: form.openchs_case_id
      }
      // Only send the assignee when it changed: someone who has since lost
      // access can stay on the case, but can't be newly assigned.
      if (form.assigned_to !== (report.value.assigned_to ?? null)) changes.assigned_to = form.assigned_to
      await api.reports.update(route.params.id, changes)

      showSuccess.value = true
      console.log('✅ Report updated successfully')

      // Redirect after 2 seconds
      setTimeout(() => {
        goBack()
      }, 2000)
    } catch (err) {
      console.error('❌ Error updating report:', err)
      error.value = apiErrorMessage(err, 'Failed to update report. Please try again.')
      window.scrollTo({ top: 0, behavior: 'smooth' })
    } finally {
      saving.value = false
    }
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

  onMounted(() => {
    fetchReport()
    api.reports.assignees()
      .then(({ data }) => { assignees.value = data })
      .catch(err => console.error('Could not load assignees:', err))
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
