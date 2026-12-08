<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import {
  HighlightStyle,
  StreamLanguage,
  syntaxHighlighting,
} from '@codemirror/language'
import { history, historyKeymap, defaultKeymap } from '@codemirror/commands'
import { tags } from '@lezer/highlight'
import { Compartment, EditorState, StateEffect, StateField } from '@codemirror/state'
import {
  Decoration,
  EditorView,
  highlightActiveLine,
  highlightActiveLineGutter,
  keymap,
  lineNumbers,
} from '@codemirror/view'

const props = defineProps({
  modelValue: { type: String, required: true },
  currentLine: { type: Number, default: 0 },
  errorLine: { type: Number, default: 0 },
  disabled: { type: Boolean, default: false },
})

const emit = defineEmits(['update:modelValue'])
const host = ref(null)
const editable = new Compartment()
const setLineMarkers = StateEffect.define()
let view

const assemblyLanguage = StreamLanguage.define({
  token(stream) {
    if (stream.eatSpace()) return null
    if (stream.match(/;.*/)) return 'comment'
    if (stream.match(/-?\d+/)) return 'number'
    if (stream.match(/[A-Za-z_][A-Za-z0-9_]*/)) {
      const word = stream.current().toUpperCase()
      if (word === 'HALT') return 'keyword'
      if (/^R[0-7]$/.test(word)) return 'variableName'
      return 'propertyName'
    }
    if (stream.match(/[=+\-]/)) return 'operator'
    stream.next()
    return null
  },
})

const assemblyHighlightStyle = HighlightStyle.define([
  { tag: tags.keyword, color: '#61dfbd', fontWeight: '700' },
  { tag: tags.variableName, color: '#a8c8ff' },
  { tag: tags.propertyName, color: '#d3a6ff' },
  { tag: tags.number, color: '#f0d58b' },
  { tag: tags.comment, color: '#7f91a7', fontStyle: 'italic' },
  { tag: tags.operator, color: '#91a5bd' },
])

function decorationsFor(state, currentLine, errorLine) {
  const classes = new Map()
  if (currentLine > 0 && currentLine <= state.doc.lines) {
    classes.set(currentLine, ['cm-execution-line'])
  }
  if (errorLine > 0 && errorLine <= state.doc.lines) {
    const existing = classes.get(errorLine) ?? []
    classes.set(errorLine, [...existing, 'cm-error-line'])
  }
  return Decoration.set(
    [...classes].map(([lineNumber, names]) =>
      Decoration.line({ class: names.join(' ') }).range(state.doc.line(lineNumber).from),
    ),
    true,
  )
}

const lineMarkerField = StateField.define({
  create: (state) => decorationsFor(state, props.currentLine, props.errorLine),
  update(value, transaction) {
    for (const effect of transaction.effects) {
      if (effect.is(setLineMarkers)) {
        return decorationsFor(transaction.state, effect.value.currentLine, effect.value.errorLine)
      }
    }
    if (transaction.docChanged) {
      return decorationsFor(transaction.state, props.currentLine, props.errorLine)
    }
    return value
  },
  provide: (field) => EditorView.decorations.from(field),
})

onMounted(() => {
  view = new EditorView({
    state: EditorState.create({
      doc: props.modelValue,
      extensions: [
        lineNumbers(),
        highlightActiveLineGutter(),
        highlightActiveLine(),
        history(),
        keymap.of([...defaultKeymap, ...historyKeymap]),
        assemblyLanguage,
        syntaxHighlighting(assemblyHighlightStyle),
        lineMarkerField,
        editable.of(EditorView.editable.of(!props.disabled)),
        EditorView.updateListener.of((update) => {
          if (update.docChanged) emit('update:modelValue', update.state.doc.toString())
        }),
        EditorView.theme({
          '&': {
            backgroundColor: '#101a29',
            color: '#d8e5f3',
            fontSize: '0.83rem',
            minHeight: '280px',
          },
          '.cm-content': { fontFamily: 'var(--mono)', padding: '15px 0' },
          '.cm-line': { padding: '0 14px' },
          '.cm-gutters': {
            backgroundColor: '#101a29',
            borderRight: '1px solid #263951',
            color: '#71849c',
          },
          '.cm-lineNumbers .cm-gutterElement': { minWidth: '3em', padding: '0 10px 0 8px' },
          '.cm-activeLine': { backgroundColor: 'rgba(126, 158, 190, 0.08)' },
          '.cm-activeLineGutter': { backgroundColor: 'rgba(126, 158, 190, 0.1)', color: '#d8e5f3' },
          '.cm-execution-line': {
            backgroundColor: 'rgba(97, 223, 189, 0.14)',
            borderLeft: '2px solid #61dfbd',
          },
          '.cm-error-line': {
            backgroundColor: 'rgba(255, 104, 119, 0.13)',
            borderLeft: '2px solid #ff6877',
          },
          '.cm-propertyName': { color: '#d3a6ff' },
          '.cm-scroller': { overflow: 'auto', fontFamily: 'var(--mono)' },
        }),
      ],
    }),
    parent: host.value,
  })
})

watch(
  () => props.modelValue,
  (value) => {
    if (!view || value === view.state.doc.toString()) return
    view.dispatch({ changes: { from: 0, to: view.state.doc.length, insert: value } })
  },
)

watch(
  () => [props.currentLine, props.errorLine],
  ([currentLine, errorLine]) => {
    view?.dispatch({
      effects: setLineMarkers.of({ currentLine, errorLine }),
    })
  },
)

watch(
  () => props.disabled,
  (disabled) => {
    view?.dispatch({
      effects: editable.reconfigure(EditorView.editable.of(!disabled)),
    })
  },
)

onBeforeUnmount(() => view?.destroy())
</script>

<template>
  <div ref="host" class="program-editor" aria-label="Editor de programa ensamblador"></div>
</template>
