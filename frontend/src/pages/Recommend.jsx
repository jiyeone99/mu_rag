import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { getRecommendations } from '../api'
import './Recommend.css'

export default function Recommend() {
  const [topN, setTopN] = useState(3)
  const [enabled, setEnabled] = useState(false)

  const { data, isLoading, refetch } = useQuery({
    queryKey: ['recommendations', topN],
    queryFn: () => getRecommendations(topN),
    enabled,
  })

  const handleFetch = () => {
    setEnabled(true)
    refetch()
  }

  const profileEntries = data?.user_profile
    ? Object.entries(data.user_profile).sort((a, b) => b[1] - a[1])
    : []

  return (
    <div className="recommend">
      <h1 className="page-title">추천</h1>

      <section className="recommend-controls">
        <p className="desc">관람 이력을 바탕으로 취향에 맞는 작품을 추천해드립니다.</p>
        <div className="control-row">
          <label>추천 수</label>
          <div className="topn-buttons">
            {[1, 3, 5].map(n => (
              <button
                key={n}
                className={topN === n ? 'topn-btn active' : 'topn-btn'}
                onClick={() => setTopN(n)}
              >{n}개</button>
            ))}
          </div>
          <button className="btn-recommend" onClick={handleFetch} disabled={isLoading}>
            {isLoading ? '분석 중...' : '추천 받기'}
          </button>
        </div>
      </section>

      {isLoading && (
        <div className="loading">
          <div className="spinner" />
          <p>관람 이력을 분석하고 있습니다...</p>
        </div>
      )}

      {data && !isLoading && (
        <>
          {/* 취향 프로파일 */}
          <section className="profile-section">
            <h2>내 취향 프로파일</h2>
            <div className="tag-profile">
              {profileEntries.map(([tag, weight]) => (
                <div key={tag} className="tag-bar">
                  <span className="tag-name">{tag}</span>
                  <div className="bar-track">
                    <div
                      className="bar-fill"
                      style={{ width: `${Math.round(weight * 100)}%` }}
                    />
                  </div>
                  <span className="tag-pct">{Math.round(weight * 100)}%</span>
                </div>
              ))}
            </div>
          </section>

          {/* 추천 작품 */}
          <section className="rec-section">
            <h2>추천 작품</h2>
            <div className="rec-list">
              {data.recommendations.map((rec, i) => (
                <div key={rec.production_id} className="rec-card">
                  <div className="rec-rank">#{i + 1}</div>
                  <div className="rec-body">
                    <div className="rec-header">
                      <span className="rec-title">{rec.title}</span>
                      <span className="rec-score">유사도 {Math.round(rec.score * 100)}%</span>
                    </div>
                    <div className="rec-meta">
                      {rec.venue} · {rec.run_start} ~ {rec.run_end}
                    </div>
                    <div className="rec-tags">
                      {rec.tags.map(tag => (
                        <span key={tag} className="rec-tag">{tag}</span>
                      ))}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </section>

          {/* LLM 추천 이유 */}
          <section className="reason-section">
            <h2>추천 이유</h2>
            <div className="reason-text">
              {data.reason
                .replace(/\*\*/g, '')
                .replace(/##/g, '')
                .split('\n')
                .filter(l => l.trim())
                .map((line, i) => <p key={i}>{line}</p>)
              }
            </div>
          </section>
        </>
      )}
    </div>
  )
}