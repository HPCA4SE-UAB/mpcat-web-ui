importScripts('https://cdn.jsdelivr.net/pyodide/v0.27.7/full/pyodide.js')

let pyodide

async function initialize() {
  if (pyodide) return
  pyodide = await loadPyodide()
  const sourceUrl = new URL('python/machine.py', self.location.href)
  const response = await fetch(sourceUrl)
  if (!response.ok) throw new Error(`No se pudo cargar el simulador Python (HTTP ${response.status}).`)
  const source = await response.text()
  pyodide.FS.writeFile('/home/pyodide/machine.py', new TextEncoder().encode(source))
  await pyodide.runPythonAsync("import sys\nsys.path.insert(0, '/home/pyodide')\nfrom machine import Machine")
}

function parseState(result) {
  return JSON.parse(String(result))
}

self.onmessage = async ({ data }) => {
  try {
    if (data.action === 'initialize') {
      await initialize()
      self.postMessage({ id: data.id, type: 'ready' })
      return
    }

    if (!pyodide) throw new Error('El motor Python aun no esta inicializado.')

    if (data.action === 'create') {
      pyodide.globals.set('_config_json', JSON.stringify(data.config))
      const state = await pyodide.runPythonAsync(
        'machine = Machine.from_json(_config_json)\nmachine.snapshot_json()',
      )
      self.postMessage({ id: data.id, type: 'state', state: parseState(state) })
      return
    }

    if (data.action === 'step') {
      pyodide.globals.set('_processor_index', data.processorIndex)
      const state = await pyodide.runPythonAsync(
        'machine.step(_processor_index)\nmachine.snapshot_json()',
      )
      self.postMessage({ id: data.id, type: 'state', state: parseState(state) })
      return
    }

    throw new Error(`Accion desconocida: ${data.action}`)
  } catch (error) {
    self.postMessage({
      id: data.id,
      type: data.action === 'initialize' ? 'fatal' : 'error',
      message: error.message || String(error),
    })
  }
}
