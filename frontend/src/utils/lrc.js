export function parseLrc(value) {
  if (!value) return []
  const lines = []
  for (const rawLine of String(value).split(/\r?\n/)) {
    const matches = [
      ...rawLine.matchAll(/\[(\d{1,3}):(\d{2})(?:[.:](\d{1,3}))?\]/g)
    ]
    if (!matches.length) continue
    const text = rawLine.replace(/\[[^\]]*\]/g, '').trim()
    if (!text) continue
    for (const match of matches) {
      const minutes = Number(match[1])
      const seconds = Number(match[2])
      const fraction = (match[3] || '').padEnd(3, '0').slice(0, 3)
      lines.push({
        time: minutes * 60 + seconds + Number(fraction) / 1000,
        text
      })
    }
  }
  return lines.sort((a, b) => a.time - b.time)
}

export function findLyricIndex(lines, currentTime) {
  let active = -1
  for (let index = 0; index < lines.length; index += 1) {
    if (lines[index].time <= currentTime + 0.05) {
      active = index
    } else {
      break
    }
  }
  return active
}
