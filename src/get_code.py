"""Encode and decode the 25 character survey codes on McDonald's UK receipts.

python get_code.py encode --store-id 1553 --order-id 42 --purchased "2026-11-20 12:34" --reg 21 --total 5.99
python get_code.py decode CC7ZW-FQHKB-YHMCB-RCCCJ-YCMQP
"""

import argparse

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation
from enum import IntEnum

CHARS = "CM7WD6N4RHF9ZL3XKQGVPBTJY"
BASE = len(CHARS)
CODE_LENGTH = 25
GROUP_LENGTH = 5
DATETIME_FORMAT = "%y%m%d%H%M"

FIELDS = (
    ("store_id", 5),
    ("purchased", 7),
    ("dining", 1),
    ("reg", 2),
    ("source", 1),
    ("total_pence", 5),
    ("order_id", 3),
)


class Dining(IntEnum):
    EAT_IN = 0  # "IN Total"
    TAKEAWAY = 1  # "OUT Total"


class Source(IntEnum):
    COUNTER = 0
    DRIVE_THRU = 1
    KIOSK = 8


SOURCE_FROM_REG = -1  # placeholder: look the source up from the reg
OBSERVED_SOURCES = {
    1: Source.COUNTER,
    20: Source.DRIVE_THRU,
    21: Source.KIOSK,
    23: Source.KIOSK,
}


class InvalidCode(ValueError):
    pass


@dataclass
class McDonaldsOrder:
    store_id: int
    order_id: int
    purchased: datetime
    total_pence: int
    reg: int = 20
    dining: int = Dining.TAKEAWAY
    source: int = SOURCE_FROM_REG

    def __post_init__(self):
        if isinstance(self.purchased, str):
            self.purchased = parse_datetime(self.purchased)

        if self.source == SOURCE_FROM_REG:
            if self.reg not in OBSERVED_SOURCES:
                raise ValueError(
                    f"No order source has been observed for reg {self.reg}; specify one"
                )
            self.source = OBSERVED_SOURCES[self.reg]

    def get_code(self):
        values = {
            **vars(self),
            "purchased": int(self.purchased.strftime(DATETIME_FORMAT)),
            "order_id": self.order_id % 100,
        }

        code = ""
        for name, width in FIELDS:
            val = int(values[name])
            if not 0 <= val < BASE**width:
                raise ValueError(f"{name} must be between 0 and {BASE**width - 1}")
            code += pad(encode(val), width)

        code += encode(get_check_digit(code))

        return "-".join(
            code[x : x + GROUP_LENGTH] for x in range(0, CODE_LENGTH, GROUP_LENGTH)
        )

    @classmethod
    def from_code(cls, code: str, verify: bool = True):
        code = code.replace("-", "").replace(" ", "").upper()

        if len(code) != CODE_LENGTH:
            raise InvalidCode(
                f"Code must be {CODE_LENGTH} characters (got {len(code)})"
            )

        invalid = sorted(set(code) - set(CHARS))
        if invalid:
            raise InvalidCode(f"Code contains invalid characters: {''.join(invalid)}")

        if verify and get_check_digit(code[:-1]) != decode(code[-1]):
            raise InvalidCode("Check digit does not match; the code may be misread")

        values, pos = {}, 0
        for name, width in FIELDS:
            values[name] = decode(code[pos : pos + width])
            pos += width

        try:
            values["purchased"] = datetime.strptime(
                f"{values['purchased']:010d}", DATETIME_FORMAT
            )
        except ValueError:
            raise InvalidCode(
                f"Date/time is not a valid YYMMDDHHmm value: {values['purchased']}"
            ) from None

        return cls(**values)


def encode(num: int):
    encoded = ""
    while num >= BASE:
        encoded = CHARS[num % BASE] + encoded
        num //= BASE
    return CHARS[num] + encoded


def decode(encoded: str):
    num = 0
    for x, c in enumerate(encoded):
        exp = len(encoded) - x - 1
        num += (BASE**exp) * CHARS.find(c)
    return num


