import React, { useEffect, useMemo, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { copyText, createClientId } from './utils'
import './styles.css'

const api = (path, options) => fetch(path, options)

const formatBytes = (value = 0) => {
  const units = ['B', 'KB', 'MB', 'GB']
  let amount = value
  let unit = 0
  while (amount >= 1024 && unit < units.length - 1) {
    amount /= 1024
    unit += 1
  }
  return `${amount.toFixed(unit ? 1 : 0)} ${units[unit]}`
}

const initialTheme = () => {
  const requested = new URLSearchParams(location.search).get('theme')
  if (requested === 'dark' || requested === 'light') return requested
  try {
    const stored = localStorage.getItem('landrop-theme')
    if (stored === 'dark' || stored === 'light') return stored
  } catch {
    // Alcuni browser mobili limitano localStorage in modalità privata.
  }
  return globalThis.matchMedia?.('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
}

const initialViewMode = (
  search = globalThis.location?.search || '',
  userAgent = globalThis.navigator?.userAgent || '',
  mobilePointer = Boolean(globalThis.matchMedia?.('(pointer: coarse) and (max-width: 900px)').matches),
) => {
  const requested = new URLSearchParams(search).get('view')
  if (requested === 'server' || requested === 'client') return requested
  return /Android|iPhone|iPad|iPod|Mobile/i.test(userAgent) || mobilePointer ? 'client' : 'auto'
}

function App() {
  const [status, setStatus] = useState(null)
  const [files, setFiles] = useState([])
  const [transfer, setTransfer] = useState(null)
  const [pin, setPin] = useState('')
  const [token, setToken] = useState('')
  const [notice, setNotice] = useState('')
  const [directoryPicker, setDirectoryPicker] = useState(null)
  const [theme, setTheme] = useState(initialTheme)
  const fileInput = useRef(null)
  const folderInput = useRef(null)
  const total = useMemo(() => files.reduce((sum, item) => sum + item.file.size, 0), [files])

  const refresh = async () => {
    try {
      const response = await api('/api/status')
      if (!response.ok) throw new Error('Stato del server non disponibile')
      setStatus(await response.json())
      setNotice('')
    } catch {
      setNotice('Server non raggiungibile. Controlla la rete e riprova.')
    }
  }

  useEffect(() => {
    refresh()
    const timer = setInterval(refresh, 5000)
    return () => clearInterval(timer)
  }, [])

  useEffect(() => {
    document.documentElement.classList.toggle('dark', theme === 'dark')
    try {
      localStorage.setItem('landrop-theme', theme)
    } catch {
      // Il tema resta comunque attivo per la sessione corrente.
    }
  }, [theme])

  const addFiles = (list) => {
    const selected = Array.from(list || []).map((file) => ({
      file,
      path: file.webkitRelativePath || file.name,
      id: createClientId(),
    }))
    if (!selected.length) return
    setFiles((current) => [...current, ...selected])
    setNotice(`${selected.length} ${selected.length === 1 ? 'elemento selezionato' : 'elementi selezionati'}.`)
  }

  const authorize = async () => {
    try {
      const response = await api('/api/auth/verify', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ pin }),
      })
      if (!response.ok) throw new Error('PIN non valido.')
      setToken((await response.json()).token)
      setNotice('Dispositivo autorizzato.')
    } catch (error) {
      setNotice(error.message || 'Impossibile verificare il PIN.')
    }
  }

  const send = async () => {
    if (!files.length) {
      setNotice('Seleziona almeno un file o una cartella.')
      return
    }
    let socket
    let transferId
    try {
      setNotice('Preparazione del trasferimento…')
      const createdResponse = await api('/api/transfers', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...(token && { 'X-LANDrop-Token': token }),
        },
        body: JSON.stringify({ total_bytes: total, total_files: files.length }),
      })
      if (!createdResponse.ok) {
        const error = await createdResponse.json().catch(() => ({}))
        throw new Error(error.detail || 'Impossibile avviare il trasferimento.')
      }
      const created = await createdResponse.json()
      transferId = created.id
      setTransfer(created)
      socket = new WebSocket(`${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}/api/ws/${created.id}${token ? `?token=${encodeURIComponent(token)}` : ''}`)
      socket.onmessage = (event) => setTransfer(JSON.parse(event.data))

      for (const item of files) {
        const body = new FormData()
        body.append('upload', item.file, item.file.name)
        body.append('relative_path', item.path)
        body.append('mode', 'rename')
        const response = await api(`/api/transfers/${created.id}/upload`, {
          method: 'POST',
          headers: token ? { 'X-LANDrop-Token': token } : {},
          body,
        })
        if (!response.ok) {
          const error = await response.json().catch(() => ({}))
          throw new Error(error.detail || `Errore durante l'invio di ${item.path}`)
        }
      }

      const completedResponse = await api(`/api/transfers/${created.id}/complete?verified=true`, { method: 'POST' })
      if (!completedResponse.ok) throw new Error('Il server non ha confermato il trasferimento.')
      setTransfer(await completedResponse.json())
      setFiles([])
      setNotice('Trasferimento completato correttamente.')
      refresh()
    } catch (error) {
      setNotice(error.message || 'Trasferimento non riuscito. Riprova.')
      if (transferId) api(`/api/transfers/${transferId}`, { method: 'DELETE' }).catch(() => {})
    } finally {
      socket?.close()
    }
  }

  const cancel = async () => {
    if (!transfer) return
    const response = await api(`/api/transfers/${transfer.id}`, { method: 'DELETE' })
    if (response.ok) setTransfer(await response.json())
  }

  const chooseDestination = async () => {
    if (status?.directory_browser_enabled) {
      setDirectoryPicker('destination')
      return
    }
    const response = await api('/api/config/destination/choose', { method: 'POST' })
    if (response.ok) {
      setNotice('Cartella destinazione aggiornata.')
      refresh()
      return
    }
    const error = await response.json().catch(() => ({}))
    const fallback = window.prompt('Inserisci il percorso della cartella per i file ricevuti:', status?.destination || '')
    if (fallback !== null && fallback.trim()) {
      const directResponse = await api('/api/config/destination', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ path: fallback.trim() }),
      })
      if (directResponse.ok) {
        setNotice('Cartella destinazione aggiornata.')
        refresh()
        return
      }
      const directError = await directResponse.json().catch(() => ({}))
      setNotice(directError.detail || 'Impossibile aggiornare la cartella.')
    } else if (error.detail) {
      setNotice(error.detail)
    }
  }

  const chooseDownloadDirectory = async () => {
    if (status?.directory_browser_enabled) {
      setDirectoryPicker('download_directory')
      return
    }
    const response = await api('/api/config/download-directory/choose', { method: 'POST' })
    if (response.ok) {
      setNotice('Cartella dei download aggiornata.')
      refresh()
      return
    }
    const error = await response.json().catch(() => ({}))
    const fallback = window.prompt('Inserisci il percorso della cartella per i file condivisi:', status?.download_directory || '')
    if (fallback !== null && fallback.trim()) {
      const directResponse = await api('/api/config/download-directory', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ path: fallback.trim() }),
      })
      if (directResponse.ok) {
        setNotice('Cartella dei download aggiornata.')
        refresh()
        return
      }
      const directError = await directResponse.json().catch(() => ({}))
      setNotice(directError.detail || 'Impossibile aggiornare la cartella dei download.')
    } else if (error.detail) {
      setNotice(error.detail)
    }
  }

  const selectConfiguredDirectory = async (path) => {
    const isDestination = directoryPicker === 'destination'
    const endpoint = isDestination ? '/api/config/destination' : '/api/config/download-directory'
    const response = await api(endpoint, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ path }),
    })
    if (!response.ok) {
      const error = await response.json().catch(() => ({}))
      throw new Error(error.detail || 'Impossibile aggiornare la cartella.')
    }
    setDirectoryPicker(null)
    setNotice(isDestination ? 'Cartella dei file ricevuti aggiornata.' : 'Cartella dei file disponibili aggiornata.')
    refresh()
  }

  const savePin = async (newPin) => {
    const response = await api('/api/config/pin', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ pin: newPin }),
    })
    if (response.ok) {
      setToken('')
      setNotice(newPin ? 'PIN client aggiornato.' : 'Protezione PIN disattivata.')
      refresh()
      return true
    }
    const error = await response.json().catch(() => ({}))
    const detail = Array.isArray(error.detail) ? error.detail[0]?.msg : error.detail
    setNotice(detail || 'Impossibile aggiornare il PIN.')
    return false
  }

  const [viewMode, setViewMode] = useState(initialViewMode)
  const isServer = status?.device_role === 'server'
  const showServerPage = isServer && viewMode !== 'client'

  const shellProps = {
    status,
    theme,
    setTheme,
    isServer,
    viewMode,
    setViewMode,
  }

  if (!status) {
    return <Shell {...shellProps}><main className="loading-view"><div className="card"><h2>Connessione al server…</h2><p>{notice || 'Rilevamento del dispositivo in corso.'}</p><button onClick={refresh}>Riprova</button></div></main></Shell>
  }

  const isLocked = Boolean(status?.pin_required && !status?.authorized && !token)

  if (isLocked) {
    return <Shell {...shellProps}><AuthPage pin={pin} setPin={setPin} authorize={authorize} notice={notice} /></Shell>
  }

  if (showServerPage) {
    return <Shell {...shellProps}>
      <ServerPage status={status} notice={notice} chooseDestination={chooseDestination} chooseDownloadDirectory={chooseDownloadDirectory} savePin={savePin} refresh={refresh} />
      {directoryPicker && <DirectoryPicker mode={directoryPicker} onClose={() => setDirectoryPicker(null)} onSelect={selectConfiguredDirectory} />}
    </Shell>
  }

  return <Shell {...shellProps}><ClientPage
    status={status}
    files={files}
    setFiles={setFiles}
    total={total}
    transfer={transfer}
    pin={pin}
    setPin={setPin}
    token={token}
    notice={notice}
    fileInput={fileInput}
    folderInput={folderInput}
    addFiles={addFiles}
    authorize={authorize}
    send={send}
    cancel={cancel}
  /></Shell>
}

