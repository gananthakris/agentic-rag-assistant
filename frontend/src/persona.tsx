import { createContext, useContext, useEffect, useState } from 'react'
import { api, type Config, type Role } from './api'

type Ctx = { config: Config | null; role: Role; setRole: (r: Role) => void }
const PersonaContext = createContext<Ctx>({ config: null, role: 'employee', setRole: () => {} })

export function PersonaProvider({ children }: { children: React.ReactNode }) {
  const [config, setConfig] = useState<Config | null>(null)
  const [role, setRoleState] = useState<Role>(() => (localStorage.getItem('role') as Role) || 'employee')
  useEffect(() => {
    api.config().then(setConfig).catch(() => setConfig(null))
  }, [])
  const setRole = (r: Role) => {
    localStorage.setItem('role', r)
    setRoleState(r)
  }
  return <PersonaContext.Provider value={{ config, role, setRole }}>{children}</PersonaContext.Provider>
}

export const usePersona = () => useContext(PersonaContext)
