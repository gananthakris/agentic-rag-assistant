import { useState } from 'react'
import { Link } from 'react-router'
import { api, type Answer } from '../api'
import { usePersona } from '../persona'

const STEP_LABEL: Record<string, string> = {
  search: 'Searched',
  grade: 'Graded results',
  rewrite: 'Rewrote the query',
  extract: 'Quoted',
  guard: 'Citation check',
  answer: 'Answered',
  error: 'Error',
}

function AnswerText({ answer, active, onCite }: { answer: Answer; active: number | null; onCite: (n: number) => void }) {
  const parts = answer.text.split(/(\[\d+\])/g)
  return (
    <p className="text-[15px] leading-relaxed text-stone-800">
      {parts.map((part, i) => {
        const m = part.match(/^\[(\d+)\]$/)
        if (!m) return <span key={i}>{part}</span>
        const n = Number(m[1])
        return (
          <button
            key={i}
            onClick={() => onCite(n)}
            className={`mx-0.5 inline-flex h-5 min-w-5 items-center justify-center rounded px-1 align-text-top text-xs font-semibold ${
              active === n ? 'bg-brand-600 text-white' : 'bg-brand-100 text-brand-700 hover:bg-brand-500 hover:text-white'
            }`}
            aria-label={`Show source ${n}`}
          >
            {n}
          </button>
        )
      })}
    </p>
  )
}

function Trace({ answer }: { answer: Answer }) {
  return (
    <details className="mt-4 text-sm">
      <summary className="cursor-pointer text-stone-500 hover:text-stone-800">How this answer was found</summary>
      <ol className="mt-3 space-y-2 border-l-2 border-stone-200 pl-4">
        {answer.trace.map((s, i) => (
          <li key={i}>
            <span className="font-medium text-stone-700">{STEP_LABEL[s.action] ?? s.action}</span>
            <span className="text-stone-600">: {s.detail}</span>
            {s.results.length > 0 && (
              <ul className="mt-1 space-y-0.5 text-xs text-stone-500">
                {s.results.slice(0, 3).map((r) => (
                  <li key={r.id}>
                    {r.heading} <span className="tabular-nums text-stone-400">({r.score})</span>
                  </li>
                ))}
              </ul>
            )}
          </li>
        ))}
      </ol>
    </details>
  )
}

function AnswerCard({ answer }: { answer: Answer }) {
  const [active, setActive] = useState<number | null>(answer.citations[0]?.n ?? null)
  const source = answer.citations.find((c) => c.n === active)
  return (
    <article className="card grid gap-0 overflow-hidden lg:grid-cols-[1.3fr_1fr]">
      <div className="p-6">
        <h2 className="mb-3 text-lg font-semibold text-stone-900">{answer.question}</h2>
        {answer.found ? (
          <AnswerText answer={answer} active={active} onCite={setActive} />
        ) : (
          <p className="rounded-lg bg-stone-100 px-4 py-3 text-[15px] text-stone-700">{answer.text}</p>
        )}
        <div className="mt-4 flex flex-wrap gap-x-4 gap-y-1 text-xs text-stone-500">
          <span>{answer.engine === 'agent' ? 'Written by Claude from retrieved passages' : 'Quoted from the policies (AI off)'}</span>
          <span>{answer.latency_ms} ms</span>
        </div>
        <Trace answer={answer} />
      </div>
      <aside className="border-t border-stone-200 bg-stone-50 p-6 lg:border-t-0 lg:border-l">
        <h3 className="mb-3 text-sm font-semibold text-stone-700">Sources</h3>
        {answer.citations.length === 0 && <p className="text-sm text-stone-500">No passage answered this question.</p>}
        <div className="mb-3 flex flex-wrap gap-2">
          {answer.citations.map((c) => (
            <button
              key={c.n}
              onClick={() => setActive(c.n)}
              className={`rounded-lg border px-2.5 py-1 text-left text-xs ${
                active === c.n ? 'border-brand-500 bg-white text-brand-700' : 'border-stone-200 text-stone-600 hover:bg-white'
              }`}
            >
              <span className="font-semibold">{c.n}</span> {c.heading}
            </button>
          ))}
        </div>
        {source && (
          <blockquote className="rounded-lg border border-stone-200 bg-white p-4 text-sm leading-relaxed text-stone-700">
            {source.text}
            <footer className="mt-3 flex flex-wrap justify-between gap-2 text-xs text-stone-500">
              <span>Owner: {source.owner}</span>
              <Link to={`/policies/${source.chunk_id.split('#')[0]}#${source.chunk_id}`} className="font-medium text-brand-600 hover:underline">
                Read the full policy
              </Link>
            </footer>
          </blockquote>
        )}
      </aside>
    </article>
  )
}

export default function Ask() {
  const { config, role } = usePersona()
  const [question, setQuestion] = useState('')
  const [answers, setAnswers] = useState<Answer[]>([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const ask = async (q: string) => {
    if (q.trim().length < 3) return
    setBusy(true)
    setError('')
    try {
      const a = await api.ask(q, role)
      setAnswers((prev) => [a, ...prev])
      setQuestion('')
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="space-y-6">
      <section>
        <h1 className="text-2xl font-semibold text-stone-900">Ask about a company policy</h1>
        <p className="mt-1 text-stone-600">Answers come only from the policies you can see, with the passage behind every claim.</p>
        <form
          className="mt-5 flex gap-2"
          onSubmit={(e) => {
            e.preventDefault()
            ask(question)
          }}
        >
          <label htmlFor="q" className="sr-only">Your question</label>
          <input
            id="q"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="For example: can I work from another country for two weeks?"
            className="w-full rounded-lg border border-stone-300 bg-white px-4 py-3 text-[15px] outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
          />
          <button className="btn-primary px-5" disabled={busy || question.trim().length < 3}>
            {busy ? 'Searching' : 'Ask'}
          </button>
        </form>
        {config && (
          <div className="mt-3 flex flex-wrap gap-2">
            {config.suggestions[role].map((s) => (
              <button key={s} onClick={() => ask(s)} disabled={busy} className="rounded-full border border-stone-300 bg-white px-3 py-1 text-sm text-stone-700 hover:border-brand-500 hover:text-brand-700">
                {s}
              </button>
            ))}
          </div>
        )}
        {error && <p className="mt-3 text-sm text-red-700">{error}</p>}
      </section>
      {answers.map((a, i) => (
        <AnswerCard key={answers.length - i} answer={a} />
      ))}
      {answers.length === 0 && (
        <p className="rounded-xl border border-dashed border-stone-300 p-8 text-center text-stone-500">
          Try one of the questions above, then switch who you're signed in as. An employee asking about severance gets a different answer than HR does.
        </p>
      )}
    </div>
  )
}
