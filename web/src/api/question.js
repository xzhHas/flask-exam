import request from "@/utils/request";

export function listQuestion(query) {
  return request({
    url: "/question/list",
    method: "get",
    params: query,
  });
}

export function addQuestion(data) {
  return request({
    url: "/question",
    method: "post",
    data: data,
  });
}

export function updateQuestion(data) {
  return request({
    url: `/question/${data.id}`,
    method: "put",
    data: data,
  });
}

export function delQuestion(id) {
  return request({
    url: `/question/${id}`,
    method: "delete",
  });
}
