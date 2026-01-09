// 简化实现：后端未提供字典接口，这里返回空数据以满足编译
export function getDicts(dictType) {
  return Promise.resolve({ code: 200, data: [] })
}

