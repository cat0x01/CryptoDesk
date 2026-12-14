"""Small text transforms for CryptoDesk. No GUI and no network access."""
import base64
import binascii
import codecs
import os
import re
from urllib.parse import quote, unquote


def shift_letter(char, offset):
    if "A" <= char <= "Z":
        start = ord("A")
    elif "a" <= char <= "z":
        start = ord("a")
    else:
        return char
    return chr(start + (ord(char) - start + offset) % 26)


def parse_caesar_shift(key):
    key = key.strip()
    if not re.fullmatch(r"[0-9]{1,2}", key) or int(key) > 25:
        raise ValueError("Use a shift from 0 to 25. For shift 3, Encrypt adds 3 and Decrypt subtracts 3.")
    return int(key)


def caesar(text, key, reverse):
    shift = parse_caesar_shift(key)
    return "".join(shift_letter(char, -shift if reverse else shift) for char in text)


def vigenere(text, key, reverse):
    if not re.fullmatch(r"[A-Za-z]+", key):
        raise ValueError("Use only A–Z in your keyword.")
    offsets = [ord(char) - ord("a") for char in key.lower()]
    result = []
    index = 0
    for char in text:
        if "A" <= char <= "Z" or "a" <= char <= "z":
            offset = offsets[index % len(offsets)]
            char = shift_letter(char, -offset if reverse else offset)
            index += 1
        result.append(char)
    return "".join(result)


def xor(text, key, reverse):
    if not re.fullmatch(r"[0-9A-Fa-f]{2}", key):
        raise ValueError("Use a one-byte hex key, such as 2A.")
    byte_key = int(key, 16)
    original = bytes.fromhex(text) if reverse else text.encode("utf-8")
    result = bytes(byte ^ byte_key for byte in original)
    return result.decode("utf-8") if reverse else result.hex().upper()


def aes_key(key):
    try:
        raw = bytes.fromhex(key.strip())
    except ValueError:
        raise ValueError("Use a 64-character hex key, or click Generate key.") from None
    if len(raw) != 32 or len(key.strip()) != 64:
        raise ValueError("Use a 64-character hex key, or click Generate key.")
    return raw


def aes_gcm(text, key, reverse):
    try:
        from cryptography.exceptions import InvalidTag
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    except ImportError:
        raise ValueError("AES-GCM needs cryptography. See the setup steps in README.md.") from None
    cipher = AESGCM(aes_key(key))
    if not reverse:
        nonce = os.urandom(12)
        encrypted = cipher.encrypt(nonce, text.encode("utf-8"), None)
        return base64.b64encode(nonce + encrypted).decode("ascii")
    packed = base64.b64decode("".join(text.split()), validate=True)
    if len(packed) < 28:
        raise ValueError("Paste the full Base64 output from the Encrypt button.")
    try:
        return cipher.decrypt(packed[:12], packed[12:], None).decode("utf-8")
    except InvalidTag:
        raise ValueError("Wrong key, or the encrypted text was changed.") from None


def ascii_codes(text, reverse):
    if not reverse:
        if not text.isascii():
            raise ValueError("ASCII only supports characters with codes from 0 to 127.")
        return " ".join(str(ord(char)) for char in text)
    text = text.strip()
    if text.startswith("[") and text.endswith("]"):
        text = text[1:-1].strip()
    if not re.fullmatch(r"\d+(?:(?:\s*,\s*|\s+)\d+)*", text, re.ASCII):
        raise ValueError("Use numbers separated by spaces or commas, like 72 73.")
    values = [int(part) for part in re.split(r"[\s,]+", text)]
    if any(value > 127 for value in values):
        raise ValueError("Every ASCII number must be between 0 and 127.")
    return "".join(map(chr, values))


def transform(mode, text, key="", reverse=False):
    if not text:
        raise ValueError("Add some input first.")
    key = key.strip()
    try:
        if mode == "Caesar":
            return caesar(text, key, reverse)
        if mode == "ROT13":
            return codecs.encode(text, "rot_13")
        if mode == "Vigenère":
            return vigenere(text, key, reverse)
        if mode == "XOR":
            return xor(text, key, reverse)
        if mode == "AES-GCM":
            return aes_gcm(text, key, reverse)
        if mode == "ASCII":
            return ascii_codes(text, reverse)
        if mode == "URL":
            if reverse:
                if re.search(r"%(?![0-9A-Fa-f]{2})", text):
                    raise ValueError("A percent sign must be followed by two hex digits.")
                return unquote(text, errors="strict")
            return quote(text, safe="")
        if mode == "Hex":
            return bytes.fromhex(text).decode("utf-8") if reverse else text.encode("utf-8").hex().upper()
        if mode == "Base64":
            if reverse:
                return base64.b64decode("".join(text.split()), validate=True).decode("utf-8")
            return base64.b64encode(text.encode("utf-8")).decode("ascii")
        if mode == "Base32":
            if reverse:
                return base64.b32decode("".join(text.split()), casefold=True).decode("utf-8")
            return base64.b32encode(text.encode("utf-8")).decode("ascii")
    except UnicodeError:
        raise ValueError("The result is not valid UTF-8 text.") from None
    except binascii.Error:
        raise ValueError("Invalid Base text. Check the characters and any trailing = signs.") from None
    raise ValueError("Unknown tool.")

