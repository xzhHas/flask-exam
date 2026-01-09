import request from "@/utils/request";

// 查询用户类型列表
export function listUserType(query) {
  return request({
    url: "/system/usertype/list",
    method: "get",
    params: query,
  });
}

// 新增用户类型
export function addUserType(data) {
  return request({
    url: "/system/usertype",
    method: "post",
    data: data,
  });
}

// 修改用户类型
export function updateUserType(data) {
  return request({
    url: "/system/usertype",
    method: "put",
    data: data,
  });
}

// 删除用户类型
export function delUserType(typeId) {
  return request({
    url: "/system/usertype/" + typeId,
    method: "delete",
  });
}
