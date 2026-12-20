export type Role = 'employee' | 'manager' | 'hr'
export type Persona = { role: Role; name: string; title: string }
export type Config = {
  company: string
  ai_enabled: boolean
  model: string | null
  personas: Persona[]
  suggestions: Record<Role, string[]>
}
export type Citation = { n: number; chunk_id: string; heading: string; text: string; owner: string }
export type Step = { action: string; detail: string; results: { id: string; heading: string; score: number }[] }
export type Answer = {
  question: string
  role: Role
  found: boolean
  text: string
  citations: Citation[]
  engine: 'agent' | 'offline'
  trace: Step[]
  latency_ms: number
}
export type PolicySummary = { id: string; title: string; owner: string; audience: string; updated: string; sections: string[] }
export type Policy = Omit<PolicySummary, 'sections'> & { sections: { id: string; section: string; text: string }[] }
export type RetrievalMetrics = { 'recall@1': number; 'recall@3': number; 'recall@5': number; mrr: number }
export type AnswerRow = { q: string; role: Role; kind: string; ok: boolean; answer: string; cited: string[]; expected: string[] }
export type AnswerMetrics = {
  engine: string
  cited_correct_source: number
  declined_out_of_scope: number
  access_leaks: number
  median_latency_ms: number
  rows: AnswerRow[]
}
export type EvalReport = {
  generated_at: string
  questions: Record<string, number>
  corpus: { documents: number; sections: number }
  retrieval: Record<string, RetrievalMetrics>
  answers: Record<string, AnswerMetrics>
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, { headers: { 'Content-Type': 'application/json' }, ...init })
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    throw new Error(typeof body.detail === 'string' ? body.detail : `Request failed (${res.status})`)
  }
  return res.json()
}

export const api = {
  config: () => request<Config>('/api/config'),
  ask: (question: string, role: Role) => request<Answer>('/api/ask', { method: 'POST', body: JSON.stringify({ question, role }) }),
  policies: (role: Role) => request<PolicySummary[]>(`/api/policies?role=${role}`),
  policy: (id: string, role: Role) => request<Policy>(`/api/policies/${id}?role=${role}`),
  evals: () => request<EvalReport>('/api/evals'),
}
