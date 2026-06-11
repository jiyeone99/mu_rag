import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  getViewingLogs, getProductions, createViewingLog, deleteViewingLog,
  getShowsByProduction, getShowDetail, getOfficialTags, extractTags,
  getActorsByProduction, getAllActors, createManualShow,
  updateViewingLog, updateShowCastings, searchActorByName, getProductionTags
} from '../api'
import './ViewingLogs.css'

const STATUS_LABELS = {
  planned:  { label: '관람 예정', color: '#60a5fa' },
  watched:  { label: '관람 완료', color: '#4ade80' },
  reviewed: { label: '후기 작성', color: '#a78bfa' },
}

export default function ViewingLogs() {
  const queryClient = useQueryClient()

  // 기록 추가 폼 상태
  const [showForm, setShowForm] = useState(false)
  const [step, setStep] = useState(1)
  const [showMode, setShowMode] = useState('list')
  const [selectedProduction, setSelectedProduction] = useState(null)
  const [shows, setShows] = useState([])
  const [selectedShow, setSelectedShow] = useState(null)
  const [form, setForm] = useState({ rating: '', memo: '', viewed_at: '' })
  const [suggestedTags, setSuggestedTags] = useState([])
  const [selectedTags, setSelectedTags] = useState([])
  const [customTagInput, setCustomTagInput] = useState('')
  const [isExtractingTags, setIsExtractingTags] = useState(false)
  const [manualDate, setManualDate] = useState('')
  const [manualTime, setManualTime] = useState('')
  const [manualCastings, setManualCastings] = useState([])
  const [productionActors, setProductionActors] = useState([])
  const [roleInputs, setRoleInputs] = useState({})

  // 탭 상태
  const [activeTab, setActiveTab] = useState('all')

  // 수정 모달 상태
  const [editingLog, setEditingLog] = useState(null)
  const [editForm, setEditForm] = useState({})
  const [editCastings, setEditCastings] = useState([])
  const [editTags, setEditTags] = useState([])
  const [editActorSearch, setEditActorSearch] = useState('')
  const [editActorResult, setEditActorResult] = useState(null)
  const [editCustomTag, setEditCustomTag] = useState('')
  const [officialTagsForEdit, setOfficialTagsForEdit] = useState({})

  const { data: logs = [] } = useQuery({
    queryKey: ['viewingLogs'],
    queryFn: () => getViewingLogs(),
  })

  const { data: productions = [] } = useQuery({
    queryKey: ['productions'],
    queryFn: getProductions,
  })

  const { data: officialTags = {} } = useQuery({
    queryKey: ['officialTags'],
    queryFn: getOfficialTags,
  })

  const uniqueProductions = Object.values(
    productions.reduce((acc, p) => {
      if (!acc[p.title] || p.run_start > acc[p.title].run_start)
        acc[p.title] = p
      return acc
    }, {})
  )

  const filteredLogs = activeTab === 'all'
    ? logs
    : logs.filter(l => l.status === activeTab)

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
    setSuggestedTags([])
    setSelectedTags([])
    setCustomTagInput('')
    setShowMode('list')
    setManualDate('')
    setManualTime('')
    setManualCastings([])
    setProductionActors([])
    setRoleInputs({})
    setShowForm(false)
  }

  const handleProductionSelect = async (prod) => {
    setSelectedProduction(prod)
    const sameTitleProds = productions.filter(p => p.title === prod.title)
    const allShows = []
    const allActorIds = new Set()
    const allActors = []

    for (const p of sameTitleProds) {
      const s = await getShowsByProduction(p.id)
      allShows.push(...s)
    }
    allShows.sort((a, b) => a.show_date > b.show_date ? 1 : -1)
    setShows(allShows)

    try {
      for (const p of sameTitleProds) {
        const actors = await getActorsByProduction(p.id)
        for (const a of actors) {
          if (!allActorIds.has(a.id)) {
            allActorIds.add(a.id)
            allActors.push(a)
          }
        }
      }
      if (allActors.length === 0) {
        const all = await getAllActors()
        setProductionActors(all)
      } else {
        setProductionActors(allActors)
      }
    } catch {
      setProductionActors([])
    }

    setShowMode(allShows.length === 0 ? 'manual' : 'list')
    setManualCastings([])
    setRoleInputs({})
    setStep(2)
  }

  const handleShowSelect = async (show) => {
    const detail = await getShowDetail(show.id)
    setSelectedShow(detail)
    setForm(f => ({ ...f, viewed_at: detail.show_date }))
    setStep(3)
  }

  const handleExtractTags = async () => {
    if (!form.memo.trim()) return
    setIsExtractingTags(true)
    try {
      const result = await extractTags(form.memo)
      const all = [...(result.official || []), ...(result.suggested || [])]
      setSuggestedTags(all.filter(t => !selectedTags.some(s => s.value === t.value)))
    } catch {
      setSuggestedTags([])
    } finally {
      setIsExtractingTags(false)
    }
  }

  const handleSuggestedTagClick = (tag) => {
    setSelectedTags(prev => [...prev, tag])
    setSuggestedTags(prev => prev.filter(t => t.value !== tag.value))
  }

  const handleSelectedTagClick = (tag) => {
    setSelectedTags(prev => prev.filter(t => t.value !== tag.value))
    setSuggestedTags(prev => [...prev, tag])
  }

  const handleCustomTagAdd = () => {
    const val = customTagInput.trim()
    if (!val) return
    if (selectedTags.some(t => t.value === val)) return
    setSelectedTags(prev => [...prev, { category: '기타', value: val, source: 'user' }])
    setCustomTagInput('')
  }

  const handleSubmit = () => {
    if (!selectedShow || !form.viewed_at) return
    createMutation.mutate({
      show_id: selectedShow.id,
      rating: form.rating ? parseInt(form.rating) : null,
      memo: form.memo || null,
      viewed_at: form.viewed_at,
      tags: selectedTags,
    })
  }

  const handleEditOpen = async (log) => {
    setEditingLog(log)
    setEditForm({
      status: log.status,
      rating: log.rating || '',
      memo: log.memo || '',
      viewed_at: log.viewed_at,
    })
    setEditActorSearch('')
    setEditActorResult(null)

    // 캐스팅 로드
    if (log.show_id) {
      try {
        const { getShowCastingsById } = await import('../api')
        const castData = await getShowCastingsById(log.show_id)
        setEditCastings(castData.map(c => ({
          actor_name: c.actor,
          role: c.role,
          actor_id: null,
        })))
      } catch { setEditCastings([]) }
    } else {
      setEditCastings([])
    }

    // 태그 로드
    if (log.production_id) {
      try {
        const tags = await getProductionTags(log.production_id)
        setEditTags(tags.map(t => ({ category: t.category, value: t.value, source: t.source })))
      } catch { setEditTags([]) }
    } else {
      setEditTags([])
    }

    // 공식 태그 목록
    try {
      const official = await getOfficialTags()
      setOfficialTagsForEdit(official)
    } catch { setOfficialTagsForEdit({}) }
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

      {/* 기록 추가 폼 */}
      {showForm && (
        <div className="log-form">
          <div className="steps">
            {['작품 선택', '회차 선택', '후기 입력'].map((label, i) => (
              <div key={i} className={`step ${step > i+1 ? 'done' : ''} ${step === i+1 ? 'active' : ''}`}>
                <span className="step-num">{step > i+1 ? '✓' : i+1}</span>
                <span className="step-label">{label}</span>
              </div>
            ))}
          </div>

          {/* Step 1 */}
          {step === 1 && (
            <div className="step-content">
              <h2>어떤 작품을 보셨나요?</h2>
              <div className="production-select-list">
                {uniqueProductions.map(p => (
                  <button key={p.id} className="production-select-item"
                    onClick={() => handleProductionSelect(p)}>
                    {p.title}
                    <span className="category">{p.category}</span>
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Step 2 */}
          {step === 2 && (
            <div className="step-content">
              <div className="step-header">
                <button className="btn-back" onClick={() => setStep(1)}>← 뒤로</button>
                <h2>{selectedProduction?.title} 회차 선택</h2>
                {showMode === 'list' && (
                  <button className="btn-mode-switch" onClick={() => setShowMode('manual')}>
                    직접 입력
                  </button>
                )}
                {showMode === 'manual' && shows.length > 0 && (
                  <button className="btn-mode-switch" onClick={() => setShowMode('list')}>
                    목록에서 선택
                  </button>
                )}
              </div>

              {showMode === 'list' && (
                <div className="show-select-list">
                  {shows.map(show => (
                    <button key={show.id} className="show-select-item"
                      onClick={() => handleShowSelect(show)}
                      disabled={show.is_cancelled}>
                      <span className="show-date">{show.show_date}</span>
                      <span className="show-time">{show.show_time?.slice(0,5)}</span>
                      {show.is_cancelled && <span className="cancelled">취소됨</span>}
                    </button>
                  ))}
                </div>
              )}

              {showMode === 'manual' && (
                <div className="manual-show">
                  {shows.length === 0 && (
                    <div className="manual-notice">
                      등록된 회차가 없습니다. 날짜와 시간을 직접 입력해주세요.
                    </div>
                  )}
                  <div className="form-field">
                    <label>관람 날짜</label>
                    <input type="date" value={manualDate}
                      min={selectedProduction?.run_start}
                      max={selectedProduction?.run_end}
                      onChange={e => setManualDate(e.target.value)} />
                    {selectedProduction?.run_start && (
                      <span className="period-hint">
                        공연 기간: {selectedProduction.run_start} ~ {selectedProduction.run_end}
                      </span>
                    )}
                  </div>
                  <div className="form-field">
                    <label>공연 시간</label>
                    <div className="time-buttons">
                      {['14:00', '15:00', '19:00', '19:30', '20:00'].map(t => (
                        <button key={t}
                          className={manualTime === t ? 'time-btn active' : 'time-btn'}
                          onClick={() => setManualTime(t)}>{t}</button>
                      ))}
                      <input className="time-custom" type="time" value={manualTime}
                        onChange={e => setManualTime(e.target.value)} />
                    </div>
                  </div>
                  <div className="form-field">
                    <label>캐스팅 (선택)</label>
                    {productionActors.length > 0 ? (
                      <div className="production-actor-list">
                        {productionActors.map(actor => {
                          const isSelected = manualCastings.some(c => c.actor_id === actor.id)
                          return (
                            <div key={actor.id} className={`production-actor-item ${isSelected ? 'selected' : ''}`}>
                              <button className="actor-toggle"
                                onClick={() => {
                                  if (isSelected) {
                                    setManualCastings(prev => prev.filter(c => c.actor_id !== actor.id))
                                    setRoleInputs(prev => { const n = {...prev}; delete n[actor.id]; return n })
                                  } else {
                                    setManualCastings(prev => [...prev, {
                                      actor_id: actor.id, actor_name: actor.name,
                                      role: roleInputs[actor.id] || ''
                                    }])
                                  }
                                }}>
                                {isSelected ? '✓' : '+'} {actor.name}
                              </button>
                              {isSelected && (
                                <input className="inline-role-input" placeholder="역할"
                                  value={roleInputs[actor.id] || ''}
                                  onChange={e => {
                                    const role = e.target.value
                                    setRoleInputs(prev => ({ ...prev, [actor.id]: role }))
                                    setManualCastings(prev => prev.map(c =>
                                      c.actor_id === actor.id ? { ...c, role } : c
                                    ))
                                  }} />
                              )}
                            </div>
                          )
                        })}
                      </div>
                    ) : (
                      <p className="empty">등록된 배우 정보가 없습니다.</p>
                    )}
                  </div>
                  <button className="btn-submit" disabled={!manualDate || !manualTime}
                    onClick={async () => {
                      try {
                        const created = await createManualShow({
                          production_id: selectedProduction.id,
                          show_date: manualDate,
                          show_time: manualTime,
                          castings: manualCastings.map(c => ({ actor_id: c.actor_id, role: c.role || '' }))
                        })
                        setSelectedShow({
                          id: created.show_id,
                          show_date: manualDate,
                          show_time: manualTime,
                          cast: manualCastings.map(c =>
                            `${c.actor_name}${c.role ? `(${c.role})` : ''}`
                          ).join(', ')
                        })
                        setForm(f => ({ ...f, viewed_at: manualDate }))
                        setStep(3)
                      } catch {
                        alert('회차 생성 실패')
                      }
                    }}>
                    다음 →
                  </button>
                </div>
              )}
            </div>
          )}

          {/* Step 3 */}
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
                  <input type="date" value={form.viewed_at}
                    onChange={e => setForm(p => ({ ...p, viewed_at: e.target.value }))} />
                </div>
                <div className="form-field">
                  <label>평점</label>
                  <div className="star-input">
                    {[1,2,3,4,5].map(n => (
                      <button key={n}
                        className={form.rating >= n ? 'star active' : 'star'}
                        onClick={() => setForm(p => ({ ...p, rating: p.rating === n ? '' : n }))}>★</button>
                    ))}
                  </div>
                </div>
                <div className="form-field full">
                  <label>메모</label>
                  <textarea placeholder="관람 소감을 자유롭게 적어주세요"
                    value={form.memo}
                    onChange={e => setForm(p => ({ ...p, memo: e.target.value }))}
                    rows={3} />
                </div>
              </div>
              <div className="tag-section">
                <div className="tag-section-header">
                  <label>태그</label>
                  <button className="btn-ai-suggest" onClick={handleExtractTags}
                    disabled={isExtractingTags || !form.memo.trim()}>
                    {isExtractingTags ? '분석 중...' : '✨ AI 태그 제안'}
                  </button>
                </div>
                {selectedTags.length > 0 && (
                  <div className="tag-area">
                    <span className="tag-area-label">선택된 태그</span>
                    <div className="tag-list">
                      {selectedTags.map(tag => (
                        <button key={tag.value}
                          className={`tag-chip selected ${tag.source === 'user' ? 'user-tag' : ''}`}
                          onClick={() => handleSelectedTagClick(tag)}>
                          {tag.value} ✕
                        </button>
                      ))}
                    </div>
                  </div>
                )}
                {suggestedTags.length > 0 && (
                  <div className="tag-area">
                    <span className="tag-area-label">AI 추천 태그 (클릭하여 선택)</span>
                    <div className="tag-list">
                      {suggestedTags.map(tag => (
                        <button key={tag.value} className="tag-chip suggested"
                          onClick={() => handleSuggestedTagClick(tag)}>
                          + {tag.value}
                        </button>
                      ))}
                    </div>
                  </div>
                )}
                <div className="tag-custom-input">
                  <input placeholder="태그 직접 입력" value={customTagInput}
                    onChange={e => setCustomTagInput(e.target.value)}
                    onKeyDown={e => e.key === 'Enter' && handleCustomTagAdd()} />
                  <button onClick={handleCustomTagAdd}>+ 추가</button>
                </div>
              </div>
              <div className="form-actions">
                <button className="btn-submit" onClick={handleSubmit}
                  disabled={createMutation.isPending}>
                  {createMutation.isPending ? '저장 중...' : '저장'}
                </button>
              </div>
            </div>
          )}
        </div>
      )}

      {/* 상태 탭 */}
      <div className="status-tabs">
        {[
          { key: 'all', label: '전체' },
          { key: 'planned', label: '관람 예정' },
          { key: 'watched', label: '관람 완료' },
          { key: 'reviewed', label: '후기 작성' },
        ].map(tab => (
          <button key={tab.key}
            className={activeTab === tab.key ? 'status-tab active' : 'status-tab'}
            onClick={() => setActiveTab(tab.key)}>
            {tab.label}
            <span className="tab-count">
              {tab.key === 'all' ? logs.length : logs.filter(l => l.status === tab.key).length}
            </span>
          </button>
        ))}
      </div>

      {/* 로그 목록 */}
      <div className="logs-list">
        {filteredLogs.length === 0 ? (
          <p className="empty">기록이 없습니다.</p>
        ) : (
          filteredLogs.map(log => (
            <div key={log.log_id} className={`log-card status-${log.status}`}>
              <div className="log-header">
                <div className="log-title">
                  <span className="log-production">{log.production}</span>
                  <span className="status-badge"
                    style={{ color: STATUS_LABELS[log.status]?.color }}>
                    {STATUS_LABELS[log.status]?.label}
                  </span>
                  <span className="log-date">{log.viewed_at}</span>
                </div>
                <div className="log-actions">
                  <button className="btn-edit" onClick={() => handleEditOpen(log)}>✏️</button>
                  <button className="btn-delete"
                    onClick={() => deleteMutation.mutate(log.log_id)}>✕</button>
                </div>
              </div>
              {log.show_date && (
                <div className="log-show-info">
                  {log.show_date} {log.show_time} · {log.venue}
                </div>
              )}
              {log.cast && <div className="log-cast">{log.cast}</div>}
              <div className="log-footer">
                <span className={`rating ${log.rating ? 'rated' : 'unrated'}`}>
                  {stars(log.rating)}
                </span>
                {log.memo && <p className="memo">{log.memo}</p>}
              </div>
            </div>
          ))
        )}
      </div>

      {/* 수정 모달 */}
      {editingLog && (
        <div className="modal-overlay" onClick={() => setEditingLog(null)}>
          <div className="modal" onClick={e => e.stopPropagation()}>
            <div className="modal-header">
              <h2>{editingLog.production} 수정</h2>
              <button onClick={() => setEditingLog(null)}>✕</button>
            </div>

            <div className="modal-body">
              {/* 기본 정보 */}
              <div className="form-grid">
                <div className="form-field">
                  <label>상태</label>
                  <select value={editForm.status}
                    onChange={e => setEditForm(p => ({ ...p, status: e.target.value }))}>
                    <option value="planned">관람 예정</option>
                    <option value="watched">관람 완료</option>
                    <option value="reviewed">후기 작성</option>
                  </select>
                </div>
                <div className="form-field">
                  <label>관람일</label>
                  <input type="date" value={editForm.viewed_at}
                    onChange={e => setEditForm(p => ({ ...p, viewed_at: e.target.value }))} />
                </div>
                <div className="form-field">
                  <label>평점</label>
                  <div className="star-input">
                    {[1,2,3,4,5].map(n => (
                      <button key={n}
                        className={editForm.rating >= n ? 'star active' : 'star'}
                        onClick={() => setEditForm(p => ({
                          ...p, rating: p.rating === n ? '' : n
                        }))}>★</button>
                    ))}
                  </div>
                </div>
                <div className="form-field full">
                  <label>후기</label>
                  <textarea value={editForm.memo}
                    onChange={e => setEditForm(p => ({ ...p, memo: e.target.value }))}
                    rows={3} />
                </div>
              </div>

              {/* 출연진 수정 */}
              {editingLog.show_id && (
                <div className="edit-section">
                  <label>출연진</label>
                  <div className="edit-castings">
                    {editCastings.map((c, i) => (
                      <div key={i} className="casting-chip">
                        <span>{c.actor_name}</span>
                        {c.role && <span className="role">({c.role})</span>}
                        <button onClick={() => setEditCastings(
                          prev => prev.filter((_, j) => j !== i)
                        )}>✕</button>
                      </div>
                    ))}
                  </div>
                  <div className="actor-add-row">
                    <input placeholder="배우 이름 검색 후 Enter"
                      value={editActorSearch}
                      onChange={e => setEditActorSearch(e.target.value)}
                      onKeyDown={async e => {
                        if (e.key === 'Enter' && editActorSearch.trim()) {
                          try {
                            const result = await searchActorByName(editActorSearch)
                            setEditActorResult(Array.isArray(result) ? result : [result])
                          } catch { setEditActorResult([]) }
                        }
                      }} />
                  </div>
                  {editActorResult && (
                    <div className="actor-search-result">
                      {editActorResult.length === 0 ? (
                        <p className="empty">검색 결과 없음</p>
                      ) : editActorResult.map(actor => (
                        <button key={actor.id} className="actor-result-item"
                          onClick={() => {
                            const role = prompt(`${actor.name}의 역할`) || ''
                            setEditCastings(prev => {
                              if (prev.some(c => c.actor_name === actor.name)) return prev
                              return [...prev, { actor_id: actor.id, actor_name: actor.name, role }]
                            })
                            setEditActorSearch('')
                            setEditActorResult(null)
                          }}>
                          {actor.name}
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {/* 태그 수정 */}
              <div className="edit-section">
                <label>태그</label>
                <div className="tag-list" style={{ marginBottom: 8 }}>
                  {editTags.map((tag, i) => (
                    <button key={i} className="tag-chip selected"
                      onClick={() => setEditTags(prev => prev.filter((_, j) => j !== i))}>
                      {tag.value} ✕
                    </button>
                  ))}
                </div>
                <div className="official-tag-picker">
                  {Object.entries(officialTagsForEdit).map(([cat, values]) => (
                    <div key={cat} className="tag-category-row">
                      <span className="tag-cat-label">{cat}</span>
                      <div className="tag-list">
                        {values.map(val => {
                          const isSelected = editTags.some(t => t.value === val)
                          return (
                            <button key={val}
                              className={`tag-chip ${isSelected ? 'selected' : 'suggested'}`}
                              onClick={() => {
                                if (isSelected) {
                                  setEditTags(prev => prev.filter(t => t.value !== val))
                                } else {
                                  setEditTags(prev => [...prev, {
                                    category: cat, value: val, source: 'official'
                                  }])
                                }
                              }}>
                              {isSelected ? `${val} ✕` : `+ ${val}`}
                            </button>
                          )
                        })}
                      </div>
                    </div>
                  ))}
                </div>
                <div className="tag-custom-input" style={{ marginTop: 8 }}>
                  <input placeholder="태그 직접 입력" value={editCustomTag}
                    onChange={e => setEditCustomTag(e.target.value)}
                    onKeyDown={e => {
                      if (e.key === 'Enter' && editCustomTag.trim()) {
                        setEditTags(prev => [...prev, {
                          category: '기타', value: editCustomTag.trim(), source: 'user'
                        }])
                        setEditCustomTag('')
                      }
                    }} />
                  <button onClick={() => {
                    if (editCustomTag.trim()) {
                      setEditTags(prev => [...prev, {
                        category: '기타', value: editCustomTag.trim(), source: 'user'
                      }])
                      setEditCustomTag('')
                    }
                  }}>+ 추가</button>
                </div>
              </div>
            </div>

            <div className="form-actions">
              <button className="btn-submit" onClick={async () => {
                await updateViewingLog(editingLog.log_id, {
                  ...editForm,
                  tags: editTags,
                })
                if (editingLog.show_id) {
                  const validCastings = editCastings.filter(c => c.actor_id)
                  if (validCastings.length > 0) {
                    await updateShowCastings(editingLog.show_id, validCastings)
                  }
                }
                queryClient.invalidateQueries(['viewingLogs'])
                setEditingLog(null)
              }}>저장</button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
