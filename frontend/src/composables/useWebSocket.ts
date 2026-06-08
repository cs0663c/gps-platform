import { ref, onMounted, onUnmounted } from 'vue'
import { useAuthStore } from '@/stores/auth'
import { useRealtimeStore } from '@/stores/realtime'
import type { WSMessage } from '@/types'

export function useWebSocket() {
  const ws = ref<WebSocket | null>(null)
  const connected = ref(false)
  const auth = useAuthStore()
  const realtime = useRealtimeStore()

  let reconnectTimer: ReturnType<typeof setTimeout> | null = null
  let pingTimer: ReturnType<typeof setInterval> | null = null

  function connect() {
    if (!auth.token) return

    const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:'
    const url = `${protocol}//${location.host}/ws/realtime?token=${auth.token}`

    ws.value = new WebSocket(url)

    ws.value.onopen = () => {
      connected.value = true
      // Send ping every 30 seconds
      pingTimer = setInterval(() => {
        ws.value?.send('ping')
      }, 30000)
    }

    ws.value.onmessage = (event) => {
      try {
        const msg: WSMessage = JSON.parse(event.data)
        if (msg.type === 'location_update') {
          realtime.updateLocation(msg.data)
        }
      } catch {}
    }

    ws.value.onclose = () => {
      connected.value = false
      if (pingTimer) clearInterval(pingTimer)
      // Reconnect after 5 seconds
      reconnectTimer = setTimeout(connect, 5000)
    }

    ws.value.onerror = () => {
      ws.value?.close()
    }
  }

  function disconnect() {
    if (pingTimer) clearInterval(pingTimer)
    if (reconnectTimer) clearTimeout(reconnectTimer)
    ws.value?.close()
  }

  onMounted(connect)
  onUnmounted(disconnect)

  return { connected }
}
