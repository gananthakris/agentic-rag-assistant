import { useEffect, useState } from 'react'
import { Link, useLocation, useParams } from 'react-router'
import { api, type Policy, type PolicySummary } from '../api'
import { usePersona } from '../persona'

const AUDIENCE: Record<string, string> = { all: 'Everyone', managers: 'Managers', hr: 'HR only' }

export default function Policies() {
  const { role } = usePersona()
  const { id } = useParams()
  const { hash } = useLocation()
  const [list, setList] = useState<PolicySummary[]>([])
  const [doc, setDoc] = useState<Policy | null>(null)
  const [missing, setMissing] = useState(false)

  useEffect(() => {
    api.policies(role).then(setList)
  }, [role])

  useEffect(() => {
    setDoc(null)
    setMissing(false)
    if (id) api.policy(id, role).then(setDoc).catch(() => setMissing(true))
  }, [id, role])

  useEffect(() => {
    if (doc && hash) document.getElementById(decodeURIComponent(hash.slice(1)))?.scrollIntoView({ block: 'center' })
  }, [doc, hash])

  return (
    <div className="grid gap-6 md:grid-cols-[280px_1fr]">
      <aside>
        <h1 className="mb-1 text-xl font-semibold text-stone-900">Policies</h1>
        <p className="mb-4 text-sm text-stone-500">{list.length} you can read</p>
        <ul className="space-y-0.5">
          {list.map((p) => (
            <li key={p.id}>
              <Link
                to={`/policies/${p.id}`}
                className={`block rounded-lg px-3 py-2 text-sm ${p.id === id ? 'bg-brand-50 font-medium text-brand-700' : 'text-stone-700 hover:bg-stone-100'}`}
              >
                {p.title}
                {p.audience !== 'all' && <span className="ml-2 text-xs text-stone-400">{AUDIENCE[p.audience]}</span>}
              </Link>
            </li>
          ))}
        </ul>
      </aside>
      <section className="card min-h-[60vh] p-8">
        {!id && <p className="text-stone-500">Choose a policy to read it. These are the same documents the assistant answers from.</p>}
        {missing && <p className="text-stone-600">This policy isn't available at your access level.</p>}
        {doc && (
          <>
            <h2 className="text-2xl font-semibold text-stone-900">{doc.title}</h2>
            <p className="mt-1 text-sm text-stone-500">
              Owner: {doc.owner}. Updated {doc.updated}. Audience: {AUDIENCE[doc.audience]}.
            </p>
            {doc.sections.map((s) => (
              <div key={s.id} id={s.id} className={`mt-6 rounded-lg ${hash.slice(1) === s.id ? 'bg-amber-50 p-4 ring-1 ring-amber-200' : ''}`}>
                <h3 className="font-semibold text-stone-900">{s.section}</h3>
                <p className="mt-1.5 leading-relaxed text-stone-700">{s.text}</p>
              </div>
            ))}
          </>
        )}
      </section>
    </div>
  )
}
