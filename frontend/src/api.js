import axios from 'axios'

const api = axios.create({ baseURL: 'http://localhost:8000' })

// 공연
export const getProductions = () => api.get('/productions/').then(r => r.data)
export const getProduction = (id) => api.get(`/productions/${id}`).then(r => r.data)

// 배우
export const searchActor = (name) => api.get(`/actors/search?name=${name}`).then(r => r.data)
export const getActorSchedule = (id, params) =>
  api.get(`/actors/${id}/schedule`, { params }).then(r => r.data)

// 공연 회차
export const getShowCastings = (showId) =>
  api.get(`/shows/${showId}/castings`).then(r => r.data)

export const getShowsByProduction = (productionId) =>
  api.get(`/shows/?production_id=${productionId}`).then(r => r.data)

export const getShowDetail = (showId) =>
  api.get(`/shows/${showId}/detail`).then(r => r.data)

// 관람 기록
export const extractTags = (reviewText) =>
  api.post('/tags/extract', { review_text: reviewText }).then(r => r.data)
export const getViewingLogs = () => api.get('/viewing-logs/').then(r => r.data)
export const createViewingLog = (data) => api.post('/viewing-logs/', data).then(r => r.data)
export const deleteViewingLog = (id) => api.delete(`/viewing-logs/${id}`).then(r => r.data)

export const getViewingLogsByStatus = (status) =>
  api.get(`/viewing-logs/${status ? `?status=${status}` : ''}`).then(r => r.data)

export const updateViewingLog = (id, data) =>
  api.patch(`/viewing-logs/${id}`, data).then(r => r.data)

export const getProductionPeriod = (productionId) =>
  api.get(`/shows/production/${productionId}/period`).then(r => r.data)

export const createManualShow = (data) =>
  api.post('/shows/manual', data).then(r => r.data)

export const searchActorByName = (name) =>
  api.get(`/actors/search?name=${name}`).then(r => r.data)

export const getActorsByProduction = (productionId) =>
  api.get(`/actors/by-production/${productionId}`).then(r => r.data)

// 없으면 전체 배우 목록 fallback
export const getAllActors = () =>
  api.get('/actors/').then(r => r.data)

export const getShowCastingsById = (showId) =>
  api.get(`/shows/${showId}/castings`).then(r => r.data)

export const updateShowCastings = (showId, castings) =>
  api.post(`/shows/${showId}/castings/bulk`, { castings }).then(r => r.data)

// 태그
export const getOfficialTags = () => api.get('/tags/official').then(r => r.data)
export const getProductionTags = (id) => api.get(`/tags/production/${id}`).then(r => r.data)
export const getRecommendations = (topN = 3) =>
  api.get(`/tags/recommend?top_n=${topN}`).then(r => r.data)

// RAG
export const askRag = (query) =>
  api.post('/rag/ask', { query }).then(r => r.data)