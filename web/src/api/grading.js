import request from "@/utils/request";

export function listGrading(query) {
  return request({
    url: "/admin/grading/list",
    method: "get",
    params: query,
  });
}

export function getSubmission(id) {
  return request({
    url: `/submission/${id}`,
    method: "get",
  });
}

export function gradeSubmission(id, data) {
  return request({
    url: `/admin/grading/${id}`,
    method: "post",
    data: data,
  });
}
