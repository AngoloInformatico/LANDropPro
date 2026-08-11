let fallbackSequence = 0

export function createClientId(cryptoProvider = globalThis.crypto) {
  if (typeof cryptoProvider?.randomUUID === 'function') return cryptoProvider.randomUUID()
  fallbackSequence += 1
  return `landrop-${Date.now().toString(36)}-${fallbackSequence.toString(36)}-${Math.random().toString(36).slice(2, 9)}`
}

export async function copyText(value) {
  if (!value) return false
  try {
    if (globalThis.navigator?.clipboard?.writeText) {
      await globalThis.navigator.clipboard.writeText(value)
      return true
    }
  } catch {
    // I browser mobili possono bloccare Clipboard API sulle pagine HTTP LAN.
  }
  if (!globalThis.document) return false
  const field = document.createElement('textarea')
  field.value = value
  field.style.position = 'fixed'
  field.style.opacity = '0'
  document.body.appendChild(field)
  field.select()
  const copied = document.execCommand('copy')
  field.remove()
  return copied
}
