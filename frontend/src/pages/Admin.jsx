import { useState } from 'react'
import axios from 'axios'
import './Admin.css'

const api = axios.create({ baseURL: 'http://localhost:8000' })

export default function Admin() {
  const [query, setQuery] = useState('')
  const [parsed, setParsed] = useState(null)
  const [isLoading, setIsLoading] = useState(false)
  const [isSaving, setIsSaving] = useState(false)
  const [saveResult, setSaveResult] = useState(null)
  const [newActorName, setNewActorName] = useState('')
  const [newActorRole, setNewActorRole] = useState('')


  // 배우 삭제
  const removeActor = (index) => {
    setParsed(prev => ({
        ...prev,
        actors: prev.actors.filter((_, i) => i !== index)
    }))
  }

    // 배우 추가
  const addActor = () => {
    if (!newActorName.trim()) return
    setParsed(prev => ({
        ...prev,
        actors: [...(prev.actors || []), {
        name: newActorName.trim(),
        role: newActorRole.trim() || null
        }]
    }))
    setNewActorName('')
    setNewActorRole('')
  }

  // 배우 역할 수정
  const updateActorRole = (index, role) => {
    setParsed(prev => ({
        ...prev,
        actors: prev.actors.map((a, i) => i === index ? { ...a, role } : a)
    }))
  }

  const handleParse = async () => {
    if (!query.trim()) return
    setIsLoading(true)
    setParsed(null)
    setSaveResult(null)
    try {
      const res = await api.post('/admin/parse', { query })
      setParsed(res.data)
    } catch (e) {
      setParsed({ error: '파싱 실패' })
    } finally {
      setIsLoading(false)
    }
  }

  const handleSave = async () => {
    if (!parsed || parsed.error) return
    setIsSaving(true)
    try {
      const res = await api.post('/admin/save', { data: parsed })
      setSaveResult(res.data)
    } catch (e) {
      setSaveResult({ errors: ['저장 실패'] })
    } finally {
      setIsSaving(false)
    }
  }

  const updateField = (field, value) => {
    setParsed(prev => ({ ...prev, [field]: value }))
  }

  return (
    <div className="admin">
      <h1 className="page-title">데이터 관리</h1>

      {/* 검색 */}
      <section className="admin-section">
        <h2>웹 검색으로 공연 정보 가져오기</h2>
        <div className="search-row">
          <input
            value={query}
            onChange={e => setQuery(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && handleParse()}
            placeholder="예: 팬텀 뮤지컬 2025 캐스팅"
          />
          <button onClick={handleParse} disabled={isLoading}>
            {isLoading ? '검색 중...' : '검색 및 파싱'}
          </button>
        </div>
      </section>

      {/* 파싱 결과 확인/수정 */}
      {parsed && !parsed.error && (
        <section className="admin-section">
          <h2>파싱 결과 확인 및 수정</h2>

          <div className="form-grid">
            <div className="form-field">
              <label>제목</label>
              <input value={parsed.title || ''}
                onChange={e => updateField('title', e.target.value)} />
            </div>
            <div className="form-field">
              <label>카테고리</label>
              <input value={parsed.category || ''}
                onChange={e => updateField('category', e.target.value)} />
            </div>
            <div className="form-field">
              <label>공연장</label>
              <input value={parsed.venue || ''}
                onChange={e => updateField('venue', e.target.value)} />
            </div>
            <div className="form-field">
              <label>공연 시작일</label>
              <input value={parsed.run_start || ''}
                onChange={e => updateField('run_start', e.target.value)} />
            </div>
            <div className="form-field">
              <label>공연 종료일</label>
              <input value={parsed.run_end || ''}
                onChange={e => updateField('run_end', e.target.value)} />
            </div>
            <div className="form-field full">
              <label>시놉시스</label>
              <textarea value={parsed.synopsis || ''}
                onChange={e => updateField('synopsis', e.target.value)}
                rows={3} />
            </div>
          </div>

          {/* 배우 목록 */}
            <div className="parsed-section">
            <h3>배우 ({parsed.actors?.length || 0}명)</h3>
            <div className="actor-list">
                {parsed.actors?.map((a, i) => (
                <div key={i} className="actor-edit-row">
                    <span className="actor-name">{a.name}</span>
                    <input
                    className="actor-role-input"
                    value={a.role || ''}
                    onChange={e => updateActorRole(i, e.target.value)}
                    placeholder="역할 (선택)"
                    />
                    <button className="btn-remove" onClick={() => removeActor(i)}>✕</button>
                </div>
                ))}
            </div>

            {/* 배우 직접 추가 */}
            <div className="actor-add-row">
                <input
                className="actor-name-input"
                value={newActorName}
                onChange={e => setNewActorName(e.target.value)}
                onKeyDown={e => e.key === 'Enter' && addActor()}
                placeholder="배우 이름"
                />
                <input
                className="actor-role-input"
                value={newActorRole}
                onChange={e => setNewActorRole(e.target.value)}
                onKeyDown={e => e.key === 'Enter' && addActor()}
                placeholder="역할 (선택)"
                />
                <button className="btn-add-actor" onClick={addActor}>+ 추가</button>
            </div>
            </div>

          {/* 회차 정보 */}
          <div className="parsed-section">
            <h3>회차 ({parsed.shows?.length || 0}개)</h3>
            {parsed.shows?.length === 0 ? (
              <p className="empty">회차 정보 없음 (공연 기간만 저장됩니다)</p>
            ) : (
              <div className="show-list">
                {parsed.shows?.slice(0, 5).map((s, i) => (
                  <div key={i} className="show-item">
                    <span className="show-date">{s.show_date}</span>
                    <span className="show-time">{s.show_time}</span>
                    <span className="show-cast">
                      {s.castings?.map(c => `${c.actor_name}(${c.role})`).join(', ') || '캐스팅 미정'}
                    </span>
                  </div>
                ))}
                {parsed.shows?.length > 5 && (
                  <p className="more">외 {parsed.shows.length - 5}개 회차...</p>
                )}
              </div>
            )}
          </div>

          {/* 출처 */}
          {parsed._raw_sources?.length > 0 && (
            <div className="parsed-section">
              <h3>출처</h3>
              <div className="source-list">
                {parsed._raw_sources.map((url, i) => (
                  <a key={i} href={url} target="_blank" rel="noreferrer"
                    className="source-link">{url}</a>
                ))}
              </div>
            </div>
          )}

          <div className="form-actions">
            <button className="btn-save" onClick={handleSave} disabled={isSaving}>
              {isSaving ? '저장 중...' : 'DB에 저장'}
            </button>
          </div>
        </section>
      )}

      {parsed?.error && (
        <div className="error-box">{parsed.error}</div>
      )}

      {/* 저장 결과 */}
      {saveResult && (
        <section className="admin-section">
          <h2>저장 결과</h2>
          <div className="save-result">
            {saveResult.created?.length > 0 && (
              <div className="result-group created">
                <h3>✅ 새로 저장 ({saveResult.created.length})</h3>
                {saveResult.created.map((item, i) => <p key={i}>{item}</p>)}
              </div>
            )}
            {saveResult.updated?.length > 0 && (
              <div className="result-group updated">
                <h3>🔄 업데이트 ({saveResult.updated.length})</h3>
                {saveResult.updated.map((item, i) => <p key={i}>{item}</p>)}
              </div>
            )}
            {saveResult.skipped?.length > 0 && (
              <div className="result-group skipped">
                <h3>⏭ 스킵 ({saveResult.skipped.length})</h3>
                {saveResult.skipped.map((item, i) => <p key={i}>{item}</p>)}
              </div>
            )}
            {saveResult.errors?.length > 0 && (
              <div className="result-group errors">
                <h3>❌ 오류 ({saveResult.errors.length})</h3>
                {saveResult.errors.map((item, i) => <p key={i}>{item}</p>)}
              </div>
            )}
          </div>
        </section>
      )}
    </div>
  )
}