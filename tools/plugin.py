"""CEE plugin record helpers and condition patch."""
import struct, zlib, re
def records(data, start=0, end=None):
    end = len(data) if end is None else end
    while start < end:
        sig = data[start:start+4]
        size, = struct.unpack_from('<I', data, start+4)
        if sig == b'GRUP':
            yield from records(data, start+24, start+size)
            start += size
        else:
            flags, formid = struct.unpack_from('<II', data, start+8)
            body = data[start+24:start+24+size]
            if flags & 0x40000:
                body = zlib.decompress(body[4:])
            yield sig, formid, body
            start += 24+size
    assert start == end

def subrecords(body):
    pos = 0
    while pos < len(body):
        sig = body[pos:pos+4]
        size, = struct.unpack_from('<H', body, pos+4)
        pos += 6
        if sig == b'XXXX':
            size, = struct.unpack_from('<I', body, pos)
            pos += 4
            sig = body[pos:pos+4]
            pos += 6
        yield sig, body[pos:pos+size]
        pos += size
    assert pos == len(body)

def interface(source):
    """Preserve exact types, function signatures and property names, not bodies."""
    text = re.sub(r';[^\n]*', '', source)
    text = re.sub(r'\{.*?\}', '', text, flags=re.S)
    script = re.search(r'^\s*scriptname\s+\w+(?:\s+extends\s+\w+)?', text, re.I|re.M)
    assert script
    lines = [script.group().strip()]
    # Getter/setter function declarations belong to properties, not script methods.
    in_property = False
    seen = set()
    for line in text.splitlines():
        prop = re.match(r'^\s*(\w+(?:\[\])?)\s+property\s+(\w+)(.*)$', line, re.I)
        if prop:
            typ, name, tail = prop.groups()
            lines.append(f'{typ} Property {name} Auto')
            in_property = not re.search(r'\bauto(?:readonly)?\b', tail, re.I)
            continue
        if re.match(r'^\s*endproperty', line, re.I):
            in_property = False
            continue
        if in_property:
            continue
        fun = re.match(r'^\s*((?:\w+(?:\[\])?\s+)?function\s+(\w+)\s*\(.*\))\s*(.*)$', line, re.I)
        if fun and fun[2].lower() not in seen:
            seen.add(fun[2].lower())
            lines.append(fun[1]+' Native'+(' Global' if re.search(r'\bglobal\b', fun[3],re.I) else ''))
    return '\n'.join(lines)+'\n'
def sub(sig, data):
    return sig + struct.pack('<H', len(data)) + data

def condition(op, value, function, param=0):
    return struct.pack('<B3xfH2xIIIi', op, value, function, param, 0, 0, 0) + struct.pack('<i', -1)

def patch_spell(body):
    effect = None
    result = []
    removed = added = 0
    for sig, data in subrecords(body):
        if sig == b'EFID':
            effect = struct.unpack('<I', data)[0]
        if sig == b'CTDA' and effect == 0x03000811 and struct.unpack_from('<H', data, 8)[0] == 289:
            assert data[0] == 0 and struct.unpack_from('<f', data, 4)[0] == 0
            removed += 1
            continue
        result.append(sub(sig, data))
        if sig == b'EFIT' and effect == 0x03000810:
            # Anger allowed if pain disabled OR health >= 50%. All original
            # suspension/race/combat conditions remain in the AND chain.
            result.append(sub(b'CTDA', condition(1, 0, 74, 0x03000806)))
            result.append(sub(b'CTDA', condition(96, 0.5, 640, 24)))
            added += 2
    assert (removed, added) == (1, 2)
    return b''.join(result)

def patch_plugin(data):
    changed = []
    def walk(start, end):
        out = []
        pos = start
        while pos < end:
            header = bytearray(data[pos:pos+24])
            size = struct.unpack_from('<I', header, 4)[0]
            if header[:4] == b'GRUP':
                body = walk(pos+24, pos+size)
                struct.pack_into('<I', header, 4, len(body)+24)
                pos += size
            else:
                body = data[pos+24:pos+24+size]
                fid = struct.unpack_from('<I', header, 12)[0]
                if header[:4] == b'SPEL' and fid == 0x03000D61:
                    assert not struct.unpack_from('<I', header, 8)[0] & 0x40000
                    body = patch_spell(body)
                    struct.pack_into('<I', header, 4, len(body))
                    changed.append(fid)
                pos += size+24
            out.append(bytes(header)+body)
        assert pos == end
        return b''.join(out)
    result = walk(0, len(data))
    assert changed == [0x03000D61]
    return result
