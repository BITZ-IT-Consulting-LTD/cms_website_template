import axios from 'axios'
import { useAuthStore } from '@/stores/auth'
import router from '@/router'



const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL,
  timeout: 15000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// The server sends 20 items at a time. Admin lists search, filter and count in
// the browser, so they need every item; without this, item 21 onwards could not
// be found or edited.
const getAllPages = async (url, params = {}) => {
  const response = await apiClient.get(url, { params })
  if (!Array.isArray(response.data?.results)) return response
  const items = [...response.data.results]
  let hasMore = !!response.data.next
  for (let page = 2; hasMore; page++) {
    const { data } = await apiClient.get(url, { params: { ...params, page } })
    items.push(...data.results)
    hasMore = !!data.next
  }
  return { ...response, data: items }
}

const categoryApi = (base) => ({
  list: () => getAllPages(base),
  create: (data) => apiClient.post(base, data),
  update: (id, data) => apiClient.patch(`${base}${id}/`, data),
  delete: (id) => apiClient.delete(`${base}${id}/`),
})

const createFormData = (data) => {
  if (data instanceof FormData) return data
  const formData = new FormData()
  Object.keys(data).forEach(key => {
    const value = data[key]

    // Handle file fields first
    const fileFields = ['featured_image', 'secondary_image', 'thumbnail', 'file', 'image', 'photo', 'video_file', 'logo', 'favicon']
    if (fileFields.includes(key)) {
      if (value instanceof File) {
        formData.append(key, value)
      } else if (value === null) {
        // To delete a file, send an empty string for the field
        formData.append(key, '')
      }
      // If it's a string (existing URL), or any other case for a file field, do nothing.
      // The backend will keep the existing file if the key is not present or not a file.
      return
    }

    // An empty value clears these. Skipping null left the old one in place, so
    // "no category" and "clear schedule" never saved.
    if (value === null && ['category', 'category_id', 'scheduled_publish_at'].includes(key)) {
      formData.append(key, '')
      return
    }

    // Skip null/undefined for non-file fields
    if (value === null || value === undefined) {
      return
    }

    // Handle tags array
    if (key === 'tags') {
      if (Array.isArray(value) && value.length > 0) {
        value.forEach(tag => {
          const tagId = typeof tag === 'number' ? tag : parseInt(tag, 10)
          if (!isNaN(tagId) && tagId > 0) {
            formData.append('tags', tagId)
          }
        })
      }
      return
    }

    // Handle category and category_id
    if (key === 'category' || key === 'category_id') {
      if (value === '') return // Don't append if it's an empty string
      const categoryId = typeof value === 'number' ? value : parseInt(value, 10)
      if (!isNaN(categoryId) && categoryId > 0) {
        formData.append(key, categoryId.toString())
      }
      return
    }

    // Handle boolean values
    if (typeof value === 'boolean') {
      formData.append(key, value ? 'true' : 'false')
      return
    }

    // Handle number values
    if (typeof value === 'number') {
      formData.append(key, value.toString())
      return
    }
    
    // Handle objects (e.g., for JSON fields)
    if (typeof value === 'object' && value !== null) {
      formData.append(key, JSON.stringify(value))
      return
    }

    // For all other fields (strings), append them.
    // This will also handle empty strings for fields that allow them.
    formData.append(key, value)
  })
  return formData
}

apiClient.interceptors.request.use(
  (config) => {
    const authStore = useAuthStore() // Use the auth store
    const token = authStore.token // Get token from the store
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => Promise.reject(error)
)

apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config
    const status = error.response?.status
    const authStore = useAuthStore()

    // Never attempt a refresh for the auth endpoints themselves, and only try
    // once per request (guard against infinite retry loops).
    const isAuthEndpoint =
      originalRequest?.url?.includes('/auth/token/refresh/') ||
      originalRequest?.url?.includes('/auth/login/')

    if (status === 401 && originalRequest && !originalRequest._retry && !isAuthEndpoint && authStore.refreshToken) {
      originalRequest._retry = true
      try {
        // Refresh the access token and replay the original request once.
        const newAccess = await authStore.refreshAccessToken()
        originalRequest.headers = originalRequest.headers || {}
        originalRequest.headers.Authorization = `Bearer ${newAccess}`
        return apiClient(originalRequest)
      } catch (refreshError) {
        // Refresh failed — fully clear auth state (store refs + storage) so the
        // app doesn't stay "logged in with a dead token" and hang, then redirect.
        await authStore.logout()
        if (router.currentRoute.value.path !== '/login') {
          router.push('/login')
        }
        return Promise.reject(refreshError)
      }
    }

    if (status === 401) {
      // No refresh token, retry already spent, or an auth endpoint failed:
      // clear everything (this also resets the Pinia store refs, unlike the
      // previous localStorage-only cleanup) and send the user to login.
      await authStore.logout()
      if (router.currentRoute.value.path !== '/login') {
        router.push('/login')
      }
    }

    return Promise.reject(error)
  }
)