def pad(val: str, amt: int, char: str = encode(0)):
    return val.rjust(amt, char)


def parse_datetime(val: str):
    return datetime.strptime(val, "%Y-%m-%d %H:%M")


def total(val: str):
    try:
        pence = Decimal(val) * 100
    except InvalidOperation:
        raise ValueError(val) from None

    if not pence.is_finite() or pence != int(pence):
        raise ValueError(val)

    return int(pence)


def named_or_int(enum: type[IntEnum]):
    """Build an argparse type that takes one of the enum's names or any integer."""

    def parse(val: str):
        try:
            return int(enum[val.upper().replace("-", "_")])
        except KeyError:
            return int(val)

    parse.__name__ = enum.__name__.lower()
    return parse


def describe(val: int, enum: type[IntEnum]):
    try:
        return f"{val} ({enum(val).name.lower().replace('_', ' ')})"
    except ValueError:
        return f"{val} (not seen before)"


def get_check_digit(code: str):
    """Base 25 version of the Luhn algorithm

    Note: this does not actually provide accurate check digits as the base must be even.
    """
    check_digit = 0

    for x, char in enumerate(code[::-1]):
        val = decode(char)

        if (x % 2) == 0:
            val *= 2
            enc_val = encode(val)

            if len(enc_val) == 2:
                val = sum(map(decode, enc_val))

        check_digit += val

    check_digit %= BASE

    if check_digit > 0:
        check_digit = BASE - check_digit

    return check_digit


def names(enum: type[IntEnum]):
    return ", ".join(f"{m.name.lower().replace('_', '-')} ({m.value})" for m in enum)


def build_parser():
    parser = argparse.ArgumentParser(
        description="Encode and decode 25 character McDonald's UK receipt survey codes."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    enc = subparsers.add_parser("encode", help="convert receipt details into a code")
    enc.add_argument("-s", "--store-id", type=int, required=True)
    enc.add_argument(
        "-o",
        "--order-id",
        type=int,
        required=True,
        help="order number; only the last two digits are encoded",
    )
    enc.add_argument(
        "-p",
        "--purchased",
        type=parse_datetime,
        required=True,
        metavar='"YYYY-MM-DD HH:MM"',
        help="usually a few minutes before the time in the receipt header",
    )
    enc.add_argument(
        "-t",
        "--total",
        dest="total_pence",
        type=total,
        required=True,
        metavar="POUNDS",
        help="order total in pounds, e.g. 5.99",
    )
    enc.add_argument("-r", "--reg", type=int, default=20)
    enc.add_argument(
        "-d",
        "--dining",
        type=named_or_int(Dining),
        default=Dining.TAKEAWAY,
        help=f"observed values: {names(Dining)}; any 0 to 24 is accepted "
        "(default: takeaway)",
    )
    enc.add_argument(
        "--source",
        type=named_or_int(Source),
        default=SOURCE_FROM_REG,
        help=f"observed values: {names(Source)}; any 0 to 24 is accepted "
        "(default: the value seen with the given reg)",
    )

    dec = subparsers.add_parser("decode", help="convert a code into receipt details")
    dec.add_argument("code", help="code in XXXXX-XXXXX-XXXXX-XXXXX-XXXXX format")
    dec.add_argument(
        "--no-verify",
        dest="verify",
        action="store_false",
        help="decode even if the check digit does not match",
    )

    return parser


def main(argv: list[str] | None = None):
    parser = build_parser()
    args = vars(parser.parse_args(argv))

    try:
        if args.pop("command") == "encode":
            print(McDonaldsOrder(**args).get_code())
        else:
            order = McDonaldsOrder.from_code(**args)
            print(f"Store ID:     {order.store_id}")
            print(f"Purchased:    {order.purchased:%Y-%m-%d %H:%M}")
            print(f"Dining:       {describe(order.dining, Dining)}")
            print(f"Reg:          {order.reg}")
            print(f"Order source: {describe(order.source, Source)}")
            print(f"Total:        {order.total_pence / 100:.2f}")
            print(f"Order number: {order.order_id:02d} (last two digits)")
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
