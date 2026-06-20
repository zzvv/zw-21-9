import request from './request.js'

export function listEnrollments(params) {
  return request.get('/enrollments', { params })
}

export function getEnrollment(id) {
  return request.get(`/enrollments/${id}`)
}

export function createEnrollment(data) {
  return request.post('/enrollments', data)
}

export function consumeLesson(id) {
  return request.post(`/enrollments/${id}/consume`)
}

export function cancelEnrollment(id) {
  return request.post(`/enrollments/${id}/cancel`)
}

export function changeEnrollmentStatus(id, data) {
  return request.post(`/enrollments/${id}/status`, data)
}
