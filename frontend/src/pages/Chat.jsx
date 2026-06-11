import { useState, useRef, useEffect } from 'react'
import { askRag } from '../api'
import './Chat.css'

const EXAMPLE_QUERIES = [
  "프랑켄슈타인 공연 정보 알려줘",
  "박은태와 전동석이 같이 한 공연이 뭐가 있어?",
  "하데스타운은 어떤 작품이야?",
  "박은태 공연 중 유준상 빼고 알려줘",
]

export default function Chat() {
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      content: '안녕하세요! 뮤지컬/연극 정보를 도와드리는 AI입니다.\n공연 정보, 배우 스케줄, 페어 조합 등 무엇이든 물어보세요.',
      mode: null,
    }
  ])
  const [input, setInput] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const bottomRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const send = async (query) => {
    if (!query.trim() || isLoading) return
    const userMsg = { role: 'user', content: query }
    setMessages(prev => [...prev, userMsg])
    setInput('')
    setIsLoading(true)

    try {
      const data = await askRag(query)
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: data.answer,
        mode: data.mode,
        sources: data.sources,
        web_sources: data.web_sources,
        include_actors: data.include_actors,
        exclude_actors: data.exclude_actors,
        not_in_db: data.not_in_db,      // 이 줄 있는지 확인
        matched_shows: data.matched_shows,
    }])
    } catch (e) {
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: '오류가 발생했습니다. 잠시 후 다시 시도해주세요.',
        mode: null,
      }])
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <div className="chat">
      <h1 className="page-title">AI 채팅</h1>

      {/* 예시 질문 */}
      <div className="example-queries">
        {EXAMPLE_QUERIES.map((q, i) => (
          <button key={i} className="example-btn" onClick={() => send(q)}>
            {q}
          </button>
        ))}
      </div>

      {/* 메시지 목록 */}
      <div className="messages">
        {messages.map((msg, i) => (
          <div key={i} className={`message ${msg.role}`}>
            {msg.role === 'assistant' && (
              <div className="avatar">🎭</div>
            )}
            <div className="bubble">
              <div className="bubble-text">
                {msg.content.split('\n').map((line, j) => (
                  <p key={j}>{line}</p>
                ))}
              </div>

              {/* 메타 정보 */}
              {msg.mode === 'actor_search' && (
                <div className="msg-meta">
                    {msg.include_actors?.length > 0 && (
                    <span className="meta-tag include">
                        포함: {msg.include_actors.join(', ')}
                    </span>
                    )}
                    {msg.exclude_actors?.length > 0 && (
                    <span className="meta-tag exclude">
                        제외: {msg.exclude_actors.join(', ')}
                    </span>
                    )}
                    {msg.not_in_db?.length > 0 && (
                    <span className="meta-tag not-in-db">
                        미등록: {msg.not_in_db.join(', ')}
                    </span>
                    )}
                    {msg.matched_shows != null && (
                    <span className="meta-tag count">
                        {msg.matched_shows}개 회차
                    </span>
                    )}
                </div>
            )}
              {msg.mode === 'rag_search' && msg.sources?.length > 0 && (
                <div className="msg-meta">
                  <span className="meta-tag source">
                    참고: {[...new Set(msg.sources)].join(', ')}
                  </span>
                </div>
              )}
              {msg.mode === 'rag_search' && (
                <div className="msg-meta">
                    {msg.sources?.length > 0 && (
                    <span className="meta-tag source">
                        DB: {[...new Set(msg.sources)].join(', ')}
                    </span>
                    )}
                    {msg.web_sources?.length > 0 && (
                    <span className="meta-tag web-source">
                        🌐 웹 검색 {msg.web_sources.length}건
                    </span>
                    )}
                </div>
                )}
            </div>
          </div>
        ))}

        {isLoading && (
          <div className="message assistant">
            <div className="avatar">🎭</div>
            <div className="bubble loading-bubble">
              <span /><span /><span />
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* 입력창 */}
      <div className="input-row">
        <input
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && !e.shiftKey && send(input)}
          placeholder="공연 정보, 배우 스케줄, 페어 조합 등을 물어보세요"
          disabled={isLoading}
        />
        <button onClick={() => send(input)} disabled={isLoading || !input.trim()}>
          전송
        </button>
      </div>
    </div>
  )
}