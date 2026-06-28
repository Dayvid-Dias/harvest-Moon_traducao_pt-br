from pathlib import Path
import struct


def u32(data, offset):
    return struct.unpack_from('<I', data, offset)[0]


def parse_container(data: bytes):
    count = u32(data, 0)
    base = 4 + count * 8
    entries = [struct.unpack_from('<II', data, 4 + i * 8) for i in range(count)]
    return count, base, entries


def split_container(data: bytes):
    count, base, entries = parse_container(data)
    blocks = []
    for off, size in entries:
        blocks.append(data[base + off: base + off + size])
    return blocks


def get_container_tail(data: bytes):
    count, base, entries = parse_container(data)
    if not entries:
        return data[base:]
    used_end = max(base + off + size for off, size in entries)
    return data[used_end:]


def build_container(blocks, tail=b''):
    count = len(blocks)
    base = 4 + count * 8
    offsets = []
    cursor = 0
    for block in blocks:
        offsets.append((cursor, len(block)))
        cursor += len(block)

    out = bytearray()
    out += struct.pack('<I', count)
    for off, size in offsets:
        out += struct.pack('<II', off, size)
    for block in blocks:
        out += block
    out += tail
    return bytes(out)


def looks_like_message_block(block: bytes):
    if len(block) < 4:
        return False
    first = u32(block, 0)
    if first <= 0 or first > len(block) or first % 4 != 0:
        return False
    count = first // 4
    if count <= 0 or count > 10000:
        return False
    pointers = [u32(block, i * 4) for i in range(count)]
    if pointers[0] != first:
        return False
    if any(p < first or p > len(block) for p in pointers):
        return False
    if any(a > b for a, b in zip(pointers, pointers[1:])):
        return False
    return True


def split_messages(block: bytes):
    first = u32(block, 0)
    count = first // 4
    pointers = [u32(block, i * 4) for i in range(count)]
    pointers.append(len(block))
    return [block[pointers[i]:pointers[i+1]] for i in range(count)]


def build_message_block(messages):
    count = len(messages)
    first_text = count * 4
    pointers = []
    cursor = first_text
    for msg in messages:
        pointers.append(cursor)
        cursor += len(msg)

    out = bytearray()
    for ptr in pointers:
        out += struct.pack('<I', ptr)
    for msg in messages:
        out += msg
    return bytes(out)
