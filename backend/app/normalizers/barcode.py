from backend.app.models import BarcodeType


class BarcodeValidationError(ValueError):
    pass


VALID_LENGTHS = {8: BarcodeType.ean8, 12: BarcodeType.upc, 13: BarcodeType.ean13, 14: BarcodeType.gtin14}


def normalize_barcode(value: str) -> str:
    digits = ''.join(char for char in value if char.isdigit())
    if not digits:
        raise BarcodeValidationError('Barcode must contain digits.')
    return digits


def _checksum_digit(payload: str) -> int:
    reversed_digits = [int(digit) for digit in reversed(payload)]
    total = 0
    for index, digit in enumerate(reversed_digits, start=1):
        total += digit * 3 if index % 2 == 1 else digit
    return (10 - (total % 10)) % 10


def validate_barcode(value: str) -> tuple[str, BarcodeType]:
    barcode = normalize_barcode(value)
    barcode_type = VALID_LENGTHS.get(len(barcode), BarcodeType.unknown)
    if barcode_type is BarcodeType.unknown:
        raise BarcodeValidationError('Unsupported barcode length. Expected 8, 12, 13 or 14 digits.')
    payload, check_digit = barcode[:-1], int(barcode[-1])
    if _checksum_digit(payload) != check_digit:
        raise BarcodeValidationError('Invalid barcode checksum.')
    return barcode, barcode_type
