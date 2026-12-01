"""Private audited sprite variants; no placement or runtime publication."""
import hashlib
import struct

# Native facts pinned by sprite-abi-contract.json, not host configuration.
NATIVE_BASE = 0x80010000
SPRITE_START = 0x8002F824
SPRITE_END = 0x8002FBEC
MAIN_SHA256 = '143b4bf866bf6e47876f54c9667aa476e178b3aaa1ecf4d8a9f022c7583cc00b'
BODY_SHA256 = 'd1f47ae7033b9ba8bc17c4f15f7691aae7f196ba282a9e8c27fbdde21e225cf3'
CLONE_SHA256 = 'f8a677235f82ab418442593505ee63a538b9cc50d378980335da1d6b0a04dfa1'
PATCHES = (
    (0x8002F8E4, 0x00112840, 0), (0x8002F8E8, 0x00B12821, 0),
    (0x8002F8EC, 0x3C028007, 0), (0x8002F8F0, 0x8C42D98C, 0),
    (0x8002F8F4, 0x00052BC0, 0), (0x8002F8F8, 0x00A2001A, 0),
    (0x8002F8FC, 0x00002812, 0), (0x8002F97C, 0x00021200, 0),
    (0x8002F980, 0x0045001A, 0x0051001A),
    (0x8002F9BC, 0x00021280, 0x00021080),
    (0x8002F9C0, 0x0045001A, 0x0051001A),
    (0x8002FA04, 0x00021200, 0),
    (0x8002FA08, 0x0045001A, 0x0051001A),
    (0x8002FA48, 0x00021280, 0x00021080),
    (0x8002FA4C, 0x0045001A, 0x0051001A),
)


def build_audited_sprite_variant(main_exe: bytes) -> bytes:
    """Return the audited private clone from a raw native MAIN image."""
    if hashlib.sha256(main_exe).hexdigest() != MAIN_SHA256:
        raise ValueError('Native MAIN SHA256 mismatch')
    body = bytearray(main_exe[SPRITE_START-NATIVE_BASE:SPRITE_END-NATIVE_BASE])
    if hashlib.sha256(body).hexdigest() != BODY_SHA256:
        raise ValueError('Complete native sprite body SHA256 mismatch')
    for address, expected, replacement in PATCHES:
        offset = address - SPRITE_START
        if struct.unpack_from('<I', body, offset)[0] != expected:
            raise ValueError(f'Native sprite word mismatch at {address:#x}')
        struct.pack_into('<I', body, offset, replacement)
    if hashlib.sha256(body).hexdigest() != CLONE_SHA256:
        raise ValueError('Audited sprite clone SHA256 mismatch')
    return bytes(body)
