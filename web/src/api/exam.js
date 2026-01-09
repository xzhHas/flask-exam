import request from "@/utils/request";

export function listExam(query) {
  return request({
    url: "/exam/list",
    method: "get",
    params: query,
  });
}

export function getExam(id) {
  return request({
    url: `/exam/${id}`,
    method: "get",
  });
}

export function getExamDetail(id) {
  return request({
    url: `/exam/${id}/detail`,
    method: "get",
  });
}

export function addExam(data) {
  return request({
    url: "/exam",
    method: "post",
    data: data,
  });
}

export function updateExam(data) {
  return request({
    url: `/exam/${data.id}`,
    method: "put",
    data: data,
  });
}

export function publishExam(id) {
  return request({
    url: `/exam/${id}/publish`,
    method: "post",
  });
}

export function delExam(id) {
  return request({
    url: `/exam/${id}`,
    method: "delete",
  });
}

export function getExamStats(id) {
  return request({
    url: `/exam/${id}/stats`,
    method: "get",
  });
}

export function listExamSubmissions(id, query) {
  return request({
    url: `/admin/exam/${id}/submissions`,
    method: "get",
    params: query || {},
  });
}

export function takeExam(id) {
  return request({
    url: `/exam/${id}/start`,
    method: "post",
  });
}

export function saveAnswer(data) {
  return request({
    url: "/exam/submit-answer",
    method: "post",
    data: data,
  });
}

export function submitExam(id, data) {
  return request({
    url: `/exam/${id}/finish`,
    method: "post",
    data: data,
  });
}

export function getMyHistory(userId) {
  return request({
    url: "/history",
    method: "get",
    params: userId ? { userId } : {},
  });
}

export function addExamQuestion(data) {
  return request({
    url: "/exam/question",
    method: "post",
    data: data,
  });
}

export function removeExamQuestion(examId, questionId) {
  return request({
    url: `/exam/${examId}/question/${questionId}`,
    method: "delete",
  });
}

export function getSubmission(id) {
  return request({
    url: `/submission/${id}`,
    method: "get",
  });
}
