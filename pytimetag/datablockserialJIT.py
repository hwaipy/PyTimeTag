import numba
import numpy as np


@numba.njit(parallel=True, cache=True)
def serializeJIT(contents, fineness):
  # Schedule independent sections, even if most events are in one channel.
  tasks = [(ch, start) for ch in range(len(contents))
           for start in range(0, len(contents[ch]), fineness)]
  sections = [np.empty(0, np.int8) for _ in tasks]
  for i in numba.prange(len(tasks)):
    ch, start = tasks[i]
    data = contents[ch]
    sections[i] = serializeSectionJIT(data, start, min(start + fineness, len(data)))

  result = [[np.empty(0, np.int8)] for _ in contents]
  sizes = [[0] for _ in contents]
  offset = 0
  for ch in range(len(contents)):
    n = len(contents[ch])
    count = (n + fineness - 1) // fineness
    if count:
      result[ch] = sections[offset:offset + count]
      sizes[ch] = [min(fineness, n - j * fineness) for j in range(count)]
      offset += count
  return result, sizes


@numba.njit(cache=True)
def serializeSectionJIT(data, begin, end):
  head = data[begin]
  buffer = np.zeros((end - begin) * 8, dtype='int8')
  for i in range(8):
    buffer[7 - i] = (head & 0xFF)
    head >>= 8
  unitSize = 15
  unit = np.zeros(16, dtype='int8')
  hasHalfByte = False
  halfByte = 0
  pBuffer = 8
  i = begin
  while (i < end - 1):
    a, b = data[i], data[i + 1]
    distance = np.uint64(max(a, b)) - np.uint64(min(a, b))
    if distance > np.uint64(10**16):
      return np.zeros(0, dtype='int8')
    delta = b - a
    i += 1
    value = delta
    length = 0
    valueBase = 0 if delta >= 0 else -1
    for j in range(unitSize):
      unit[unitSize - length] = value & 0xf
      value >>= 4
      length += 1
      if value == valueBase and not ((unit[unitSize - length + 1] & 0x8) == (0x8 if delta >= 0 else 0x0)):
        break
    unit[unitSize - length] = length
    p = 0
    while p <= length:
      if hasHalfByte:
        buffer[pBuffer] = ((halfByte << 4) | unit[unitSize - length + p])
        pBuffer += 1
      else:
        halfByte = unit[unitSize - length + p]
      hasHalfByte = not hasHalfByte
      p += 1
  if hasHalfByte:
    buffer[pBuffer] = (halfByte << 4)
    pBuffer += 1
  return buffer[:pBuffer]


@numba.njit(parallel=True, cache=True)
def deserializeJIT(contents):
  # Derive counts from the payload. Legacy V1 size hints may be missing.
  tasks = [(ch, j) for ch in range(len(contents)) for j in range(len(contents[ch]))]
  sections = [np.empty(0, np.int64) for _ in tasks]
  for i in numba.prange(len(tasks)):
    channel_id, section_id = tasks[i]
    data = contents[channel_id][section_id]
    # A V1 delta takes at least one byte, including its length nibble.
    buf = np.empty(max(0, len(data) - 7), np.int64)
    used = deserializeSectionJIT(data, buf, 0)
    sections[i] = buf[:used] if used >= 0 else np.empty(0, np.int64)
  for idx in range(len(tasks)):
    c, part = tasks[idx]
    if len(contents[c][part]) and not len(sections[idx]):
      raise ValueError("Truncated V1 section")
  result = [np.empty(0, np.int64) for _ in contents]
  start = 0
  for ch in range(len(contents)):
    end = start + len(contents[ch])
    size = sum([len(sections[j]) for j in range(start, end)])
    channel = np.empty(size, np.int64)
    pos = 0
    for j in range(start, end):
      count = len(sections[j])
      channel[pos:pos+count] = sections[j]
      pos += count
    result[ch] = channel
    start = end
  return result


@numba.njit(cache=True)
def deserializeSectionJIT(data, buffer, pBuffer):
  if 0 < len(data) < 8:
    return -1
  if len(data) > 0:
    offset = 0
    offset += data[0]
    if data[0] < 0: offset += 256
    for i in range(7):
      offset <<= 8
      offset += data[i + 1]
      if data[i + 1] < 0: offset += 256
    if pBuffer >= len(buffer): return -1
    buffer[pBuffer] = offset
    pBuffer += 1
    previous = offset

    positionC = 8
    pre = 1

    def hasNext():
      return positionC < len(data)

    def getNext(pre):
      nonlocal positionC
      b = data[positionC]
      if pre:
        return (b >> 4) & 0x0f
      else:
        positionC += 1
        return b & 0x0f

    while (hasNext()):
      length = getNext(pre) - 1
      pre = 1 - pre
      if length >= 0:
        if length + 1 > 2 * (len(data) - positionC) - (1 - pre):
          return -1
        value = (getNext(pre) & 0xf)
        pre = 1 - pre
        if (value & 0x8) == 0x8:
          value |= -16
        while length > 0:
          value <<= 4
          value |= (getNext(pre) & 0xf)
          pre = 1 - pre
          length -= 1
        previous += value
        if pBuffer >= len(buffer): return -1
        buffer[pBuffer] = previous
        pBuffer += 1
  return pBuffer


@numba.njit(parallel=True, cache=True)
def deserializeIntoJIT(sources, targets):
  # All target slices are disjoint. Check counts before exposing any result.
  used = np.empty(len(sources), np.int64)
  for idx in numba.prange(len(sources)):
    i = np.int64(idx)
    used[i] = deserializeSectionJIT(sources[i], targets[i], 0)
  for i in range(len(sources)):
    if used[i] != len(targets[i]):
      return False
  return True
