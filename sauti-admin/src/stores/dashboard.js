import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api } from '@/utils/api'
import { useAuthStore } from '@/stores/auth'

const STATS_TTL = 2 * 60 * 1000 // 2 minutes
const CONTENT_TTL = 1 * 60 * 1000 // 1 minute

function isCacheFresh(timestamp, ttl) {
  if (!timestamp) return false
  return Date.now() - timestamp < ttl
}

export const useDashboardStore = defineStore('dashboard', () => {
  // State
  const stats = ref(null) // null until loaded, so "unknown" is never shown as 0
  const contentList = ref([])
  const topContent = ref([])
  const loading = ref(false)
  const error = ref(null)

  // Cache metadata
  const lastFetchedStats = ref(null)
  const lastFetchedContent = ref(null)

  // De-duplication
  let fetchingStatsPromise = null
  let fetchingContentPromise = null

  // The cache outlives a logout; never show one person's figures to the next.
  const cachedForUser = ref(null)
  function dropOtherUsersCache() {
    const userId = useAuthStore().user?.id ?? null
    if (cachedForUser.value === userId) return
    cachedForUser.value = userId
    stats.value = null
    contentList.value = []
    invalidateCache()
  }

  // Actions
  async function fetchStats(forceRefresh = false) {
    dropOtherUsersCache()
    if (!forceRefresh && isCacheFresh(lastFetchedStats.value, STATS_TTL) && stats.value) {
      return stats.value
    }

    if (fetchingStatsPromise) return fetchingStatsPromise

    loading.value = true
    error.value = null

    fetchingStatsPromise = (async () => {
      try {
        const response = await api.dashboard.stats()
        stats.value = response.data
        lastFetchedStats.value = Date.now()
        return stats.value
      } catch (err) {
        error.value = err.message || 'Failed to fetch stats'
        console.error('Failed to fetch stats:', err)

        throw err
      } finally {
        loading.value = false
        fetchingStatsPromise = null
      }
    })()

    return fetchingStatsPromise
  }

  async function fetchContentList(forceRefresh = false) {
    dropOtherUsersCache()
    if (!forceRefresh && isCacheFresh(lastFetchedContent.value, CONTENT_TTL) && contentList.value.length > 0) {
      return contentList.value
    }

    if (fetchingContentPromise) return fetchingContentPromise

    loading.value = true
    error.value = null

    fetchingContentPromise = (async () => {
      try {
        const [postsResponse, videosResponse] = await Promise.all([api.posts.list(), api.videos.list()])
        const postsData = postsResponse.data
        const posts = Array.isArray(postsData) ? postsData : (postsData.results && Array.isArray(postsData.results) ? postsData.results : [])

        // Transform posts to content list format
        const transformedPosts = posts.map(post => ({
          id: post.id,
          title: post.title,
          excerpt: post.excerpt,
          type: 'blog',
          status: post.status?.toUpperCase() === 'PUBLISHED' ? 'published' : 'draft',
          date: new Date(post.created_at).toLocaleDateString(),
          createdAt: post.created_at,
          slug: post.slug,
          views: post.views_count || 0
        }))

        const videosData = videosResponse.data
        const videos = Array.isArray(videosData) ? videosData : (videosData.results && Array.isArray(videosData.results) ? videosData.results : [])

        // Transform videos to content list format
        const transformedVideos = videos.map(video => ({
          id: video.id,
          title: video.title,
          excerpt: video.description,
          type: 'video',
          status: video.status?.toUpperCase() === 'PUBLISHED' ? 'published' : 'draft',
          date: new Date(video.created_at).toLocaleDateString(),
          createdAt: video.created_at,
          slug: video.slug,
          views: video.views_count || 0
        }))

        contentList.value = [...transformedPosts, ...transformedVideos]
          .sort((a, b) => new Date(b.createdAt) - new Date(a.createdAt))
        lastFetchedContent.value = Date.now()
        return contentList.value
      } catch (err) {
        error.value = err.message || 'Failed to fetch content'
        console.error('Failed to fetch content:', err)
        throw err
      } finally {
        loading.value = false
        fetchingContentPromise = null
      }
    })()

    return fetchingContentPromise
  }

  async function fetchTopContent() {
    try {
      const response = await api.dashboard.topContent()
      const data = response.data
      topContent.value = Array.isArray(data) ? data : (data.results && Array.isArray(data.results) ? data.results : [])
      return topContent.value
    } catch (err) {
      console.error('Failed to fetch top content:', err)
      topContent.value = []
      return topContent.value
    }
  }

  function invalidateCache() {
    lastFetchedStats.value = null
    lastFetchedContent.value = null
  }

  return {
    stats,
    contentList,
    topContent,
    loading,
    error,
    cachedForUser,
    lastFetchedStats,
    lastFetchedContent,
    fetchStats,
    fetchContentList,
    fetchTopContent,
    invalidateCache,
  }
}, {
  persist: {
    key: 'sauti-admin-dashboard',
    storage: sessionStorage,
    paths: ['cachedForUser', 'stats', 'contentList', 'lastFetchedStats', 'lastFetchedContent']
  }
})
