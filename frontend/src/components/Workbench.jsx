import { python } from '@codemirror/lang-python'
import { HighlightStyle, syntaxHighlighting } from '@codemirror/language'
import { EditorView } from '@codemirror/view'
import { tags as t } from '@lezer/highlight'
import CodeMirror from '@uiw/react-codemirror'
import { useState } from 'react'

import { post } from '../api.js'

const theme = EditorView.theme({
  '&': { backgroundColor: 'var(--editor)', color: 'var(--ink)', fontSize: '15px', height: '100%' },
  '.cm-scroller': { fontFamily: 'var(--mono)', fontVariantLigatures: 'none', lineHeight: '1.6' },
  '.cm-content': { caretColor: 'var(--ink)', padding: '14px 0' },
  '.cm-cursor': { borderLeftColor: 'var(--ink)', borderLeftWidth: '2px' },
  '.cm-gutters': { backgroundColor: 'var(--editor)', color: 'var(--muted)', border: 'none' },
  '.cm-activeLine, .cm-activeLineGutter': { backgroundColor: 'var(--editor-line)' },
  '&.cm-focused > .cm-scroller > .cm-selectionLayer .cm-selectionBackground, .cm-selectionBackground': {
    backgroundColor: 'var(--editor-selection)',
  },
  '&.cm-focused': { outline: 'none' },
})
const highlight = HighlightStyle.define([
  { tag: [t.keyword, t.operatorKeyword, t.controlKeyword], color: 'var(--code-keyword)', fontWeight: '600' },
  { tag: [t.string, t.special(t.string)], color: 'var(--code-string)' },
  { tag: [t.number, t.bool, t.null], color: 'var(--code-number)' },
  { tag: [t.function(t.variableName), t.function(t.definition(t.variableName))], color: 'var(--code-call)' },
  { tag: t.comment, color: 'var(--muted)', fontStyle: 'italic' },
])

function Verdict({ result }) {
  if (!result) return <p className="muted">Здесь появится вывод программы.</p>
  const { kind, title, output, error } = result
  return (
    <>
      {title && <p className={`verdict ${kind}`}>{title}</p>}
      {output && <pre>{output}</pre>}
      {error && <pre className="bad">{error}</pre>}
      {kind === 'plain' && !output && !error && <p className="muted">Программа ничего не вывела.</p>}
    </>
  )
}
const extensions = [
  python(),
  theme,
  syntaxHighlighting(highlight),
  EditorView.contentAttributes.of({ 'aria-label': 'Код решения на Python' }),
]

/**
 * Редактор, запуск и проверка. Черновик хранится в браузере под ключом draftKey.
 * onSubmit(code) возвращает { kind: 'good' | 'bad', title, output, error }.
 */
export default function Workbench({ draftKey, onSubmit, footer }) {
  const [code, setCode] = useState(() => localStorage.getItem(draftKey) ?? '')
  const [busy, setBusy] = useState(null)
  const [result, setResult] = useState(null)

  const change = (value) => {
    setCode(value)
    localStorage.setItem(draftKey, value)
  }

  const perform = async (kind, task) => {
    if (busy || !code.trim()) return
    setBusy(kind)
    try {
      setResult(await task())
    } catch (error) {
      setResult({ kind: 'bad', title: error.message })
    } finally {
      setBusy(null)
    }
  }
  const run = () =>
    perform('run', async () => {
      const { output, error } = await post('/games/run', { code })
      return { kind: 'plain', output, error }
    })
  const submit = () => perform('submit', () => onSubmit(code))

  const submitOnCtrlEnter = (event) => {
    if (event.key !== 'Enter' || !(event.ctrlKey || event.metaKey)) return
    event.preventDefault()
    event.stopPropagation()
    submit()
  }

  return (
    <section className="workbench" aria-label="Решение">
      <div className="editor" onKeyDownCapture={submitOnCtrlEnter}>
        <CodeMirror
          value={code}
          onChange={change}
          extensions={extensions}
          theme="none"
          height="100%"
          placeholder="# Напишите решение на Python"
          basicSetup={{ foldGutter: false, tabSize: 4 }}
          indentWithTab
          autoFocus
        />
      </div>
      <div className="bench-bar">
        <button type="button" className="btn primary" onClick={submit} disabled={!!busy || !code.trim()}>
          {busy === 'submit' ? 'Проверяем…' : 'Проверить'}
        </button>
        <button type="button" className="btn" onClick={run} disabled={!!busy || !code.trim()}>
          {busy === 'run' ? 'Запускаем…' : 'Запустить'}
        </button>
        <span className="muted hide-narrow">Ctrl + Enter — проверить</span>
      </div>
      <div className="output" aria-live="polite">
        <Verdict result={result} />
        {footer}
      </div>
    </section>
  )
}
