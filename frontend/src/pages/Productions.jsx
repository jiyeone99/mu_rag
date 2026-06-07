import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { getProductions, searchActor, getActorSchedule, getShowCastings } from '../api'
import './Productions.css'

export default function Productions() {
  const [actorName, setActorName] = useState('')
  const [searchedActor, setSearchedActor] = useState(null)
  const [schedule, setSchedule] = useState(null)
  const [expandedShow, setExpandedShow] = useState(null)
  const [castings, setCastings] = useState({})

  const { data: productions, isLoading } = useQuery({
    queryKey: ['productions'],
    queryFn: getProductions,
  })

  // 작품을 제목별로 그룹핑 (시즌 묶기)
  const grouped = productions?.reduce((acc, p) => {
    if (!acc[p.title]) acc[p.title] = []
    acc[p.title].push(p)
    return acc
  }, {}) ?? {}

  const handleActorSearch = async () => {
    if (!actorName.trim()) return
    try {
      const result = await searchActor(actorName)
      const actor = Array.isArray(result) ? result[0] : result
      setSearchedActor(actor)
      const sched = await getActorSchedule(actor.id)
      setSchedule(sched)
    } catch {
      setSearchedActor(null)
      setSchedule({ actor: actorName, schedule: [] })
    }
  }

  const handleShowClick = async (showId) => {
    if (expandedShow === showId) {
      setExpandedShow(null)
      return
    }
    setExpandedShow(showId)
    if (!castings[showId]) {
      const data = await getShowCastings(showId)
      setCastings(prev => ({ ...prev, [showId]: data }))
    }
  }

  return (
    <div className="productions">
      <h1 className="page-title">공연 정보</h1>

      {/* 배우 스케줄 검색 */}
      <section className="actor-search">
        <h2>배우 스케줄 검색</h2>
        <div className="search-row">
          <input
            value={actorName}
            onChange={e => setActorName(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && handleActorSearch()}
            placeholder="배우 이름 입력"
          />
          <button onClick={handleActorSearch}>검색</button>
        </div>

        {schedule && (
          <div className="schedule-result">
            <div className="schedule-header">
              {schedule.actor}의 스케줄 ({schedule.schedule.length}회)
            </div>
            {schedule.schedule.length === 0 ? (
              <p className="empty">등록된 스케줄이 없습니다.</p>
            ) : (
              <div className="schedule-list">
                {schedule.schedule.map((s, i) => (
                  <div key={i} className="schedule-item">
                    <span className="date">{s.date}</span>
                    <span className="time">{s.time}</span>
                    <span className="production">{s.production}</span>
                    <span className="role">{s.role}</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </section>

      {/* 작품 목록 */}
      <section className="production-list">
        <h2>작품 목록</h2>
        {isLoading ? (
          <p className="empty">불러오는 중...</p>
        ) : (
          Object.entries(grouped).map(([title, seasons]) => (
            <div key={title} className="production-group">
              <h3 className="production-title">{title}</h3>
              <div className="seasons">
                {seasons.map(p => (
                  <div key={p.id} className="season-card">
                    <div className="season-info">
                      <span className="venue">{p.venue}</span>
                      <span className="period">{p.run_start} ~ {p.run_end}</span>
                    </div>
                    {p.synopsis && (
                      <p className="synopsis">{p.synopsis}</p>
                    )}
                  </div>
                ))}
              </div>
            </div>
          ))
        )}
      </section>
    </div>
  )
}