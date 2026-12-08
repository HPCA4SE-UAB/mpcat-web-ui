<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import ProgramEditor from './components/ProgramEditor.vue'

const exampleProgram = 'R0 = counter\nR0 = R0 + 1\ncounter = R0\nHALT'
const memoryRows = ref([{ id: 0, address: 'counter', value: 0 }])
const processorPrograms = ref([exampleProgram, 'R0 = counter\nR0 = R0 + 2\ncounter = R0\nHALT'])
const selectedProcessorIndex = ref(0)
const nextMemoryId = ref(1)
const helpDialog = ref(null)
const state = ref(null)
const status = ref('Cargando Pyodide…')
const validationError = ref(null)
const generalError = ref('')
const hasUnappliedChanges = ref(false)
const busy = ref(false)
const engineReady = ref(false)
const worker = ref(null)
let nextRequestId = 0

const finished = computed(() => state.value?.finished ?? false)
const selectedProcessor = computed(
  () => state.value?.processors[selectedProcessorIndex.value] ?? null,
)
const currentLine = computed(() => {
  if (hasUnappliedChanges.value) return 0
  return selectedProcessor.value?.nextLine ?? 0
})
const editorErrorLine = computed(() =>
  validationError.value?.processorIndex === selectedProcessorIndex.value
    ? validationError.value.line ?? 0
    : 0,
)

function request(action, payload = {}) {
  return new Promise((resolve, reject) => {
    if (!worker.value) {
      reject(new Error('El motor de simulación no está disponible.'))
      return
    }

    const id = ++nextRequestId
    const onMessage = (event) => {
      if (event.data.id !== id) return
      worker.value.removeEventListener('message', onMessage)
      if (event.data.type === 'error') reject(new Error(event.data.message))
      else resolve(event.data)
    }
    worker.value.addEventListener('message', onMessage)
    worker.value.postMessage({ id, action, ...payload })
  })
}

function buildConfig() {
  const memory = {}
  for (const row of memoryRows.value) {
    const address = row.address.trim()
    if (!/^[A-Za-z_][A-Za-z0-9_]*$/.test(address)) {
      throw new Error(`La dirección "${row.address}" no es válida. Usa letras, números y guion bajo.`)
    }
    if (Object.hasOwn(memory, address)) {
      throw new Error(`La dirección "${address}" está repetida.`)
    }
    const value = Number(row.value)
    if (row.value === '' || !Number.isSafeInteger(value)) {
      throw new Error(`El valor de "${address}" debe ser un entero seguro.`)
    }
    memory[address] = value
  }
  return {
    memory,
    processors: processorPrograms.value.map((program, index) => ({
      name: `P${index}`,
      program,
    })),
  }
}

function showError(message) {
  const match = message.match(/^P(\d+), linea (\d+):\s*(.*)$/i)
  if (match) {
    const processorIndex = Number(match[1])
    selectedProcessorIndex.value = processorIndex
    validationError.value = {
      processorIndex,
      line: Number(match[2]),
      message: match[3],
    }
    generalError.value = ''
    return
  }
  validationError.value = null
  generalError.value = message
}

async function createMachine() {
  validationError.value = null
  generalError.value = ''
  state.value = null
  hasUnappliedChanges.value = false
  busy.value = true
  status.value = 'Validando configuración…'
  try {
    const config = buildConfig()
    const result = await request('create', { config })
    state.value = result.state
    hasUnappliedChanges.value = false
    status.value = 'Sistema listo'
  } catch (error) {
    showError(error.message)
    status.value = 'No se pudo cargar la configuración'
  } finally {
    busy.value = false
  }
}

async function step(processorIndex) {
  if (hasUnappliedChanges.value) return
  selectedProcessorIndex.value = processorIndex
  validationError.value = null
  generalError.value = ''
  busy.value = true
  try {
    const result = await request('step', { processorIndex })
    state.value = result.state
    status.value = state.value.finished ? 'Todos los procesadores han terminado' : 'Paso ejecutado'
  } catch (error) {
    showError(error.message)
  } finally {
    busy.value = false
  }
}

function addMemoryCell() {
  const id = nextMemoryId.value++
  memoryRows.value.push({ id, address: `cell_${id}`, value: 0 })
}

function addProcessor() {
  if (processorPrograms.value.length >= 32) return
  processorPrograms.value.push('HALT')
  selectedProcessorIndex.value = processorPrograms.value.length - 1
}

function removeProcessor() {
  if (processorPrograms.value.length <= 1) return
  processorPrograms.value.pop()
  selectedProcessorIndex.value = Math.min(
    selectedProcessorIndex.value,
    processorPrograms.value.length - 1,
  )
}

function openHelp() {
  helpDialog.value?.showModal()
}

function closeHelp() {
  helpDialog.value?.close()
}

