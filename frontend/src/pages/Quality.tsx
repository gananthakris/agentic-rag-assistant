import { useEffect, useState } from 'react'
import { api, type EvalReport } from '../api'

const MODE_LABEL: Record<string, string> = {
  bm25: 'Keyword (BM25)',
  dense: 'Vector',
  hybrid: 'Hybrid (BM25 + vector)',
  hybrid_rerank: 'Hybrid + reranker',
}
const pct = (x: number) => `${Math.round(x * 100)}%`

function Bar({ value, best }: { value: number; best: boolean }) {
  return (
    <div className="flex items-center gap-3">
      <div className="h-2 w-40 rounded-full bg-stone-100">
        <div className={`h-2 rounded-full ${best ? 'bg-brand-600' : 'bg-stone-400'}`} style={{ width: `${value * 100}%` }} />
      </div>
      <span className="w-10 text-right tabular-nums">{value.toFixed(2)}</span>
    </div>
  )
}

export default function Quality() {
  const [report, setReport] = useState<EvalReport | null>(null)
  const [error, setError] = useState('')
  const [engine, setEngine] = useState('offline')
  const [onlyFails, setOnlyFails] = useState(false)

  useEffect(() => {
    api.evals().then(setReport).catch((e) => setError(e.message))
  }, [])

  if (error) return <p className="text-stone-600">{error}</p>
  if (!report) return <p className="text-stone-500">Loading</p>
  const bestMrr = Math.max(...Object.values(report.retrieval).map((m) => m.mrr))
  const answers = report.answers[engine]
  const rows = answers.rows.filter((r) => !onlyFails || !r.ok)

  return (
    <div className="space-y-8">
      <section>
        <h1 className="text-2xl font-semibold text-stone-900">Quality</h1>
        <p className="mt-1 max-w-2xl text-stone-600">
          Measured on {report.questions.answerable} real-world questions with a known correct policy section, plus{' '}
          {report.questions.out_of_scope} the policies don't answer and {report.questions.access} that probe access control.
          Last run {new Date(report.generated_at).toLocaleString()}.
        </p>
      </section>

      <section className="card overflow-hidden">
        <div className="border-b border-stone-200 px-5 py-4">
          <h2 className="font-semibold text-stone-900">Retrieval: does the right section come back?</h2>
          <p className="text-sm text-stone-500">Each stage has to earn its place. Mean reciprocal rank rewards putting the right section first.</p>
        </div>
        <table className="w-full">
          <thead className="bg-stone-50">
            <tr>
              <th className="th">Method</th>
              <th className="th text-right">Right section first</th>
              <th className="th text-right">In top 5</th>
              <th className="th">Mean reciprocal rank</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-stone-100">
            {Object.entries(report.retrieval).map(([mode, m]) => (
              <tr key={mode}>
                <td className="td font-medium">{MODE_LABEL[mode] ?? mode}</td>
                <td className="td text-right tabular-nums">{pct(m['recall@1'])}</td>
                <td className="td text-right tabular-nums">{pct(m['recall@5'])}</td>
                <td className="td"><Bar value={m.mrr} best={m.mrr === bestMrr} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section>
        <div className="mb-3 flex flex-wrap items-center gap-3">
          <h2 className="font-semibold text-stone-900">Answers</h2>
          {Object.keys(report.answers).length > 1 && (
            <div className="flex rounded-lg border border-stone-300 bg-white p-0.5 text-sm">
              {Object.keys(report.answers).map((k) => (
                <button key={k} onClick={() => setEngine(k)} className={`rounded-md px-3 py-1 ${engine === k ? 'bg-brand-600 text-white' : 'text-stone-600'}`}>
                  {k === 'agent' ? 'Claude agent' : 'Offline'}
                </button>
              ))}
            </div>
          )}
        </div>
        <div className="grid gap-4 sm:grid-cols-4">
          {[
            ['Cites the correct section', pct(answers.cited_correct_source)],
            ['Declines what policies don\'t cover', pct(answers.declined_out_of_scope)],
            ['Restricted passages leaked', String(answers.access_leaks)],
            ['Median answer time', `${answers.median_latency_ms} ms`],
          ].map(([label, value]) => (
            <div key={label} className="card p-5">
              <div className="text-sm text-stone-500">{label}</div>
              <div className="mt-1 text-2xl font-semibold text-stone-900">{value}</div>
            </div>
          ))}
        </div>
      </section>

      <section className="card overflow-hidden">
        <div className="flex items-center justify-between border-b border-stone-200 px-5 py-3">
          <h2 className="font-semibold text-stone-900">Every question</h2>
          <label className="flex items-center gap-2 text-sm text-stone-600">
            <input type="checkbox" checked={onlyFails} onChange={(e) => setOnlyFails(e.target.checked)} /> Failures only
          </label>
        </div>
        <table className="w-full">
          <thead className="bg-stone-50">
            <tr>
              <th className="th">Question</th>
              <th className="th">Asked as</th>
              <th className="th">Answer</th>
              <th className="th">Result</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-stone-100">
            {rows.map((r, i) => (
              <tr key={i} className="align-top">
                <td className="td w-1/4 font-medium">{r.q}</td>
                <td className="td text-stone-500">{r.role}</td>
                <td className="td text-stone-600">{r.answer}</td>
                <td className="td">
                  <span className={`rounded px-1.5 py-0.5 text-xs font-medium ${r.ok ? 'bg-emerald-100 text-emerald-800' : 'bg-red-100 text-red-800'}`}>
                    {r.ok ? 'Pass' : 'Fail'}
                  </span>
                </td>
              </tr>
            ))}
            {rows.length === 0 && (
              <tr><td className="td text-stone-500" colSpan={4}>No failures.</td></tr>
            )}
          </tbody>
        </table>
      </section>
    </div>
  )
}