function AuthPage({ pin, setPin, authorize, notice }) {
  return <main className="client-main">
    <section className="client-hero">
      <label>ACCESSO PROTETTO</label>
      <h1>Inserisci PIN o Password<br /><em>per accedere a LANDrop Pro.</em></h1>
      <p>Questo server è protetto da un codice di sicurezza.</p>
    </section>
    {notice && <div className="notice">{notice}</div>}
    <section className="card client-pin">
      <div>
        <h2>Autenticazione richiesta</h2>
        <p>Inserisci il PIN o la password impostata sul server per sbloccare la gestione e il trasferimento dei file.</p>
      </div>
      <input
        value={pin}
        onChange={(event) => setPin(event.target.value)}
        onKeyDown={(event) => { if (event.key === 'Enter') authorize() }}
        type="password"
        placeholder="PIN o Password"
        autoFocus
      />
      <button onClick={authorize}>Sblocca e Accedi</button>
    </section>
  </main>
}

function Shell({ status, theme, setTheme, isServer, viewMode, setViewMode, children }) {
  const roleText = status?.device_role === 'server' ? 'Server attivo' : status ? 'Collegato al server' : 'Connessione in attesa'
  return <div className="shell">
    <header>
      <div className="logo"><span><img src="/icon-192.png" alt="" /></span> LANDrop <b>Pro</b></div>
      <div className="header-right">
        {isServer && status?.authorized && (
          <div className="view-switch" style={{ display: 'flex', gap: '6px', marginRight: '8px' }}>
            <button
              style={{ padding: '4px 9px', fontSize: '11px', borderRadius: '6px', fontWeight: viewMode !== 'client' ? 'bold' : 'normal', background: viewMode !== 'client' ? 'var(--primary)' : 'transparent', color: viewMode !== 'client' ? '#fff' : 'inherit', border: '1px solid var(--border)' }}
              onClick={() => setViewMode('server')}
            >
              🖥️ Server
            </button>
            <button
              style={{ padding: '4px 9px', fontSize: '11px', borderRadius: '6px', fontWeight: viewMode === 'client' ? 'bold' : 'normal', background: viewMode === 'client' ? 'var(--primary)' : 'transparent', color: viewMode === 'client' ? '#fff' : 'inherit', border: '1px solid var(--border)' }}
              onClick={() => setViewMode('client')}
            >
              📤 Invia File
            </button>
          </div>
        )}
        <span className="online"><i />{roleText}</span>
        <button className="theme" aria-label="Cambia tema" onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}>◐</button>
      </div>
    </header>
    {children}
    <footer className="bottom"><span className="copyright-link">LANDrop Pro · Copyright 2026 Alex Lignola</span><span>Windows · Linux · Android · iOS</span></footer>
  </div>
}

