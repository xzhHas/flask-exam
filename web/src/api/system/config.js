// 简化实现：后端未提供配置接口，这里返回空值以满足编译
export function getConfigKey(key) {
  return Promise.resolve({ code: 200, data: null })
}

