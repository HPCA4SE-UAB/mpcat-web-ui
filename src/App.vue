<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

const exampleConfig = {
  memory: { counter: 0 },
  processors: [
    {
      name: 'P0',
      program: 'LOAD R0, counter\nADD R0, R0, 1\nSTORE counter, R0\nHALT',
    },
    {
      name: 'P1',
      program: 'LOAD R0, counter\nADD R0, R0, 2\nSTORE counter, R0\nHALT',
    },
  ],
}

const configText = ref(JSON.stringify(exampleConfig, null, 2))
const state = ref(null)
const status = ref('Cargando Pyodide…')
const errorMessage = ref('')
const busy = ref(false)
const worker = ref(null)
let nextRequestId = 0
const finished = computed(() => state.value?.finished ?? false)

function request(action, payload = {}) {
  return new Promise((resolve, reject) => {
    if (!worker.value) {
      reject(new Error('El motor de simulacion no esta disponible.'))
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

async function createMachine() {
  errorMessage.value = ''
  state.value = null
  busy.value = true
  status.value = 'Validando configuracion…'
  try {
    const config = JSON.parse(configText.value)
    const result = await request('create', { config })
    state.value = result.state
    status.value = 'Sistema listo'
  } catch (error) {
    errorMessage.value = error.message
    status.value = 'No se pudo cargar la configuracion'
  } finally {
    busy.value = false
  }
}

async function step(processorIndex) {
  errorMessage.value = ''
  busy.value = true
  try {
    const result = await request('step', { processorIndex })
    state.value = result.state
    status.value = state.value.finished ? 'Todos los procesadores han terminado' : 'Paso ejecutado'
  } catch (error) {
    errorMessage.value = error.message
  } finally {
    busy.value = false
  }
}

onMounted(() => {
  worker.value = new Worker(`${import.meta.env.BASE_URL}worker.js`)
  worker.value.addEventListener('message', async (event) => {
    if (event.data.type === 'ready') {
      status.value = 'Motor listo'
      await createMachine()
    } else if (event.data.type === 'fatal') {
      status.value = 'Error al iniciar el motor'
      errorMessage.value = event.data.message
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
          Define un sistema, elige que procesador avanza y observa como cambia el estado compartido.
        </p>
      </div>
      <div class="status" role="status">
        <span class="status-dot" :class="{ ready: state && !busy }"></span>
        {{ status }}
      </div>
    </header>

    <section class="layout">
      <aside class="panel config-panel">
        <div class="panel-heading">
          <div>
            <p class="eyebrow">Entrada</p>
            <h2>Configuracion del sistema</h2>
          </div>
        </div>
        <p class="help">
          Edita el JSON para definir la memoria inicial y el programa de cada procesador.
          Usa <code>LOAD</code>, <code>STORE</code>, <code>ADD</code>, <code>SUB</code> y <code>HALT</code>.
        </p>
        <label class="sr-only" for="machine-config">Configuracion en formato JSON</label>
        <textarea id="machine-config" v-model="configText" spellcheck="false" :disabled="busy"></textarea>
        <button class="primary-button" :disabled="busy" @click="createMachine">
          {{ state ? 'Aplicar / reiniciar' : 'Cargar sistema' }}
        </button>
        <p v-if="errorMessage" class="error-message" role="alert">{{ errorMessage }}</p>
      </aside>

      <section class="workspace" aria-label="Estado de la simulacion">
        <div class="panel memory-panel">
          <div class="panel-heading">
            <div>
              <p class="eyebrow">Estado global</p>
              <h2>Memoria compartida</h2>
            </div>
            <span v-if="state" class="step-count">{{ state.steps }} pasos</span>
          </div>
          <div v-if="state && Object.keys(state.memory).length" class="memory-grid">
            <div v-for="(value, address) in state.memory" :key="address" class="memory-cell">
              <span>{{ address }}</span>
              <strong>{{ value }}</strong>
            </div>
          </div>
          <p v-else-if="state" class="muted">Memoria sin celdas inicializadas.</p>
          <p v-else class="muted">Carga una configuracion para iniciar.</p>
        </div>

        <div class="processors-grid">
          <article v-for="(processor, index) in state?.processors ?? []" :key="processor.name" class="panel processor-panel">
            <div class="processor-heading">
              <div>
                <p class="eyebrow">Procesador {{ index }}</p>
                <h2>{{ processor.name }}</h2>
              </div>
              <span class="processor-state" :class="{ halted: processor.halted }">
                {{ processor.halted ? 'Finalizado' : 'Activo' }}
              </span>
            </div>
            <div class="next-instruction">
              <span>PC {{ processor.pc }}</span>
              <code>{{ processor.nextInstruction || '—' }}</code>
            </div>
            <div class="registers">
              <div v-for="(value, register) in processor.registers" :key="register" class="register-cell">
                <span>{{ register }}</span>
                <strong>{{ value }}</strong>
              </div>
            </div>
            <button
              class="step-button"
              :disabled="busy || processor.halted || finished"
              @click="step(index)"
            >
              Ejecutar siguiente instruccion
            </button>
          </article>
        </div>

        <div v-if="state" class="model-note">
          <strong>Modelo simplificado:</strong> cada paso ejecuta una instruccion completa del procesador elegido.
          Todos acceden directamente a la misma memoria; no se simulan caches ni ejecucion simultanea.
        </div>
      </section>
    </section>
  </main>
</template>
