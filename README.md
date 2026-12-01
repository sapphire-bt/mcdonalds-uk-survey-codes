# McDonald's receipt code analysis (unofficial)

An attempt to reverse engineer the survey codes printed on McDonald's UK receipts.

> [!IMPORTANT]
> **Disclaimer**

This project is an independent, educational analysis of McDonald's UK receipts.

It is **not** affiliated with, endorsed by, or connected to McDonald's International Property Company, Ltd.

The contents of this repository represent speculative research based on publicly available information, and are provided here for research and educational purposes only.

No part of this project is intended to enable or encourage misuse, fraud, or unauthorised access to McDonald's systems.

_Polite notice to McLawyers:_ the french fries emoji, 🍟, is not McDonald's intellectual property; it's a Unicode character.

## How to use

```shell
python src/get_code.py encode --store-id 1553 --order-id 42 --purchased "2026-11-20 12:34" --reg 21 --total 5.99
```

This prints `CC7ZW-FQHKB-YHMCB-RCCCJ-YCMQP`. The above details are made up and not taken from a real receipt.

| Argument            | Meaning                                             |
| -                   | -                                                   |
| `-s`, `--store-id`  | Store ID.                                           |
| `-o`, `--order-id`  | Order number. Only the last two digits are encoded. |
| `-p`, `--purchased` | Date and time as `"YYYY-MM-DD HH:MM"`.              |
| `-t`, `--total`     | Order total in pounds, e.g. `5.99`.                 |
| `-r`, `--reg`       | The `REG` number on the receipt. Defaults to 20.    |
| `-d`, `--dining`    | `eat-in` or `takeaway` (the default).               |
| `--source`          | `counter`, `drive-thru` or `kiosk`.                 |

To read the details back out of a code:

```shell
python src/get_code.py decode CC7ZW-FQHKB-YHMCB-RCCCJ-YCMQP
```

```text
Store ID:     1553
Purchased:    2026-11-20 12:34
Dining:       1 (takeaway)
Reg:          21
Order source: 8 (kiosk)
Total:        5.99
Order number: 42 (last two digits)
```

A code with a wrong check digit is rejected; add `--no-verify` to decode it anyway.

## Speculation

Values are encoded using the following base 25 system:

<table>
  <tbody>
    <tr>
      <th>Decimal</th>
      <td>0</td>
      <td>1</td>
      <td>2</td>
      <td>3</td>
      <td>4</td>
      <td>5</td>
      <td>6</td>
      <td>7</td>
      <td>8</td>
      <td>9</td>
      <td>10</td>
      <td>11</td>
      <td>12</td>
      <td>13</td>
      <td>14</td>
      <td>15</td>
      <td>16</td>
      <td>17</td>
      <td>18</td>
      <td>19</td>
      <td>20</td>
      <td>21</td>
      <td>22</td>
      <td>23</td>
      <td>24</td>
    </tr>
    <tr>
      <th>Base 25</th>
      <td>C</td>
      <td>M</td>
      <td>7</td>
      <td>W</td>
      <td>D</td>
      <td>6</td>
      <td>N</td>
      <td>4</td>
      <td>R</td>
      <td>H</td>
      <td>F</td>
      <td>9</td>
      <td>Z</td>
      <td>L</td>
      <td>3</td>
      <td>X</td>
      <td>K</td>
      <td>Q</td>
      <td>G</td>
      <td>V</td>
      <td>P</td>
      <td>B</td>
      <td>T</td>
      <td>J</td>
      <td>Y</td>
    </tr>
  </tbody>
</table>

UK receipts now print a 25 character code in five groups of five, for use at tellthearches.co.uk. The earliest receipt seen with one is dated 31 October 2026; the actual rollout date is not known. The format uses the same base 25 alphabet and the same check digit algorithm as the 12 character code, with a layout close to the Estonia / Hungary variant below.

Each field has a fixed width and is left-padded with `C` (zero). The example code above breaks down as follows:

| Code      | Decimal    | Meaning                             | Notes                                                                                                                   |
| -         | -          | -                                   | -                                                                                                                       |
| `CC7ZW`   | 1553       | Store ID                            |                                                                                                                         |
| `FQHKBYH` | 2611201234 | Date/time (YYMMDDHHmm)              | Usually a few minutes before the time in the receipt header.                                                            |
| `M`       | 1          | Eat in / takeaway (probably)        | 0 = `IN Total`, 1 = `OUT Total` on the receipt. Changes between orders taken at the same till.                          |
| `CB`      | 21         | Reg                                 | The survey appears to use it to pick questions (reg 21 was asked about table service or front counter, reg 20 was not). |
| `R`       | 8          | Order source (probably)             | 0 = counter till, 1 = drive-thru, 8 = kiosk.                                                                            |
| `CCCJY`   | 599        | Total in pence                      |                                                                                                                         |
| `CMQ`     | 42         | Last two digits of the order number |                                                                                                                         |
| `P`       | 20         | Check digit                         | Luhn mod _N_ algorithm in base 25, over the first 24 characters.                                                        |

No other values have yet been seen for the two "probably" fields. The survey accepts other values for both without any visible change, and `get_code.py` accepts anything from 0 to 24.

