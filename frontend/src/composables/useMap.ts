import { ref, type Ref } from 'vue'
import L from 'leaflet'

// Fix default marker icon paths for bundlers
import markerIcon2x from 'leaflet/dist/images/marker-icon-2x.png'
import markerIcon from 'leaflet/dist/images/marker-icon.png'
import markerShadow from 'leaflet/dist/images/marker-shadow.png'

delete (L.Icon.Default.prototype as any)._getIconUrl
L.Icon.Default.mergeOptions({
  iconRetinaUrl: markerIcon2x,
  iconUrl: markerIcon,
  shadowUrl: markerShadow,
})

export interface MapOptions {
  center: [number, number]
  zoom: number
  tileUrl?: string
  attribution?: string
}

const DEFAULT_OPTIONS: MapOptions = {
  center: [39.9042, 116.4074], // Beijing
  zoom: 13,
}

const TILE_PROVIDERS = {
  amap: {
    url: 'https://webrd0{s}.is.autonavi.com/appmaptile?lang=zh_cn&size=1&scale=1&style=8&x={x}&y={y}&z={z}',
    attribution: '&copy; 高德地图',
    subdomains: ['1', '2', '3', '4'],
  },
  osm: {
    url: 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
    attribution: '&copy; OpenStreetMap contributors',
  },
}

export function useMap(containerRef: Ref<HTMLElement | null>, options?: Partial<MapOptions>) {
  const mapInstance = ref<L.Map | null>(null)
  const tileLayer = ref<L.TileLayer | null>(null)
  const currentProvider = ref<'amap' | 'osm'>('amap')

  function initMap() {
    if (!containerRef.value) return

    const opts = { ...DEFAULT_OPTIONS, ...options }

    mapInstance.value = L.map(containerRef.value, {
      center: opts.center,
      zoom: opts.zoom,
      preferCanvas: true,
    })

    switchProvider(currentProvider.value)
  }

  function switchProvider(provider: 'amap' | 'osm') {
    if (!mapInstance.value) return

    currentProvider.value = provider
    const config = TILE_PROVIDERS[provider]

    if (tileLayer.value) {
      mapInstance.value.removeLayer(tileLayer.value)
    }

    tileLayer.value = L.tileLayer(config.url, {
      attribution: config.attribution,
      subdomains: (config as any).subdomains || [],
    }).addTo(mapInstance.value)
  }

  function addMarker(
    lat: number,
    lng: number,
    options?: {
      popup?: string
      icon?: L.Icon
      id?: string
      rotation?: number
    }
  ): L.Marker {
    if (!mapInstance.value) throw new Error('Map not initialized')

    const marker = L.marker([lat, lng], {
      icon: options?.icon || createCarIcon('online', options?.rotation || 0),
    })

    if (options?.popup) {
      marker.bindPopup(options.popup)
    }

    if (options?.id) {
      ;(marker as any)._deviceId = options.id
    }

    marker.addTo(mapInstance.value)
    return marker
  }

  function drawPolyline(
    points: [number, number][],
    options?: { color?: string; weight?: number }
  ): L.Polyline {
    if (!mapInstance.value) throw new Error('Map not initialized')

    const polyline = L.polyline(points, {
      color: options?.color || '#409EFF',
      weight: options?.weight || 4,
      opacity: 0.8,
    }).addTo(mapInstance.value)

    return polyline
  }

  function setView(lat: number, lng: number, zoom?: number) {
    mapInstance.value?.setView([lat, lng], zoom)
  }

  function fitBounds(points: [number, number][]) {
    if (points.length === 0) return
    const bounds = L.latLngBounds(points.map((p) => L.latLng(p[0], p[1])))
    mapInstance.value?.fitBounds(bounds, { padding: [50, 50] })
  }

  function destroy() {
    mapInstance.value?.remove()
    mapInstance.value = null
  }

  return {
    mapInstance,
    currentProvider,
    initMap,
    switchProvider,
    addMarker,
    drawPolyline,
    setView,
    fitBounds,
    destroy,
  }
}

function createCarIcon(status: string, rotation: number = 0): L.DivIcon {
  const color = status === 'online' ? '#67C23A' : '#909399'
  return L.divIcon({
    html: `<div style="
      width: 24px; height: 24px;
      background: ${color};
      border: 2px solid #fff;
      border-radius: 50%;
      box-shadow: 0 2px 6px rgba(0,0,0,0.3);
      transform: rotate(${rotation}deg);
      display: flex; align-items: center; justify-content: center;
    ">
      <div style="width: 0; height: 0;
        border-left: 5px solid transparent;
        border-right: 5px solid transparent;
        border-bottom: 10px solid #fff;
        transform: translateY(-1px);
      "></div>
    </div>`,
    iconSize: [24, 24],
    iconAnchor: [12, 12],
    className: '',
  })
}