function ServerPage({ status, notice, chooseDestination, chooseDownloadDirectory, savePin, refresh }) {
  const url = status.public_url || status.addresses?.[0]?.url
  const [pinDraft, setPinDraft] = useState('')
  return <main className="server-main">
    <section className="hero server-hero">
      <div><label>PC SERVER</label><h1>Ricevi i file.<br /><em>In modo semplice.</em></h1><p>Questo dispositivo è pronto a ricevere contenuti dagli altri dispositivi della rete.</p></div>
      <div className="address"><label>INDIRIZZO DA CONDIVIDERE</label><strong>{url || 'Rete non rilevata'}</strong><small>Apri questo indirizzo sul dispositivo client</small><button onClick={() => copyText(url)}>Copia indirizzo</button></div>
    </section>
    {notice && <div className="notice">{notice}</div>}
    <div className="server-view">
      <section className="card">
        <label>IMPOSTAZIONI SERVER</label><h2>Cartelle, sicurezza e rete</h2><p>Configura i file ricevuti, quelli disponibili per i client e l'accesso protetto.</p>
        <div className="stats"><div>PORTA <b>{status.public_port || status.port}</b></div><div>SPAZIO LIBERO <b>{formatBytes(status.free_space)}</b></div><div>INTERFACCE <b>{status.addresses?.length || 0}</b></div></div>
        <div className="destination">⇩ <span><label>FILE RICEVUTI DAI CLIENT</label><b>{status.destination}</b></span><button onClick={chooseDestination}>Scegli cartella</button></div>
        <div className="destination shared-destination">⇧ <span><label>FILE DISPONIBILI PER I CLIENT</label><b>{status.download_directory}</b></span><button onClick={chooseDownloadDirectory}>Scegli cartella</button></div>
        <div className="pin-setting"><span><label>PIN / PASSWORD SERVER</label><small>{status.pin_required ? 'Protezione attiva · inserisci un nuovo valore per cambiarlo' : 'Imposta almeno 4 caratteri o cifre'}</small></span><input type="password" maxLength="64" value={pinDraft} onChange={(event) => setPinDraft(event.target.value)} placeholder={status.pin_required ? 'Nuovo PIN / Password' : 'Nuovo PIN / Password'} /><button onClick={async () => { if (await savePin(pinDraft)) setPinDraft('') }}>{status.pin_required ? 'Aggiorna' : 'Attiva'}</button>{status.pin_required && <button className="pin-disable" onClick={() => savePin('')}>Disattiva</button>}</div>
        <h3>Indirizzi disponibili</h3>
        {status.addresses?.map((item) => <div className="interface" key={item.ip}>● <b>{item.interface}</b><code>{item.url}</code><button onClick={() => copyText(item.url)}>Copia</button></div>)}
      </section>
      <aside className="server-side">
        <div className="card qr"><h3>Collegamento client <span>QR</span></h3><QRCode url={url} /></div>
        <div className="card server-info"><label>STATO</label><h2>● Server pronto</h2><p>Scansiona il QR Code dal telefono. Dopo il PIN, i client potranno inviare e ricevere i file condivisi.</p><button onClick={refresh}>Aggiorna stato</button></div>
      </aside>
    </div>
  </main>
}

