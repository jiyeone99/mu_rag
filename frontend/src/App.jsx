import { Routes, Route, NavLink } from 'react-router-dom'
import Productions from './pages/Productions.jsx'
import ViewingLogs from './pages/ViewingLogs.jsx'
import Recommend from './pages/Recommend.jsx'
import Chat from './pages/Chat.jsx'
import './App.css'
import Admin from './pages/Admin.jsx'
import Schedule from './pages/Schedule.jsx'

export default function App() {
  return (
    <div className="app">
      <nav className="sidebar">
        <div className="logo">🎭 MusicalRAG</div>
        <NavLink to="/" end className={({isActive}) => isActive ? 'nav-item active' : 'nav-item'}>
          공연 정보
        </NavLink>
        <NavLink to="/logs" className={({isActive}) => isActive ? 'nav-item active' : 'nav-item'}>
          관람 기록
        </NavLink>
        <NavLink to="/schedule" className={({isActive}) => isActive ? 'nav-item active' : 'nav-item'}>
          내 스케줄
        </NavLink>
        <NavLink to="/recommend" className={({isActive}) => isActive ? 'nav-item active' : 'nav-item'}>
          추천
        </NavLink>
        <NavLink to="/chat" className={({isActive}) => isActive ? 'nav-item active' : 'nav-item'}>
          AI 채팅
        </NavLink>
        <NavLink to="/admin" className={({isActive}) => isActive ? 'nav-item active' : 'nav-item'}>
          데이터 관리
        </NavLink>
      </nav>
      <main className="content">
        <Routes>
          <Route path="/" element={<Productions />} />
          <Route path="/logs" element={<ViewingLogs />} />
          <Route path="/schedule" element={<Schedule />} />
          <Route path="/recommend" element={<Recommend />} />
          <Route path="/chat" element={<Chat />} />
          <Route path="/admin" element={<Admin />} />
        </Routes>
      </main>
    </div>
  )
}