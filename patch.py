"""Build the AULA F75 rotary wake patch from a sinowisp application backup."""

import argparse
import hashlib
from pathlib import Path


IMAGE_SIZE = 0xF000
FACTORY_SHA256 = "6610d821357fa654fa69cd11b32a714e118a9a38e5667cf87958dedbb7d2b703"

# Bytes that varied between the tested backup and the reference image.
# These values are used only to identify the build, on a separate copy.
REFERENCE_BYTES = {
    0xC60A: 11, 0xC61A: 1, 0xC644: 9, 0xC646: 9,
    0xC64E: 9, 0xC650: 9, 0xC656: 9, 0xC658: 9,
    0xC9E8: 146, 0xC9E9: 0, 0xC9EB: 16,
    0xCAFC: 255, 0xCB7A: 255, 0xCBFE: 90, 0xCBFF: 165,
}


def read_backup(path):
    image = bytearray()
    ended = False
    for line_number, line in enumerate(path.read_text(encoding="ascii").splitlines(), 1):
        if ended or not line.startswith(":"):
            raise ValueError(f"Unexpected record at line {line_number}")
        record = bytes.fromhex(line[1:])
        if len(record) < 5 or len(record) != record[0] + 5 or sum(record) % 256:
            raise ValueError(f"Invalid Intel HEX length or checksum at line {line_number}")
        if record == bytes.fromhex("00000001ff"):
            ended = True
            continue
        if record[3] != 0 or int.from_bytes(record[1:3], "big") != len(image):
            raise ValueError("Expected contiguous sinowisp application records starting at 0")
        image.extend(record[4:-1])
    if not ended or len(image) != IMAGE_SIZE:
        raise ValueError("Expected a complete 60 KiB application backup")
    return image


def apply_patch(image):
    reference = image.copy()
    for address, value in REFERENCE_BYTES.items():
        reference[address] = value
    if hashlib.sha256(reference).hexdigest() != FACTORY_SHA256:
        raise ValueError("Unknown or already patched firmware build")

    edits = {
        0x00F2: "53 e1 df 43 e1 c0 43 e9 20",  # P0.5 input with pull-up
        0x7DD4: "53 e9 bf 43 e1 40",           # retain it in the second setup path
        0x7DF9: "75 b6 4c 43 a8 0a",           # both-edge INT2 plus stock INT4
        0x9E56: "75 b6 4c 43 a8 0a",
        0xAB9E: "53 a8 f5",                    # disable both sources after wake
    }
    for address, data in edits.items():
        replacement = bytes.fromhex(data)
        image[address:address + len(replacement)] = replacement


def write_hex(path, image):
    lines = []
    for address in range(0, len(image), 16):
        data = image[address:address + 16]
        record = bytes([len(data)]) + address.to_bytes(2, "big") + b"\x00" + data
        lines.append(f":{record.hex().upper()}{-sum(record) & 255:02X}")
    lines.append(":00000001FF")
    with path.open("xb") as output:
        output.write(("\r\n".join(lines) + "\r\n").encode("ascii"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backup", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        firmware = read_backup(args.backup)
        apply_patch(firmware)
        write_hex(args.output, firmware)
    except (ValueError, OSError) as exc:
        parser.exit(1, f"Patch failed: {exc}\n")
    print(f"Created {args.output}")
