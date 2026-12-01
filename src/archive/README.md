# Archived: 12 character format

UK receipts printed a 12 character code until the 25 character format replaced it. It was used for the [Food for Thoughts](https://www.mcdfoodforthoughts.com/) survey. The script for it is kept in [`get_code_12.py`](./get_code_12.py) and only encodes:

```shell
python src/archive/get_code_12.py --store-id 1553 --order-id 1743 --purchased "2023-03-14 16:48"
```

The above will reproduce a known historical code, `7ZWW-NGH3-ZFWJ`, as shown in the following receipt:

![Receipt showing code 7ZWW-NGH3-ZFWJ](../../assets/7ZWW-NGH3-ZFWJ.jpg)

Note the receipt contains `REG 20` - this is the default value used in the script, but not all receipts have the same value.

The survey code above appears to be broken down as follows:

| Code    | Decimal   | Meaning                                                                                                                                  |
| -       | -         | -                                                                                                                                        |
| `7ZW`   | 1553      | Store ID.                                                                                                                                |
| `WNG`   | 2043      | Usually seems to be a combination of the "reg" number multiplied by 100 + the order ID's last two digits. In this case: (20 * 100) + 43. |
| `H3ZFW` | 3,742,128 | Date/time of purchase (represented as number of minutes since `2016-02-01 00:00`).                                                       |
| `J`     | 23        | Check digit (Luhn mod _N_ algorithm; uses 25 as a base).                                                                                 |

Values are encoded using the base 25 system shown in the [main README](../../README.md).