watch(
  [memoryRows, processorPrograms],
  () => {
    validationError.value = null
    generalError.value = ''
    if (state.value) hasUnappliedChanges.value = true
  },
  { deep: true },
)

onMounted(() => {
  worker.value = new Worker(`${import.meta.env.BASE_URL}worker.js`)
  worker.value.addEventListener('message', async (event) => {
    if (event.data.type === 'ready') {
      engineReady.value = true
      status.value = 'Motor listo'
      await createMachine()
    } else if (event.data.type === 'fatal') {
      status.value = 'Error al iniciar el motor'
      generalError.value = event.data.message
    }
  })
  worker.value.postMessage({ id: 0, action: 'initialize' })
})

onBeforeUnmount(() => worker.value?.terminate())
</script>

<template>
  <main class="page-shell">
    <header class="hero">
      <div>
        <p class="eyebrow">Laboratorio de arquitectura de computadores</p>
        <h1>MPCAT <span>Memoria compartida</span></h1>
        <p class="intro">
          Configura procesadores y memoria, y ejecuta sus programas paso a paso.
        </p>
      </div>
      <div class="status" role="status">
        <span class="status-dot" :class="{ ready: engineReady && !busy }"></span>
        {{ status }}
      </div>
    </header>

    <section class="layout">
      <aside class="panel config-panel" aria-label="Configuración del sistema">
        <div class="panel-heading">
          <div>
            <p class="eyebrow">Sistema</p>
            <h2>Configuración</h2>
          </div>
        </div>

        <div class="config-section">
          <div class="section-title">
            <h3>Procesadores</h3>
            <span class="count-badge">{{ processorPrograms.length }}</span>
          </div>
          <div class="count-controls">
            <button
              class="icon-button"
              type="button"
              aria-label="Quitar último procesador"
              :disabled="processorPrograms.length <= 1 || busy"
              @click="removeProcessor"
            >−</button>
            <span>{{ processorPrograms.length }} de 32</span>
            <button
              class="icon-button"
              type="button"
              aria-label="Añadir procesador"
              :disabled="processorPrograms.length >= 32 || busy"
              @click="addProcessor"
            >+</button>
          </div>
        </div>

        <div class="config-section memory-config">
          <div class="section-title">
            <h3>Memoria inicial</h3>
            <button class="text-button" type="button" :disabled="busy" @click="addMemoryCell">
              + Añadir celda
            </button>
          </div>
          <div v-if="memoryRows.length" class="memory-form">
            <div v-for="(row, index) in memoryRows" :key="row.id" class="memory-row">
              <label class="sr-only" :for="`memory-address-${row.id}`">Dirección {{ index + 1 }}</label>
              <input
                :id="`memory-address-${row.id}`"
                v-model="row.address"
                type="text"
                placeholder="nombre"
                :disabled="busy"
                aria-label="Dirección de memoria"
              />
              <label class="sr-only" :for="`memory-value-${row.id}`">Valor inicial {{ index + 1 }}</label>
              <input
                :id="`memory-value-${row.id}`"
                v-model.number="row.value"
                type="number"
                step="1"
                :disabled="busy"
                aria-label="Valor inicial"
              />
              <button
                class="remove-button"
                type="button"
                :aria-label="`Eliminar celda ${row.address || index + 1}`"
                :disabled="busy"
                @click="memoryRows.splice(index, 1)"
              >×</button>
            </div>
          </div>
          <p v-else class="muted small">No hay celdas compartidas inicializadas.</p>
          <p class="field-hint">Direcciones con nombre; valores enteros.</p>
        </div>

        <button
          class="primary-button"
          :disabled="busy || !engineReady"
          @click="createMachine"
        >
          {{ state ? 'Aplicar y reiniciar' : 'Crear sistema' }}
        </button>
        <p v-if="generalError" class="error-message" role="alert">{{ generalError }}</p>
      </aside>

      <section class="workspace" aria-label="Programa y estado de la simulación">
        <div class="panel editor-panel">
          <div class="editor-heading">
            <div>
              <p class="eyebrow">Programa</p>
              <h2>Programa</h2>
            </div>
            <div class="editor-actions">
              <button class="help-button" type="button" @click="openHelp">
                <span aria-hidden="true">?</span> Ayuda
              </button>
              <span v-if="selectedProcessor" class="processor-state" :class="{ halted: selectedProcessor.halted }">
                {{ selectedProcessor.halted ? 'Finalizado' : `PC ${selectedProcessor.pc} · línea ${selectedProcessor.nextLine}` }}
              </span>
            </div>
          </div>

          <dialog ref="helpDialog" class="help-dialog" aria-labelledby="help-title" @click.self="closeHelp">
            <div class="help-dialog-heading">
              <div>
                <p class="eyebrow">Referencia rápida</p>
                <h2 id="help-title">Instrucciones del programa</h2>
              </div>
              <button class="dialog-close" type="button" aria-label="Cerrar ayuda" @click="closeHelp">×</button>
            </div>
            <p class="help-intro">
              Cada línea es una asignación o una instrucción <code>HALT</code>.
              Los registros son privados de cada procesador; las celdas con nombre son memoria compartida.
            </p>
            <div class="help-examples">
              <div class="help-example">
                <code>R0 = counter</code>
                <p>Lee la celda <code>counter</code> de la memoria compartida y copia su valor a <code>R0</code>.</p>
              </div>
              <div class="help-example">
                <code>counter = R0</code>
                <p>Escribe el valor de <code>R0</code> en la celda compartida <code>counter</code>.</p>
              </div>
              <div class="help-example">
                <code>R0 = R1 + 3</code>
                <p>Suma registros y/o enteros. También puedes restar, por ejemplo <code>R0 = R0 - 1</code>.</p>
              </div>
              <div class="help-example">
                <code>R0 = 5</code>
                <p>Guarda un entero directamente en un registro.</p>
              </div>
              <div class="help-example">
                <code>HALT</code>
                <p>Finaliza este programa. Debe ser la última instrucción.</p>
              </div>
            </div>
            <p class="help-footnote">
              Hay 8 registros por procesador (<code>R0</code>–<code>R7</code>). Las direcciones de memoria
              deben existir en la configuración. Se permiten líneas vacías y comentarios que comienzan con <code>;</code>.
            </p>
          </dialog>

          <div class="processor-tabs" role="tablist" aria-label="Programa del procesador">
            <button
              v-for="(_, index) in processorPrograms"
              :key="index"
              class="processor-tab"
              :class="{ selected: selectedProcessorIndex === index }"
              type="button"
              role="tab"
              :aria-selected="selectedProcessorIndex === index"
              @click="selectedProcessorIndex = index"
            >P{{ index }}</button>
          </div>

          <ProgramEditor
            v-model="processorPrograms[selectedProcessorIndex]"
            :current-line="currentLine"
            :error-line="editorErrorLine"
            :disabled="busy"
          />

          <div class="editor-footer">
            <div class="instruction-help">
              <span><code>R0 = counter</code></span>
              <span><code>R0 = R0 + 1</code></span>
              <span><code>counter = R0</code></span>
            </div>
            <button
              class="step-button"
              :disabled="busy || !engineReady || !selectedProcessor || selectedProcessor.halted || finished || hasUnappliedChanges"
              @click="step(selectedProcessorIndex)"
            >
              Ejecutar paso de P{{ selectedProcessorIndex }}
            </button>
          </div>

          <p v-if="hasUnappliedChanges" class="dirty-message" role="status">
            Hay cambios sin aplicar. Aplica la configuración para reiniciar la simulación.
          </p>
          <p
            v-if="validationError && (validationError.processorIndex === null || validationError.processorIndex === selectedProcessorIndex)"
            class="error-message editor-error"
            role="alert"
          >
            Línea {{ validationError.line }}: {{ validationError.message }}
          </p>
        </div>

        <div v-if="state" class="state-grid">
          <div class="panel memory-panel">
            <div class="panel-heading">
              <div>
                <p class="eyebrow">Estado global</p>
                <h2>Memoria compartida</h2>
              </div>
              <span class="step-count">{{ state.steps }} pasos</span>
            </div>
            <div v-if="Object.keys(state.memory).length" class="memory-grid">
              <div v-for="(value, address) in state.memory" :key="address" class="memory-cell">
                <span>{{ address }}</span>
                <strong>{{ value }}</strong>
              </div>
            </div>
            <p v-else class="muted">Memoria sin celdas inicializadas.</p>
          </div>

          <div class="panel registers-panel">
            <div class="panel-heading">
              <div>
                <p class="eyebrow">Estado privado</p>
                <h2>Registros de P{{ selectedProcessorIndex }}</h2>
              </div>
              <span v-if="selectedProcessor" class="processor-state" :class="{ halted: selectedProcessor.halted }">
                {{ selectedProcessor.halted ? 'Finalizado' : 'Activo' }}
              </span>
            </div>
            <div v-if="selectedProcessor" class="registers">
              <div v-for="(value, register) in selectedProcessor.registers" :key="register" class="register-cell">
                <span>{{ register }}</span>
                <strong>{{ value }}</strong>
              </div>
            </div>
          </div>
        </div>

        <div v-if="state" class="model-note">
          <strong>Modelo simplificado:</strong> cada paso ejecuta una instrucción completa del procesador elegido.
          Todos acceden directamente a la misma memoria; no se simulan cachés ni ejecución simultánea.
        </div>
      </section>
    </section>
  </main>
</template>
