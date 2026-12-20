import { NavLink, Outlet } from 'react-router'
import type { Role } from './api'
import { usePersona } from './persona'

const NAV = [
  { to: '/', label: 'Ask' },
  { to: '/policies', label: 'Policies' },
  { to: '/quality', label: 'Quality' },
]

export default function Layout() {
  const { config, role, setRole } = usePersona()
  return (
    <div className="min-h-screen">
      <header className="border-b border-stone-200 bg-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-8 gap-y-3 px-5 py-3">
          <div className="flex items-center gap-2.5">
            <img src="/favicon.svg" alt="" className="h-8 w-8" />
            <div className="leading-tight">
              <div className="text-sm font-semibold text-stone-900">Policy Assistant</div>
              <div className="text-xs text-stone-500">Halvorsen Logistics</div>
            </div>
          </div>
          <nav className="flex gap-1">
            {NAV.map((n) => (
              <NavLink
                key={n.to}
                to={n.to}
                end
                className={({ isActive }) =>
                  `rounded-lg px-3 py-1.5 text-sm font-medium ${isActive ? 'bg-brand-50 text-brand-700' : 'text-stone-600 hover:bg-stone-100'}`
                }
              >
                {n.label}
              </NavLink>
            ))}
          </nav>
          <label className="ml-auto flex items-center gap-2 text-sm text-stone-600">
            Signed in as
            <select
              value={role}
              onChange={(e) => setRole(e.target.value as Role)}
              className="rounded-lg border border-stone-300 bg-white px-2 py-1.5 text-sm text-stone-800"
            >
              {config?.personas.map((p) => (
                <option key={p.role} value={p.role}>
                  {p.name}, {p.title}
                </option>
              ))}
            </select>
          </label>
        </div>
        {config && (
          <div className="border-t border-amber-200 bg-amber-50 px-5 py-1.5 text-center text-xs text-amber-900">
            Demo with a fictional company and policies.{' '}
            {config.ai_enabled
              ? `Answers are written by Claude (${config.model}) from the passages it retrieves.`
              : 'AI is off here: answers are quoted straight from the best-matching passages.'}
          </div>
        )}
      </header>
      <main className="mx-auto max-w-6xl px-5 py-8">
        <Outlet />
      </main>
    </div>
  )
}
