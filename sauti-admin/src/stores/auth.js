import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { api } from '@/utils/api'

export const useAuthStore = defineStore('auth', () => {
  // State
  const token = ref(localStorage.getItem('admin_token') || null)
  const refreshToken = ref(localStorage.getItem('admin_refresh_token') || null)
  const user = ref((() => {
    try {
      const userData = localStorage.getItem('admin_user')
      return userData ? JSON.parse(userData) : null
    } catch (error) {
      console.error('Error parsing user data from localStorage:', error)
      return null
    }
  })())
  const loading = ref(false)
  const error = ref(null)
  
  // Getters
  const isAuthenticated = computed(() => !!token.value)
  // Role is now a freely-editable record (see Role/Permission models), not a
  // fixed 'ADMIN'/'EDITOR' string, so gating reflects the actual permissions
  // the backend computed for this user (is_admin/permissions on UserSerializer)
  // rather than a role's name.
  const isAdmin = computed(() => !!user.value?.is_admin)
  const isEditor = computed(() => isAdmin.value || !!user.value?.permissions?.includes('manage_posts'))
  const hasPermission = (codename) => isAdmin.value || !!user.value?.permissions?.includes(codename)
  const userFullName = computed(() => {
    if (!user.value) return ''
    return `${user.value.first_name || ''} ${user.value.last_name || ''}`.trim() || user.value.username
  })
  
  // Actions
  async function login(credentials) {
    loading.value = true
    error.value = null
    
    try {
      // Real API authentication
      const response = await api.auth.login(credentials)
      const { access, refresh, user: userData } = response.data
      
      // Store tokens
      token.value = access
      refreshToken.value = refresh
      user.value = userData
      
      // Persist to localStorage
      localStorage.setItem('admin_token', access)
      localStorage.setItem('admin_refresh_token', refresh)
      localStorage.setItem('admin_user', JSON.stringify(userData))
      
      return response.data
    } catch (err) {
      error.value = err.response?.data?.detail || err.message || 'Login failed'
      throw err
    } finally {
      loading.value = false
    }
  }
  
  async function logout() {
    // Clear all auth data
    token.value = null
    refreshToken.value = null
    user.value = null
    
    // Clear localStorage
    localStorage.removeItem('admin_token')
    localStorage.removeItem('admin_refresh_token')
    localStorage.removeItem('admin_user')
  }
  
  async function refreshAccessToken() {
    if (!refreshToken.value) {
      throw new Error('No refresh token available')
    }
    
    try {
      const response = await api.auth.refreshToken(refreshToken.value)
      const { access, refresh } = response.data

      token.value = access
      localStorage.setItem('admin_token', access)

      // The backend rotates refresh tokens (ROTATE_REFRESH_TOKENS=True) and
      // blacklists the old one, so persist the new refresh token when present
      // — otherwise the next refresh would use a blacklisted token and fail.
      if (refresh) {
        refreshToken.value = refresh
        localStorage.setItem('admin_refresh_token', refresh)
      }

      return access
    } catch (err) {
      // If refresh fails, logout user
      logout()
      throw err
    }
  }
  
  async function fetchProfile() {
    try {
      const response = await api.auth.profile()
      user.value = response.data
      localStorage.setItem('admin_user', JSON.stringify(response.data))
      return response.data
    } catch (err) {
      console.error('Failed to fetch profile:', err)
      throw err
    }
  }
  
  return {
    // State
    token,
    refreshToken,
    user,
    loading,
    error,
    
    // Getters
    isAuthenticated,
    isAdmin,
    isEditor,
    hasPermission,
    userFullName,
    
    // Actions
    login,
    logout,
    refreshAccessToken,
    fetchProfile,
  }
})