The 12 character format that UK receipts printed before this one is described in the archive folder.

## Other algorithms

Speculation for other countries is presented below. Not all values are currently understood.

### 🇩🇪 Germany

| Code length | Encoding scheme                          |
| -           | -                                        |
| 12          | Base 36 followed by a keyed cyclic shift |

This structure was reproduced across eight clearly legible receipts from three
store IDs. Faded or OCR-ambiguous codes were excluded from the analysis.

#### Example

`btyd-wjw4-vigi`

The code is derived from an 18-digit decimal value with the following layout:

```text
SSSS MM DD hh mm PP OO CC
```

| Value  | Meaning                             |
| -      | -                                   |
| `0554` | Store ID                            |
| `08`   | Month                               |
| `07`   | Day                                 |
| `14`   | Hour                                |
| `38`   | Minute                              |
| `25`   | POS/register ID                     |
| `31`   | Last two digits of the order number |
| `20`   | Check value                         |

The year is not included. The encoded time appears to be the order, payment, or
fiscal-record time, which can be one or two minutes earlier than the time printed
in the receipt header.

To produce a code:

1. Concatenate the first seven fields as 16 decimal digits. For the example,
   this produces `0554080714382531`.
2. Sum those 16 individual digits modulo 36 and append the result as two decimal
   digits. The digit sum in the example is 56, so `CC` is `20` and the complete
   decimal value is `055408071438253120`.
3. Treat the complete value as one decimal integer, convert it to lowercase Base
   36 using `0123456789abcdefghijklmnopqrstuvwxyz`, and left-pad it to 12 characters.
   The example becomes `0f5kismcbpz4`.
4. Apply a cyclic Caesar-style shift to each character using the repeating key
   `betteraskthe` over the same Base 36 alphabet. For position `i`:

   ```text
   encoded[i] = alphabet[(index(plain[i]) + index(key[i])) mod 36]
   ```

5. Insert hyphens after the fourth and eighth characters. The hyphens do not
   delimit fields.

A Python reference implementation supporting both encoding and decoding is
included in [`src/get_code_de.py`](./src/get_code_de.py):

```shell
python src/get_code_de.py encode 0554 08 07 14 38 25 31
python src/get_code_de.py decode btyd-wjw4-vigi
```

---

### 🇩🇰 Denmark / 🇫🇮 Finland / 🇳🇴 Norway / 🇸🇪 Sweden

| Code length | Encoding scheme |
| -           | -               |
| 15          | Base 25         |

#### Example

`CZ9F4-N9M3Q-CJ779`

| Code      | Decimal    | Meaning                |
| -         | -          | -                      |
| `CZ9`     | 311        | Store ID               |
| `F4N9M3Q` | 2512282242 | Date/time (YYMMDDHHmm) |
| `CJ`      | 23         | Reg                    |
| `77`      | 52         | Unknown*               |
| `9`       | 11         | Check digit            |

\*Does not directly decode to the order number (67 for this example specifically).

---

### 🇪🇪 Estonia / 🇭🇺 Hungary

| Code length | Encoding scheme |
| -           | -               |
| 20          | Base 25         |

#### Example

`CCMKK-RYW6M-MJC77-XC7JR`

| Code   | Decimal | Meaning       |
| -      | -       | -             |
| `CCM`  | 1       | Store ID      |
| `KKRY` | 260224  | Date (YYMMDD) |
| `W6M`  | 2001    | Time (HHmm)   |
| `MJ`   | 48      | Reg           |
| `C77X` | 1315    | Price         |
| `C7J`  | 73      | Order number  |
| `R`    | 8       | Check digit   |

---

### 🇪🇸 Spain

| Code length | Encoding scheme |
| -           | -               |
| 18          | Base 25         |

#### Example

`MQDHBD-FXFBCB-MRWZRM`

| Code      | Decimal    | Meaning                |
| -         | -          | -                      |
| `MQD`     | 1054       | Store ID               |
| `HBDFXFB` | 2404072146 | Date/time (YYMMDDHHmm) |
| `CB`      | 21         | Reg                    |
| `MR`      | 33         | Unknown*               |
| `WZR`     | 2183       | Price                  |
| `M`       | 1          | Check digit            |

\*Does not directly decode to the order number (90 for this example specifically).

---

### 🇺🇸 USA

| Code length | Encoding scheme |
| -           | -               |
| 26          | None (decimal)  |

#### Example

`10862-02990-31319-16077-00072-9`

| Value  | Meaning                                             |
| -      | -                                                   |
| 10862  | Store ID                                            |
| 02     | Order number                                        |
| 99     | Reg                                                 |
| 031319 | Date (MMDDYY)                                       |
| 1607   | Time (HHmm)                                         |
| 7      | Check digit (Luhn algorithm)                        |
| 000729 | Price (**not** included in check digit calculation) |

## References

* A non-exhaustive list of store IDs is included (stores.tsv). You can also find store IDs by inspecting the return data from the [McDonald's restaurant locator](https://www.mcdonalds.com/gb/en-gb/restaurant-locator.html) or by simply checking receipts.
* Discussion on Reverse Engineering Stack Exchange where this was originally posted: https://reverseengineering.stackexchange.com/questions/32129/mcdonalds-receipt-codes
