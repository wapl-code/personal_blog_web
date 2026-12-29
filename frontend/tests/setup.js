// Node 25 起自带的 localStorage 会遮住 jsdom 的实现，未指定存储文件时不可用。
// 测试统一使用内存版本，各 Node 版本表现一致。
class MemoryStorage {
  #items = new Map()
  get length() {
    return this.#items.size
  }
  key(index) {
    return [...this.#items.keys()][index] ?? null
  }
  getItem(key) {
    return this.#items.get(String(key)) ?? null
  }
  setItem(key, value) {
    this.#items.set(String(key), String(value))
  }
  removeItem(key) {
    this.#items.delete(String(key))
  }
  clear() {
    this.#items.clear()
  }
}

for (const name of ['localStorage', 'sessionStorage']) {
  const value = new MemoryStorage()
  for (const target of new Set([globalThis, window])) {
    Object.defineProperty(target, name, { value, configurable: true, writable: true })
  }
}
