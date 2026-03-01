import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom'
import { SignalsPage } from './pages/SignalsPage'
import { PortfolioRacePage } from './pages/PortfolioRacePage'
import { DivergencePage } from './pages/DivergencePage'

function Nav() {
  const linkClass = ({ isActive }: { isActive: boolean }) =>
    `px-3 py-2 rounded text-sm font-medium transition ${
      isActive ? 'bg-gray-800 text-white' : 'text-gray-400 hover:text-white'
    }`
  return (
    <nav className="border-b border-gray-800 px-6 py-3 flex items-center gap-1">
      <span className="text-white font-bold mr-6">AI Market Observatory</span>
      <NavLink to="/" end className={linkClass}>Signals</NavLink>
      <NavLink to="/race" className={linkClass}>Portfolio Race</NavLink>
      <NavLink to="/divergence" className={linkClass}>Divergence Log</NavLink>
    </nav>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <div className="min-h-screen">
        <Nav />
        <Routes>
          <Route path="/" element={<SignalsPage />} />
          <Route path="/race" element={<PortfolioRacePage />} />
          <Route path="/divergence" element={<DivergencePage />} />
        </Routes>
      </div>
    </BrowserRouter>
  )
}
