import { BrowserRouter, Route, Routes } from 'react-router'
import Layout from './Layout'
import { PersonaProvider } from './persona'
import Ask from './pages/Ask'
import Policies from './pages/Policies'
import Quality from './pages/Quality'

export default function App() {
  return (
    <PersonaProvider>
      <BrowserRouter>
        <Routes>
          <Route element={<Layout />}>
            <Route path="/" element={<Ask />} />
            <Route path="/policies" element={<Policies />} />
            <Route path="/policies/:id" element={<Policies />} />
            <Route path="/quality" element={<Quality />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </PersonaProvider>
  )
}