export const api = {
  get: (url, config) => apiClient.get(url, config),
  post: (url, data, config) => apiClient.post(url, data, config),
  put: (url, data, config) => apiClient.put(url, data, config),
  patch: (url, data, config) => apiClient.patch(url, data, config),
  delete: (url, config) => apiClient.delete(url, config),
  // Site content endpoints (full URL to avoid /api prefix)
  siteContent: {
    update: (key, data) => axios.put(`${import.meta.env.VITE_API_URL}/content/site-content/${key}/`, data),
    create: (data) => axios.post(`${import.meta.env.VITE_API_URL}/content/site-content/`, data),
  },

  auth: {
    login: (credentials) => apiClient.post('/auth/login/', credentials),
    profile: () => apiClient.get('/auth/profile/'),
    refreshToken: (refreshToken) => apiClient.post('/auth/token/refresh/', { refresh: refreshToken }),
  },

  dashboard: {
    stats: () => apiClient.get('/dashboard/stats/'),
    analytics: (params) => apiClient.get('/dashboard/analytics/', { params }),
    topContent: () => apiClient.get('/dashboard/top-content/'),
  },

  posts: {
    list: (params) => getAllPages('/posts/', params),
    get: (slug) => apiClient.get(`/posts/${slug}/`),
    create: (data) => apiClient.post('/posts/', createFormData(data), {
      headers: { 'Content-Type': 'multipart/form-data' }
    }),
    update: (slug, data) => apiClient.put(`/posts/${slug}/`, createFormData(data), {
      headers: { 'Content-Type': 'multipart/form-data' }
    }),
    delete: (slug) => apiClient.delete(`/posts/${slug}/`),
    history: (id) => apiClient.get(`/posts/${id}/history/`),
    previewToken: (slug) => apiClient.get(`/posts/${slug}/preview-token/`),
    // A picture placed inside the post text. Works before the post is saved.
    uploadContentImage: (file) => apiClient.post('/posts/content-images/', createFormData({ image: file }), {
      headers: { 'Content-Type': 'multipart/form-data' }
    }),
    // Unlimited gallery images for a post (keyed by numeric post id, not slug).
    images: {
      list: (postId) => apiClient.get(`/posts/${postId}/images/`),
      create: (postId, data) => apiClient.post(`/posts/${postId}/images/`, createFormData(data), {
        headers: { 'Content-Type': 'multipart/form-data' }
      }),
      update: (postId, imageId, data) => apiClient.patch(`/posts/${postId}/images/${imageId}/`, createFormData(data), {
        headers: { 'Content-Type': 'multipart/form-data' }
      }),
      delete: (postId, imageId) => apiClient.delete(`/posts/${postId}/images/${imageId}/`),
    },
    categories: categoryApi('/posts/categories/'),
    tags: () => apiClient.get('/posts/tags/'),
  },

  videos: {
    list: (params) => getAllPages('/videos/', params),
    get: (slug) => apiClient.get(`/videos/${slug}/`),
    create: (data) => apiClient.post('/videos/', createFormData(data), {
      headers: { 'Content-Type': 'multipart/form-data' }
    }),
    update: (slug, data) => apiClient.put(`/videos/${slug}/`, createFormData(data), {
      headers: { 'Content-Type': 'multipart/form-data' }
    }),
    delete: (slug) => apiClient.delete(`/videos/${slug}/`),
    categories: categoryApi('/videos/categories/'),
  },

  resources: {
    list: (params) => getAllPages('/resources/', params),
    get: (slug) => apiClient.get(`/resources/${slug}/`),
    create: (data) => apiClient.post('/resources/', createFormData(data), {
      headers: { 'Content-Type': 'multipart/form-data' }
    }),
    update: (slug, data) => apiClient.put(`/resources/${slug}/`, createFormData(data), {
      headers: { 'Content-Type': 'multipart/form-data' }
    }),
    delete: (slug) => apiClient.delete(`/resources/${slug}/`),
    stats: () => apiClient.get('/resources/stats/'),
    categories: categoryApi('/resources/categories/'),
  },

  faqs: {
    list: (params) => getAllPages('/faqs/', params),
    get: (id) => apiClient.get(`/faqs/${id}/`),
    create: (data) => apiClient.post('/faqs/', data),
    update: (id, data) => apiClient.put(`/faqs/${id}/`, data),
    delete: (id) => apiClient.delete(`/faqs/${id}/`),
    categories: categoryApi('/faqs/categories/'),
  },

  partners: {
    list: (params) => getAllPages('/partners/', params),
    get: (slug) => apiClient.get(`/partners/${slug}/`),
    create: (data) => apiClient.post('/partners/', createFormData(data), {
      headers: { 'Content-Type': 'multipart/form-data' }
    }),
    update: (slug, data) => apiClient.put(`/partners/${slug}/`, createFormData(data), {
      headers: { 'Content-Type': 'multipart/form-data' }
    }),
    delete: (slug) => apiClient.delete(`/partners/${slug}/`),
  },

  reports: {
    list: (params) => apiClient.get('/reports/list/', { params }),
    get: (id) => apiClient.get(`/reports/${id}/`),
    // PATCH: callers send only what changed. PUT demanded every field, so
    // Escalate and Forward were always refused.
    update: (id, data) => apiClient.patch(`/reports/${id}/`, data),
    assignees: () => apiClient.get('/reports/assignees/'),
    addFollowUp: (id, data) => apiClient.post(`/reports/${id}/followup/`, data),
    // Both make several helpline calls in a row, so allow longer than usual.
    helplineCaseOptions: (id) => apiClient.get(`/reports/${id}/helpline-case/`, { timeout: 60000 }),
    createHelplineCase: (id, data) => apiClient.post(`/reports/${id}/helpline-case/`, data, { timeout: 60000 }),
    history: (id) => apiClient.get(`/reports/${id}/history/`),
    exportPdf: (id) => apiClient.get(`/reports/${id}/export/pdf/`, { responseType: 'blob' }),
    exportCsv: (params) => apiClient.get('/reports/export/csv/', { params, responseType: 'blob' }),
  },

  users: {
    list: (params) => apiClient.get('/auth/users/', { params }),
    get: (id) => apiClient.get(`/auth/users/${id}/`),
    create: (data) => apiClient.post('/auth/register/', data),
    update: (id, data) => apiClient.put(`/auth/users/${id}/`, data),
    delete: (id) => apiClient.delete(`/auth/users/${id}/`),
  },

  roles: {
    list: () => apiClient.get('/auth/roles/'),
    get: (id) => apiClient.get(`/auth/roles/${id}/`),
    create: (data) => apiClient.post('/auth/roles/', data),
    update: (id, data) => apiClient.patch(`/auth/roles/${id}/`, data),
    delete: (id) => apiClient.delete(`/auth/roles/${id}/`),
  },

  permissions: {
    list: () => apiClient.get('/auth/permissions/'),
  },

  contacts: {
    list: (params) => apiClient.get('/content/contacts/', { params }),
    get: (id) => apiClient.get(`/content/contacts/${id}/`),
    create: (data) => apiClient.post('/content/contacts/', data),
    update: (id, data) => apiClient.put(`/content/contacts/${id}/`, data),
    delete: (id) => apiClient.delete(`/content/contacts/${id}/`),
  },

  coreValues: {
    list: (params) => apiClient.get('/content/core-values/', { params }),
    get: (id) => apiClient.get(`/content/core-values/${id}/`),
    create: (data) => apiClient.post('/content/core-values/', data),
    update: (id, data) => apiClient.put(`/content/core-values/${id}/`, data),
    delete: (id) => apiClient.delete(`/content/core-values/${id}/`),
  },

  teamMembers: {
    list: (params) => apiClient.get('/content/team-members/', { params }),
    get: (id) => apiClient.get(`/content/team-members/${id}/`),
    create: (data) => apiClient.post('/content/team-members/', createFormData(data), {
      headers: { 'Content-Type': 'multipart/form-data' }
    }),
    update: (id, data) => apiClient.put(`/content/team-members/${id}/`, createFormData(data), {
      headers: { 'Content-Type': 'multipart/form-data' }
    }),
    delete: (id) => apiClient.delete(`/content/team-members/${id}/`),
  },

  whoWeAreImages: {
    list: (params) => apiClient.get('/content/who-we-are-images/', { params }),
    get: (position) => apiClient.get(`/content/who-we-are-images/${position}/`),
    create: (data) => apiClient.post('/content/who-we-are-images/', createFormData(data), {
      headers: { 'Content-Type': 'multipart/form-data' }
    }),
    update: (position, data) => apiClient.put(`/content/who-we-are-images/${position}/`, createFormData(data), {
      headers: { 'Content-Type': 'multipart/form-data' }
    }),
    delete: (position) => apiClient.delete(`/content/who-we-are-images/${position}/`),
  },

  operationsImages: {
    list: (params) => apiClient.get('/content/operations-images/', { params }),
    get: (position) => apiClient.get(`/content/operations-images/${position}/`),
    create: (data) => apiClient.post('/content/operations-images/', createFormData(data), {
      headers: { 'Content-Type': 'multipart/form-data' }
    }),
    update: (position, data) => apiClient.put(`/content/operations-images/${position}/`, createFormData(data), {
      headers: { 'Content-Type': 'multipart/form-data' }
    }),
    delete: (position) => apiClient.delete(`/content/operations-images/${position}/`),
  },

  protectionApproaches: {
    list: (params) => apiClient.get('/content/protection-approach/', { params }),
    get: (id) => apiClient.get(`/content/protection-approach/${id}/`),
    create: (data) => apiClient.post('/content/protection-approach/', data),
    update: (id, data) => apiClient.put(`/content/protection-approach/${id}/`, data),
    delete: (id) => apiClient.delete(`/content/protection-approach/${id}/`),
  },

  socialMedia: {
    list: (params) => apiClient.get('/social/posts/', { params }),
    get: (id) => apiClient.get(`/social/posts/${id}/`),
    create: (data) => apiClient.post('/social/posts/', createFormData(data), {
      headers: { 'Content-Type': 'multipart/form-data' }
    }),
    update: (id, data) => apiClient.put(`/social/posts/${id}/`, createFormData(data), {
      headers: { 'Content-Type': 'multipart/form-data' }
    }),
    delete: (id) => apiClient.delete(`/social/posts/${id}/`),
    fetchMetadata: (url) => apiClient.post('/social/posts/fetch-metadata/', { url }),
    channels: {
      get: () => apiClient.get('/social/channels/'),
      update: (data) => apiClient.put('/social/channels/', data),
    },
    contact: {
      get: () => apiClient.get('/social/contact/'),
      update: (data) => apiClient.put('/social/contact/', data),
    },
  },

  siteSettings: {
    get: () => apiClient.get('/sitesettings/'),
    update: (data) => apiClient.put('/sitesettings/', data),
    history: () => apiClient.get('/sitesettings/history/'),
  },

  organizationProfile: {
    get: () => apiClient.get('/sitesettings/organization/'),
    update: (data) => apiClient.put('/sitesettings/organization/', createFormData(data), {
      headers: { 'Content-Type': 'multipart/form-data' }
    }),
    history: () => apiClient.get('/sitesettings/organization/history/'),
  },

  services: {
    list: (params) => apiClient.get('/services/', { params }),
    get: (id) => apiClient.get(`/services/${id}/`),
    create: (data) => apiClient.post('/services/', data),
    update: (id, data) => apiClient.put(`/services/${id}/`, data),
    delete: (id) => apiClient.delete(`/services/${id}/`),
  },

  helpServices: {
    list: (params) => apiClient.get('/services/help-services/', { params }),
    get: (id) => apiClient.get(`/services/help-services/${id}/`),
    create: (data) => apiClient.post('/services/help-services/', data),
    update: (id, data) => apiClient.put(`/services/help-services/${id}/`, data),
    delete: (id) => apiClient.delete(`/services/help-services/${id}/`),
    steps: {
      create: (data) => apiClient.post('/services/help-steps/', data),
      update: (id, data) => apiClient.put(`/services/help-steps/${id}/`, data),
      delete: (id) => apiClient.delete(`/services/help-steps/${id}/`),
    }
  },

  feedback: {
    list: (params) => apiClient.get('/contact/feedback/list/', { params }),
    update: (id, data) => apiClient.patch(`/contact/feedback/${id}/`, data),
    delete: (id) => apiClient.delete(`/contact/feedback/${id}/`),
    exportPdf: (id) => apiClient.get(`/contact/feedback/${id}/export/pdf/`, { responseType: 'blob' }),
    convert: (id, data) => apiClient.post(`/contact/feedback/${id}/convert/`, data),
    exportCsv: (params) => apiClient.get('/contact/feedback/export/csv/', { params, responseType: 'blob' }),
  },

  timeline: {
    list: (params) => apiClient.get('/timeline/', { params }),
    get: (id) => apiClient.get(`/timeline/${id}/`),
    create: (data) => apiClient.post('/timeline/', data),
    update: (id, data) => apiClient.put(`/timeline/${id}/`, data),
    delete: (id) => apiClient.delete(`/timeline/${id}/`),
  },
}

// Triggers a browser "Save As" for a blob-response (responseType: 'blob')
// Axios request, e.g. a PDF/CSV export. Prefers the filename the server
// set via Content-Disposition, falling back to the given name.
export const downloadBlobResponse = (response, fallbackFilename) => {
  const disposition = response.headers?.['content-disposition'] || ''
  const match = disposition.match(/filename="?([^"]+)"?/)
  const filename = match ? match[1] : fallbackFilename

  const url = window.URL.createObjectURL(new Blob([response.data]))
  const link = document.createElement('a')
  link.href = url
  link.setAttribute('download', filename)
  document.body.appendChild(link)
  link.click()
  link.remove()
  window.URL.revokeObjectURL(url)
}

export default apiClient
