const sdks = {
  naver: {
    url: 'https://oapi.map.naver.com/openapi/v3/maps.js',
    params: { ncpKeyId: import.meta.env.VITE_NAVER_MAP_KEY?.trim() },
    authCallback: 'navermap_authFailure',
    getMaps: () => window.naver?.maps,
    isReady: (maps) => maps?.Map && maps.LatLng && maps.Marker,
  },
  google: {
    url: 'https://maps.googleapis.com/maps/api/js',
    params: {
      key: import.meta.env.VITE_GOOGLE_MAP_KEY?.trim(),
      loading: 'async',
      libraries: 'marker',
    },
    authCallback: 'gm_authFailure',
    getMaps: () => window.google?.maps,
    isReady: (maps) => maps?.Map && maps.marker?.AdvancedMarkerElement,
  },
}

const loads = new Map()
const authFailures = new EventTarget()
const deniedProviders = new Set()

export function hasMapKey(provider) {
  const { key, ncpKeyId } = sdks[provider].params
  return Boolean(key || ncpKeyId)
}

export function onMapAuthFailure(provider, listener) {
  authFailures.addEventListener(provider, listener)
  return () => authFailures.removeEventListener(provider, listener)
}

export function loadMaps(provider) {
  if (deniedProviders.has(provider)) {
    return Promise.reject(new Error('지도 SDK 인증에 실패했습니다.'))
  }
  if (loads.has(provider)) return loads.get(provider)

  const { url, params, authCallback, getMaps, isReady } = sdks[provider]
  const callback = `pumjaMapReady_${provider}`
  const previousAuthCallback = window[authCallback]
  const script = document.createElement('script')
  const source = new URL(url)
  source.search = new URLSearchParams({ ...params, callback })
  script.src = source.href
  script.async = true

  const sdk = new Promise((resolve, reject) => {
    let readinessCheck
    const timeout = window.setTimeout(fail, 12000)

    function clearLoading() {
      window.clearTimeout(timeout)
      window.clearTimeout(readinessCheck)
      script.onerror = null
      delete window[callback]
    }

    function fail() {
      clearLoading()
      window[authCallback] = previousAuthCallback
      script.remove()
      reject(new Error('지도 SDK를 불러오지 못했습니다.'))
    }

    window[authCallback] = () => {
      deniedProviders.add(provider)
      authFailures.dispatchEvent(new Event(provider))
      if (window[callback]) fail()
      previousAuthCallback?.()
    }

    function completeWhenReady() {
      window.clearTimeout(readinessCheck)
      const maps = getMaps()
      // 네이버 SDK는 콜백이 호출된 뒤에 지도 생성 함수를 등록할 수 있다.
      if (!isReady(maps)) {
        readinessCheck = window.setTimeout(completeWhenReady, 50)
        return
      }
      clearLoading()
      resolve(maps)
    }

    window[callback] = completeWhenReady
    script.onerror = fail
    document.head.append(script)
  }).catch((error) => {
    loads.delete(provider)
    throw error
  })

  loads.set(provider, sdk)
  return sdk
}
