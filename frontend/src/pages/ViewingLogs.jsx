import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  getViewingLogs, getProductions, createViewingLog, deleteViewingLog,
  getShowsByProduction, getShowDetail
} from '../api'
import './ViewingLogs.css'

export default function ViewingLogs() {
  const queryClient = useQueryClient()
  const [showForm, setShowForm] = useState(false)
  const [step, setStep] = useState(1) // 1: 작품선택, 2: 회차선택, 3: 후기입력
  const [selectedProduction, setSelectedProduction] = useState(null)
  const [shows, setShows] = useState([])
  const [selectedShow, setSelectedShow] = useState(null)
  const [form, setForm] = useState({ rating: '', memo: '', viewed_at: '' })

  const { data: logs = [] } = useQuery({
    queryKey: ['viewingLogs'],
    queryFn: getViewingLogs,
  })

  const { data: productions = [] } = useQuery({
    queryKey: ['productions'],
    queryFn: getProductions,
  })

  // 제목별 그룹핑 (대표 production만)
  const uniqueProductions = Object.values(
    productions.reduce((acc, p) => {
      if (!acc[p.title] || p.run_start > acc[p.title].run_start) {
        acc[p.title] = p
      }
      return acc
    }, {})
  )

  const createMutation = useMutation({
    mutationFn: createViewingLog,
    onSuccess: () => {
      queryClient.invalidateQueries(['viewingLogs'])
      resetForm()
    }
  })

  const deleteMutation = useMutation({
    mutationFn: deleteViewingLog,
    onSuccess: () => queryClient.invalidateQueries(['viewingLogs'])
  })

  const resetForm = () => {
    setStep(1)
    setSelectedProduction(null)
    setShows([])
    setSelectedShow(null)
    setForm({ rating: '', memo: '', viewed_at: '' })
    setShowForm(false)
  }

  const handleProductionSelect = async (prod) => {
    setSelectedProduction(prod)
    // 해당 작품의 모든 시즌 production id 찾기
    const sameTitleProds = productions.filter(p => p.title === prod.title)
    const allShows = []
    for (const p of sameTitleProds) {
      const s = await getShowsByProduction(p.id)
      allShows.push(...s)
    }
    allShows.sort((a, b) => a.show_date > b.show_date ? 1 : -1)
    setShows(allShows)
    setStep(2)
  }

  const handleShowSelect = async (show) => {
    const detail = await getShowDetail(show.id)
    setSelectedShow(detail)
    setForm(f => ({ ...f, viewed_at: detail.show_date }))
    setStep(3)
  }

  const handleSubmit = () => {
    if (!selectedShow || !form.viewed_at) return
    createMutation.mutate({
      show_id: selectedShow.id,
      rating: form.rating ? parseInt(form.rating) : null,
      memo: form.memo || null,
      viewed_at: form.viewed_at,
    })
  }

  const stars = (rating) => rating
    ? '★'.repeat(rating) + '☆'.repeat(5 - rating)
    : '미평가'

  return (
    <div className="viewing-logs">
      <div className="page-header">
        <h1 className="page-title">관람 기록</h1>
        <button className="btn-add" onClick={() => { setShowForm(!showForm); setStep(1) }}>
          {showForm ? '닫기' : '+ 기록 추가'}
        </button>
      </div>

      {showForm && (
        <div className="log-form">
          {/* 스텝 인디케이터 */}
          <div className="steps">
            {['작품 선택', '회차 선택', '후기 입력'].map((label, i) => (
              <div key={i} className={`step ${step > i + 1 ? 'done' : ''} ${step === i + 1 ? 'active' : ''}`}>
                <span className="step-num">{step > i + 1 ? '✓' : i + 1}</span>
                <span className="step-label">{label}</span>
              </div>
            ))}
          </div>

          {/* Step 1: 작품 선택 */}
          {step === 1 && (
            <div className="step-content">
              <h2>어떤 작품을 보셨나요?</h2>
              <div className="production-select-list">
                {uniqueProductions.map(p => (
                  <button
                    key={p.id}
                    className="production-select-item"
                    onClick={() => handleProductionSelect(p)}
                  >
                    {p.title}
                    <span className="category">{p.category}</span>
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Step 2: 회차 선택 */}
          {step === 2 && (
            <div className="step-content">
              <div className="step-header">
                <button className="btn-back" onClick={() => setStep(1)}>← 뒤로</button>
                <h2>{selectedProduction?.title} 회차 선택</h2>
              </div>
              <div className="show-select-list">
                {shows.map(show => (
                  <button
                    key={show.id}
                    className="show-select-item"
                    onClick={() => handleShowSelect(show)}
                    disabled={show.is_cancelled}
                  >
                    <span className="show-date">{show.show_date}</span>
                    <span className="show-time">{show.show_time?.slice(0,5)}</span>
                    {show.is_cancelled && <span className="cancelled">취소됨</span>}
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Step 3: 후기 입력 */}
          {step === 3 && (
            <div className="step-content">
              <div className="step-header">
                <button className="btn-back" onClick={() => setStep(2)}>← 뒤로</button>
                <h2>관람 후기</h2>
              </div>
              <div className="selected-show-info">
                <span className="production-name">{selectedProduction?.title}</span>
                <span className="show-datetime">{selectedShow?.show_date} {selectedShow?.show_time}</span>
                <span className="show-cast">{selectedShow?.cast}</span>
              </div>
              <div className="form-grid">
                <div className="form-field">
                  <label>관람일</label>
                  <input
                    type="date"
                    value={form.viewed_at}
                    onChange={e => setForm(p => ({ ...p, viewed_at: e.target.value }))}
                  />
                </div>
                <div className="form-field">
                  <label>평점</label>
                  <div className="star-input">
                    {[1,2,3,4,5].map(n => (
                      <button
                        key={n}
                        className={form.rating >= n ? 'star active' : 'star'}
                        onClick={() => setForm(p => ({
                          ...p, rating: p.rating === n ? '' : n
                        }))}
                      >★</button>
                    ))}
                  </div>
                </div>
                <div className="form-field full">
                  <label>메모</label>
                  <textarea
                    placeholder="관람 소감을 자유롭게 적어주세요"
                    value={form.memo}
                    onChange={e => setForm(p => ({ ...p, memo: e.target.value }))}
                    rows={3}
                  />
                </div>
              </div>
              <div className="form-actions">
                <button
                  className="btn-submit"
                  onClick={handleSubmit}
                  disabled={createMutation.isPending}
                >
                  {createMutation.isPending ? '저장 중...' : '저장'}
                </button>
              </div>
            </div>
          )}
        </div>
      )}

      {/* 로그 목록 */}
      <div className="logs-list">
        {logs.length === 0 ? (
          <p className="empty">관람 기록이 없습니다.</p>
        ) : (
          logs.map(log => (
            <div key={log.log_id} className="log-card">
              <div className="log-header">
                <div className="log-title">
                  <span className="log-production">{log.production}</span>
                  <span className="log-date">{log.viewed_at}</span>
                </div>
                <button className="btn-delete" onClick={() => deleteMutation.mutate(log.log_id)}>✕</button>
              </div>
              <div className="log-show-info">{log.show_date} {log.show_time} · {log.venue}</div>
              <div className="log-cast">{log.cast}</div>
              <div className="log-footer">
                <span className={`rating ${log.rating ? 'rated' : 'unrated'}`}>{stars(log.rating)}</span>
                {log.memo && <p className="memo">{log.memo}</p>}
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  )
}