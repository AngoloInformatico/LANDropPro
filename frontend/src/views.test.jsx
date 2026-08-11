import React from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import { ClientPage, ServerPage } from './main'

const status = {
  port: 8765,
  free_space: 1024,
  destination: 'C:/LANDrop',
  addresses: [{ interface: 'Wi-Fi', ip: '192.168.1.10', url: 'http://192.168.1.10:8765' }],
  pin_required: false,
  authorized: true,
  download_directory: 'C:/LANDrop Shared',
}

describe('viste per ruolo dispositivo', () => {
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
    expect(html).toContain('PIN PAGINA CLIENT')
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
})
