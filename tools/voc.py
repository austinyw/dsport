"""Creative Voice File (.VOC / BVOC chunk) -> WAV. Handles block types 1 (8-bit PCM), 2 (continuation), 3 (silence), 9 (new-format PCM)."""
import io, struct, wave


def voc_to_pcm(b: bytes):
    if not b.startswith(b'Creative Voice File\x1a'):
        raise ValueError('not a VOC')
    p, = struct.unpack_from('<H', b, 20)
    rate, out, width, chans = None, bytearray(), 1, 1
    while p < len(b):
        t = b[p]
        if t == 0:
            break
        ln = b[p+1] | (b[p+2] << 8) | (b[p+3] << 16)
        body = b[p+4:p+4+ln]
        if t == 1:
            tc, codec = body[0], body[1]
            if codec != 0:
                raise ValueError(f'unsupported VOC codec {codec}')
            rate = rate or round(1_000_000 / (256 - tc))
            out += body[2:]
        elif t == 2:
            out += body
        elif t == 3:
            n, tc = struct.unpack_from('<HB', body)
            rate = rate or round(1_000_000 / (256 - tc))
            out += b'\x80' * (n + 1)
        elif t == 9:
            rate, bits, chans, codec = struct.unpack_from('<IBBH', body)
            width = bits // 8
            out += body[12:]
        p += 4 + ln
    return rate or 11025, width, chans, bytes(out)


def voc_to_wav(b: bytes) -> bytes:
    rate, width, chans, pcm = voc_to_pcm(b)
    bio = io.BytesIO()
    with wave.open(bio, 'wb') as w:
        w.setnchannels(chans); w.setsampwidth(width); w.setframerate(rate)
        w.writeframes(pcm)
    return bio.getvalue()
