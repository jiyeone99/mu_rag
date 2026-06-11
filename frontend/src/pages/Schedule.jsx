import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import Calendar from 'react-calendar'
import { getViewingLogs } from '../api'
import 'react-calendar/dist/Calendar.css'
import './Schedule.css'

const STATUS_LABELS = {
  planned:  { label: '관람 예정', color: '#60a5fa', dot: '#3b82f6' },
  watched:  { label: '관람 완료', color: '#4ade80', dot: '#22c55e' },
  reviewed: { label: '후기 작성', color: '#a78bfa', dot: '#8b5cf6' },
}

export default function Schedule() {
  const [selectedDate, setSelectedDate] = useState(null)

  const { data: logs = [] } = useQuery({
    queryKey: ['viewingLogs'],
    queryFn: getViewingLogs,
  })

  // 날짜별 로그 매핑
  const logsByDate = logs.reduce((acc, log) => {
    const key = log.viewed_at
    if (!acc[key]) acc[key] = []
    acc[key].push(log)
    return acc
  }, {})

  // 선택된 날짜의 로그
  const selectedDateStr = selectedDate
    ? selectedDate.toLocaleDateString('sv-SE')  // YYYY-MM-DD
    : null
  const selectedLogs = selectedDateStr ? (logsByDate[selectedDateStr] || []) : []

  // 날짜에 점 표시
  const tileContent = ({ date, view }) => {
    if (view !== 'month') return null
    const key = date.toLocaleDateString('sv-SE')
    const dayLogs = logsByDate[key]
    if (!dayLogs) return null

    return (
      <div className="tile-dots">
        {dayLogs.map((log, i) => (
          <span
            key={i}
            className="tile-dot"
            style={{ background: STATUS_LABELS[log.status]?.dot || '#888' }}
          />
        ))}
      </div>
    )
  }

  const tileClassName = ({ date, view }) => {
    if (view !== 'month') return null
    const key = date.toLocaleDateString('sv-SE')
    if (logsByDate[key]) return 'has-log'
    return null
  }

  const stars = (rating) => rating
    ? '★'.repeat(rating) + '☆'.repeat(5 - rating)
    : null

  return (
    <div className="schedule">
      <h1 className="page-title">내 스케줄</h1>

      {/* 범례 */}
      <div className="legend">
        {Object.entries(STATUS_LABELS).map(([key, val]) => (
          <div key={key} className="legend-item">
            <span className="legend-dot" style={{ background: val.dot }} />
            <span>{val.label}</span>
          </div>
        ))}
      </div>

      <div className="schedule-layout">
        {/* 캘린더 */}
        <div className="calendar-wrapper">
          <Calendar
            onChange={setSelectedDate}
            value={selectedDate}
            tileContent={tileContent}
            tileClassName={tileClassName}
            locale="ko-KR"
            calendarType="gregory"
          />
        </div>

        {/* 선택된 날짜 상세 */}
        <div className="date-detail">
          {!selectedDate ? (
            <div className="no-selection">
              날짜를 선택하면 해당 날의 기록을 볼 수 있어요.
            </div>
          ) : selectedLogs.length === 0 ? (
            <div className="no-selection">
              <p className="date-label">{selectedDateStr}</p>
              <p>등록된 기록이 없습니다.</p>
            </div>
          ) : (
            <div className="date-logs">
              <p className="date-label">{selectedDateStr}</p>
              {selectedLogs.map(log => (
                <div key={log.log_id} className={`schedule-card status-${log.status}`}>
                  <div className="schedule-card-header">
                    <span className="sc-production">{log.production}</span>
                    <span
                      className="sc-status"
                      style={{ color: STATUS_LABELS[log.status]?.color }}
                    >
                      {STATUS_LABELS[log.status]?.label}
                    </span>
                  </div>
                  {log.show_time && (
                    <div className="sc-time">
                      {log.show_time} · {log.venue}
                    </div>
                  )}
                  {log.cast && (
                    <div className="sc-cast">{log.cast}</div>
                  )}
                  {log.rating && (
                    <div className="sc-rating" style={{ color: '#f59e0b' }}>
                      {stars(log.rating)}
                    </div>
                  )}
                  {log.memo && (
                    <p className="sc-memo">{log.memo}</p>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* 이번 달 전체 요약 */}
      <section className="monthly-summary">
        <h2>전체 기록 ({logs.length}건)</h2>
        <div className="summary-stats">
          {Object.entries(STATUS_LABELS).map(([key, val]) => {
            const count = logs.filter(l => l.status === key).length
            return (
              <div key={key} className="stat-item">
                <span className="stat-count" style={{ color: val.color }}>
                  {count}
                </span>
                <span className="stat-label">{val.label}</span>
              </div>
            )
          })}
        </div>
      </section>
    </div>
  )
}