function ClientPage({ status, files, setFiles, total, transfer, pin, setPin, token, notice, fileInput, folderInput, addFiles, authorize, send, cancel }) {
  const [browserOpen, setBrowserOpen] = useState(false)
  const locked = status.pin_required && !status.authorized && !token
  return <main className="client-main">
    <section className="client-hero"><label>DISPOSITIVO CLIENT</label><h1>Scambia con il PC.<br /><em>Senza cloud.</em></h1><p>Invia i tuoi contenuti o scarica i file messi a disposizione dal server.</p></section>
    {notice && <div className="notice">{notice}</div>}
    {locked && <section className="card client-pin"><div><h2>Pagina protetta</h2><p>Inserisci il PIN impostato sul PC server per accedere a invio e download.</p></div><input value={pin} onChange={(event) => setPin(event.target.value)} onKeyDown={(event) => { if (event.key === 'Enter') authorize() }} type="password" inputMode="numeric" placeholder="PIN del server" /><button onClick={authorize}>Accedi</button></section>}
    {!locked && <section className="card transfer-card client-transfer">
      <div className="card-title"><div><h2>Cosa vuoi inviare?</h2><p>I file saranno salvati nella cartella configurata sul PC.</p></div><span className="secure">✓ SOLO RETE LOCALE</span></div>
      <div className="pickers">
        <button type="button" onClick={() => fileInput.current?.click()}><b>＋</b><strong>Scegli file</strong><small>Uno o più file</small></button>
        <button type="button" onClick={() => folderInput.current?.click()}><b>□</b><strong>Scegli cartella</strong><small>Quando supportato dal browser</small></button>
        <input ref={fileInput} type="file" multiple hidden onChange={(event) => { addFiles(event.target.files); event.target.value = '' }} />
        <input ref={folderInput} type="file" webkitdirectory="" multiple hidden onChange={(event) => { addFiles(event.target.files); event.target.value = '' }} />
      </div>
      <div className="drop" onDragOver={(event) => event.preventDefault()} onDrop={(event) => { event.preventDefault(); addFiles(event.dataTransfer.files) }}>⇧ <b>Trascina qui i tuoi file</b><small>Disponibile sui browser desktop</small></div>
      {files.length > 0 && <div className="queue"><div><b>File pronti <span>{files.length}</span></b><button onClick={() => setFiles([])}>Svuota</button></div><div className="queue-items">{files.map((item) => <p key={item.id}>◈ <span>{item.path}<small>{formatBytes(item.file.size)}</small></span><button onClick={() => setFiles(files.filter((file) => file.id !== item.id))}>×</button></p>)}</div><footer>Dimensione totale <b>{formatBytes(total)}</b></footer></div>}
      <div className="transfer-actions"><button className="send" disabled={transfer?.status === 'transferring'} onClick={send}><b>↥</b><strong>INVIA FILE</strong><small>{files.length ? `${files.length} elementi · ${formatBytes(total)}` : 'Seleziona i contenuti'}</small></button><button className="send receive" type="button" onClick={() => setBrowserOpen(true)}><b>⇩</b><strong>RICEVI FILE</strong><small>Sfoglia il server</small></button></div>
      {transfer && <Progress transfer={transfer} cancel={cancel} />}
    </section>}
    {browserOpen && <FileBrowser token={token} onClose={() => setBrowserOpen(false)} />}
  </main>
}

