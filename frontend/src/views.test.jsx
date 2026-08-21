import React from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import { ClientPage, DirectoryPicker, ServerPage, initialViewMode } from './main'

const status = {
  port: 8765,
  free_space: 1024,
  destination: 'C:/LANDrop',
  addresses: [{ interface: 'Wi-Fi', ip: '192.168.1.10', url: 'http://192.168.1.10:8765' }],
  pin_required: false,
  authorized: true,
  download_directory: 'C:/LANDrop Shared',
  public_url: 'http://192.168.1.10:8766',
  public_port: 8766,
}

describe('viste per ruolo dispositivo', () => {
  it('apre direttamente la vista client sui dispositivi mobili', () => {
    expect(initialViewMode('', 'Mozilla/5.0 (Linux; Android 15; Mobile)', false)).toBe('client')
    expect(initialViewMode('', 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0)', false)).toBe('client')
    expect(initialViewMode('', 'Mozilla/5.0 (X11; Linux x86_64)', true)).toBe('client')
  })

  it('mantiene la dashboard sui PC e rispetta la vista richiesta nel collegamento', () => {
    expect(initialViewMode('', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)', false)).toBe('auto')
    expect(initialViewMode('?view=server', 'Mozilla/5.0 (iPhone)', true)).toBe('server')
    expect(initialViewMode('?view=client', 'Mozilla/5.0 (Windows NT 10.0)', false)).toBe('client')
  })

  it('mostra al client soltanto i controlli di invio', () => {
    const html = renderToStaticMarkup(<ClientPage
      status={status}
      files={[]}
      setFiles={() => {}}
      total={0}
      transfer={null}
      pin=""
      setPin={() => {}}
      token=""
      notice=""
      fileInput={{ current: null }}
      folderInput={{ current: null }}
      addFiles={() => {}}
      authorize={() => {}}
      send={() => {}}
      cancel={() => {}}
    />)
    expect(html).toContain('Scegli file')
    expect(html).toContain('INVIA FILE')
    expect(html).toContain('RICEVI FILE')
    expect(html).not.toContain('IMPOSTAZIONI SERVER')
    expect(html).not.toContain('Scegli cartella destinazione')
  })

  it('mostra sul PC solo dashboard e impostazioni', () => {
    const html = renderToStaticMarkup(<ServerPage status={status} notice="" chooseDestination={() => {}} chooseDownloadDirectory={() => {}} savePin={() => true} refresh={() => {}} />)
    expect(html).toContain('IMPOSTAZIONI SERVER')
    expect(html).toContain('Scegli cartella')
    expect(html).toContain('FILE DISPONIBILI PER I CLIENT')
    expect(html).toContain('PIN / PASSWORD SERVER')
    expect(html).toContain('http://192.168.1.10:8766')
    expect(html).not.toContain('INVIA FILE')
    expect(html).not.toContain('Cosa vuoi inviare?')
  })

  it('nasconde invio e download finché il PIN non è verificato', () => {
    const html = renderToStaticMarkup(<ClientPage
      status={{ ...status, pin_required: true, authorized: false }}
      files={[]}
      setFiles={() => {}}
      total={0}
      transfer={null}
      pin=""
      setPin={() => {}}
      token=""
      notice=""
      fileInput={{ current: null }}
      folderInput={{ current: null }}
      addFiles={() => {}}
      authorize={() => {}}
      send={() => {}}
      cancel={() => {}}
    />)
    expect(html).toContain('Pagina protetta')
    expect(html).not.toContain('INVIA FILE')
    expect(html).not.toContain('RICEVI FILE')
  })

  it('mostra il selettore confinato delle cartelle Docker', () => {
    const html = renderToStaticMarkup(<DirectoryPicker mode="destination" onClose={() => {}} onSelect={() => {}} />)
    expect(html).toContain('CARTELLE DEL SERVER ZIMAOS')
    expect(html).toContain('Crea cartella')
    expect(html).toContain('Usa questa cartella')
  })
})
