import unittest

import msgpack
import numba
import numpy as np

from pytimetag import DataBlock, DataBlockSerializer


class DataBlockCodecsTest(unittest.TestCase):
  formats = ({'protocol': 'v1'}, {'codec': 'rice'}, {'codec': 'arithmetic'})

  def block(self, channels):
    return DataBlock.create(channels, 1234.5, -100, 10**15, 16e-12)

  def assertBlockEqual(self, before, after):
    for field in ('creationTime', 'resolution', 'dataTimeBegin', 'dataTimeEnd', 'sizes'):
      self.assertEqual(getattr(before, field), getattr(after, field))
    self.assertEqual(len(before.content), len(after.content))
    for a, b in zip(before.content, after.content):
      self.assertEqual(b.dtype, np.dtype('int64'))
      np.testing.assert_array_equal(a, b)

  def testDefaultAndExplicitSelection(self):
    block = self.block([[0, 1, 3, 6], []])
    raw = block.serialize()
    self.assertEqual(raw, block.serialize('v2', codec='rice'))
    self.assertEqual(raw, block.serialize(DataBlock.PROTOCOL_V2))
    self.assertEqual(block.serialize('v1'), block.serialize(DataBlock.PROTOCOL_V1))
    header = msgpack.unpackb(raw)
    self.assertEqual(header['Format'], 'DataBlock_V2')
    self.assertEqual(header['Codec'], 'rice')
    # k=1, codes 11 010 011, no padding.
    self.assertEqual(header['Content'][0][0], bytes.fromhex('00000004 01 0000000000000000 01 d3'))
    arithmetic = msgpack.unpackb(block.serialize(codec='arithmetic'))
    self.assertEqual(arithmetic['Codec'], 'arithmetic')
    # All nine high bytes are zero. Eight normalizations and five final shifts
    # yield 13 zeros between the initial timestamp and the three literal bytes.
    expected = bytes.fromhex('00000004 01') + bytes(8 + 13) + bytes([1, 2, 3])
    self.assertEqual(arithmetic['Content'][0][0], expected)

  def testOriginalV1WireFormatWithoutHints(self):
    block = self.block([[0, -1, -8, -17, -145, -274], []])
    packet = msgpack.unpackb(block.serialize('v1'))
    self.assertNotIn('Codec', packet)
    self.assertEqual(packet['Format'], 'DataBlock_V1')
    self.assertEqual(packet['Content'], [[bytes.fromhex('0000000000000000 1f192f72803f7f')], []])
    del packet['ContentSerializedSizeSugggestion']
    self.assertBlockEqual(block, DataBlock.deserialize(msgpack.packb(packet)))

  def testSectionsAndAdaptiveModelRescaling(self):
    # Cover partial sections, exact boundaries and frequency rescaling at 65536.
    rng = np.random.default_rng(42)
    block = self.block([np.zeros(100000, np.int64), [],
                        rng.integers(0, 2**30, 200001, dtype=np.int64).cumsum(), [-2]])
    for options in self.formats:
      with self.subTest(**options):
        data = block.serialize(**options)
        packet = msgpack.unpackb(data)
        self.assertEqual(packet['ContentSerializedSizeSugggestion'], [[100000], [], [100000, 100000, 1], [1]])
        self.assertBlockEqual(block, DataBlock.deserialize(data))

  def testEmptyReleasedAndSingleEvent(self):
    for options in self.formats:
      for channels in ([], [[], []], [[], [-42], [2**63 - 1]]):
        with self.subTest(options=options, channels=channels):
          block = self.block(channels)
          self.assertBlockEqual(block, DataBlock.deserialize(block.serialize(**options)))
          block.release()
          after = DataBlock.deserialize(block.serialize(**options))
          self.assertTrue(after.isReleased())
          self.assertEqual(block.sizes, after.sizes)

  def testWideAndDescendingDeltas(self):
    low, high = -2**63, 2**63 - 1
    block = self.block([[low, high], [high, low], [0, 2**32], [7, 4, 4],
                        [low, low, low+2**32-1], [high-2, high-1, high]])
    for codec in ('rice', 'arithmetic'):
      data = block.serialize(codec=codec)
      sections = msgpack.unpackb(data)['Content']
      self.assertEqual([row[0][4] for row in sections[:4]], [0]*4)
      self.assertBlockEqual(block, DataBlock.deserialize(data))

  def testRiceLongUnaryAndBitBoundaries(self):
    gaps = np.array([0, 1, 2, 7, 8, 15, 16, 127, 128, 255, 256, 2**32-1], dtype=np.int64)
    block = self.block([np.r_[0, np.tile(gaps, 123)].cumsum(),
                        np.r_[np.zeros(1000, dtype=np.int64), 2**32-1]])
    self.assertBlockEqual(block, DataBlock.deserialize(block.serialize()))

  def testMixedStreamLazyDecodeAndTranscode(self):
    block = self.block([[], np.arange(300, dtype=np.int64) - 190])
    stream = b''.join(block.serialize(**options) for options in self.formats)
    result = DataBlock.deserialize(stream, partial=True, allowMultiDataBlock=True)
    self.assertEqual(len(result), 3)
    for item in result:
      self.assertIsNone(item.content)
      self.assertFalse(item.isReleased())
      self.assertBlockEqual(block, DataBlock.deserialize(item.serialize('v1')))
      item.unpack()
      self.assertBlockEqual(block, item)

  def testSerializersWithoutContainer(self):
    block = self.block([[0, 5, 12, 33, 52], []])
    for options in self.formats:
      serializer = DataBlockSerializer.instance(options.get('protocol', 'v2'), options.get('codec'))
      content, sizes = serializer.serialize(block.content)
      self.assertEqual(sizes, [[5], []])
      restored = serializer.deserialize(content)
      for a, b in zip(block.content, restored):
        np.testing.assert_array_equal(a, b)

  def testThreadCountDoesNotChangeBytes(self):
    previous = numba.get_num_threads()
    block = self.block([np.arange(300010, dtype=np.int64), [], [4, 5, 6]])
    try:
      for options in self.formats:
        numba.set_num_threads(1)
        baseline = block.serialize(**options)
        numba.set_num_threads(min(8, numba.config.NUMBA_NUM_THREADS))
        self.assertEqual(block.serialize(**options), baseline)
        self.assertBlockEqual(block, DataBlock.deserialize(baseline))
    finally:
      numba.set_num_threads(previous)

  def testRejectUnknownFormats(self):
    block = self.block([[1, 2, 3]])
    for options in ({'protocol': 'v3'}, {'protocol': 'v1', 'codec': 'rice'}, {'codec': 'unknown'}):
      with self.assertRaises(ValueError):
        block.serialize(**options)
    packet = msgpack.unpackb(block.serialize())
    del packet['Codec']
    for changes in ({}, {'Codec': 'unknown'}, {'Format': 'DataBlock_V3'}):
      with self.assertRaises(ValueError):
        DataBlock.deserialize(msgpack.packb(dict(packet, **changes)), partial=True)

  def testRejectTruncatedSectionAndWrongCount(self):
    block = self.block([np.arange(1000, dtype=np.int64)])
    for options in self.formats:
      packet = msgpack.unpackb(block.serialize(**options))
      section = packet['Content'][0][0]
      for bad in (section[:3], section[:-1]):
        packet['Content'][0][0] = bad
        with self.assertRaises(ValueError):
          DataBlock.deserialize(msgpack.packb(packet))
      packet['Content'][0][0] = section
      packet['Sizes'][0] += 1
      with self.assertRaises(ValueError):
        DataBlock.deserialize(msgpack.packb(packet))

  def testStaleSectionSizeHints(self):
    block = self.block([np.arange(100010, dtype=np.int64) * 1000])
    for options in self.formats:
      packet = msgpack.unpackb(block.serialize(**options))
      packet['ContentSerializedSizeSugggestion'] = [[99999, 11]]
      self.assertBlockEqual(block, DataBlock.deserialize(msgpack.packb(packet)))

  def testV1OverflowRaisesWithoutDroppingEvents(self):
    for values in ([0, 10**16 + 1], [-2**63, 2**63 - 1], [2**63 - 1, -2**63]):
      with self.assertRaises(ValueError):
        self.block([values]).serialize('v1')
    valid = self.block([[0, 10**16, 0]])
    self.assertBlockEqual(valid, DataBlock.deserialize(valid.serialize('v1')))

  def testCodedV2RejectsDamagedHeaders(self):
    for codec in ('rice', 'arithmetic'):
      packet = msgpack.unpackb(self.block([list(range(256))]).serialize(codec=codec))
      section = packet['Content'][0][0]
      self.assertEqual(section[4], 1)
      for offset, invalid in [(4, 3), (13, 255)]:
        damaged = bytearray(section)
        damaged[offset] = invalid
        packet['Content'][0][0] = bytes(damaged)
        with self.assertRaises(ValueError):
          DataBlock.deserialize(msgpack.packb(packet))