function DirectoryPicker({ mode, onClose, onSelect }) {
  const [path, setPath] = useState('')
  const [data, setData] = useState({ entries: [], absolute_path: '' })
  const [newName, setNewName] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const title = mode === 'destination' ? 'File ricevuti dai client' : 'File disponibili per i client'

  const load = async (nextPath = path) => {
    setLoading(true)
    setError('')
    try {
      const response = await api(`/api/config/directories?path=${encodeURIComponent(nextPath)}`)
      const body = await response.json().catch(() => ({}))
      if (!response.ok) throw new Error(body.detail || 'Impossibile leggere le cartelle.')
      setPath(body.path || '')
      setData(body)
    } catch (reason) {
      setError(reason.message || 'Impossibile leggere le cartelle.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load('') }, [])

  const createDirectory = async () => {
    const name = newName.trim()
    if (!name) return
    setError('')
    const response = await api('/api/config/directories', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ path, name }),
    })
    const body = await response.json().catch(() => ({}))
    if (!response.ok) {
      setError(body.detail || 'Impossibile creare la cartella.')
      return
    }
    setNewName('')
    await load(path)
  }

  const confirmSelection = async () => {
    if (!data.absolute_path) return
    setLoading(true)
    setError('')
    try {
      await onSelect(data.absolute_path)
    } catch (reason) {
      setError(reason.message || 'Impossibile selezionare la cartella.')
      setLoading(false)
    }
  }

  const parts = path ? path.split('/') : []
  return <div className="file-browser-backdrop" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose() }}>
    <section className="file-browser directory-picker card" role="dialog" aria-modal="true" aria-label={`Selezione cartella: ${title}`}>
      <header><div><label>CARTELLE DEL SERVER ZIMAOS</label><h2>{title}</h2></div><button aria-label="Chiudi" onClick={onClose}>×</button></header>
      <nav className="breadcrumbs"><button onClick={() => load('')}>downloads</button>{parts.map((part, index) => <React.Fragment key={`${part}-${index}`}><span>›</span><button onClick={() => load(parts.slice(0, index + 1).join('/'))}>{part}</button></React.Fragment>)}</nav>
      <div className="browser-list">
        {loading && <p className="browser-empty">Caricamento…</p>}
        {!loading && error && <p className="browser-error">{error}</p>}
        {!loading && !error && !data.entries?.length && <p className="browser-empty">Nessuna sottocartella presente.</p>}
        {!loading && !error && data.entries?.map((entry) => <div className="browser-entry directory-entry" key={entry.path}><button className="entry-open" onClick={() => load(entry.path)}><b>▰</b><span><strong>{entry.name}</strong><small>Apri cartella</small></span></button></div>)}
      </div>
      <div className="directory-create"><input value={newName} maxLength="128" placeholder="Nome nuova sottocartella" onChange={(event) => setNewName(event.target.value)} onKeyDown={(event) => { if (event.key === 'Enter') createDirectory() }} /><button disabled={loading || !newName.trim()} onClick={createDirectory}>Crea cartella</button></div>
      <footer><span>Cartella selezionata: <b>{data.absolute_path || '—'}</b></span><div><button className="picker-cancel" onClick={onClose}>Annulla</button><button disabled={loading || !data.absolute_path} onClick={confirmSelection}>Usa questa cartella</button></div></footer>
    </section>
  </div>
}

function FileBrowser({ token, onClose }) {
  const [path, setPath] = useState('')
  const [entries, setEntries] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    setLoading(true)
    setError('')
    api(`/api/files?path=${encodeURIComponent(path)}`, { headers: token ? { 'X-LANDrop-Token': token } : {} })
      .then(async (response) => {
        if (!response.ok) {
          const detail = await response.json().catch(() => ({}))
          throw new Error(detail.detail || 'Impossibile leggere la cartella condivisa.')
        }
        return response.json()
      })
      .then((data) => { if (active) setEntries(data.entries || []) })
      .catch((reason) => { if (active) setError(reason.message) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [path, token])

  const parts = path ? path.split('/') : []
  const downloadUrl = (entry) => `/api/files/download?path=${encodeURIComponent(entry.path)}`
  return <div className="file-browser-backdrop" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose() }}>
    <section className="file-browser card" role="dialog" aria-modal="true" aria-label="File disponibili sul server">
      <header><div><label>FILE DISPONIBILI SUL SERVER</label><h2>Ricevi file e cartelle</h2></div><button aria-label="Chiudi" onClick={onClose}>×</button></header>
      <nav className="breadcrumbs"><button onClick={() => setPath('')}>Home</button>{parts.map((part, index) => <React.Fragment key={`${part}-${index}`}><span>›</span><button onClick={() => setPath(parts.slice(0, index + 1).join('/'))}>{part}</button></React.Fragment>)}</nav>
      <div className="browser-list">
        {loading && <p className="browser-empty">Caricamento…</p>}
        {!loading && error && <p className="browser-error">{error}</p>}
        {!loading && !error && !entries.length && <p className="browser-empty">Questa cartella è vuota.</p>}
        {!loading && !error && entries.map((entry) => <div className="browser-entry" key={entry.path}><button className="entry-open" onClick={() => entry.is_directory && setPath(entry.path)} disabled={!entry.is_directory}><b>{entry.is_directory ? '▰' : '◈'}</b><span><strong>{entry.name}</strong><small>{entry.is_directory ? 'Cartella' : formatBytes(entry.size)}</small></span></button><a href={downloadUrl(entry)} title={entry.is_directory ? 'Scarica cartella come ZIP' : 'Scarica file'}>⇩ <span>{entry.is_directory ? 'ZIP' : 'Scarica'}</span></a></div>)}
      </div>
      <footer><span>Le cartelle vengono scaricate in formato ZIP.</span><button onClick={onClose}>Chiudi</button></footer>
    </section>
  </div>
}

function QRCode({ url }) {
  const [image, setImage] = useState(null)
  useEffect(() => {
    if (!url) return
    api(`/api/qr?url=${encodeURIComponent(url)}`).then((response) => response.json()).then((data) => setImage(data.data_url)).catch(() => setImage(null))
  }, [url])
  return <div className="qr-code">{image ? <img src={image} alt="QR Code" /> : <span>QR</span>}<small>Scansiona con la fotocamera<br />del dispositivo client</small></div>
}

function Progress({ transfer, cancel }) {
  const percent = transfer.total_bytes ? Math.round(transfer.transferred_bytes / transfer.total_bytes * 100) : 0
  return <div className="progress"><div><label>{transfer.status === 'completed' ? 'TRASFERIMENTO COMPLETATO' : 'TRASFERIMENTO IN CORSO'}</label><b>{transfer.current_file || (transfer.status === 'completed' ? 'Tutto inviato correttamente' : 'Preparazione…')}</b><strong>{percent}%</strong></div><progress value={percent} max="100" /><small>{formatBytes(transfer.transferred_bytes)} di {formatBytes(transfer.total_bytes)} · {formatBytes(transfer.speed_bps)}/s · {transfer.completed_files}/{transfer.total_files} file {transfer.status === 'transferring' && <button onClick={cancel}>Annulla</button>}</small></div>
}

export { ClientPage, DirectoryPicker, ServerPage, initialViewMode }

if (typeof document !== 'undefined') {
  createRoot(document.getElementById('root')).render(<App />)
}
