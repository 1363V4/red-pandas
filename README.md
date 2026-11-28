# Red Pandas

![logo](/site/static/img/rp_logo.svg)

The smallest CSV database. No dependencies. Everything is text

```python
users = rp.Table("users.csv", headers=["user_id", "name"])
ann = users.add(name="Ann")      # ids are automatic
users[ann].name                  # "Ann"
bob = users.where(name="Bob")
```

## Install

Requirements: Python 3.14+. Copy `red_pandas.py` next to your code. Done.

## Usage

Red Pandas assumes 2 rules:

1. The first header is the id
2. For join, foreign key is the same name: `games.user_id` points at `users.user_id`.

Try to do normalized data tables.

## Demo

```python
import red_pandas as rp

users = rp.Table("users.csv", headers=["user_id", "name"])
games = rp.Table("games.csv", headers=["game_id", "user_id", "day"])

ann = users.add(name="Ann")                     # add() returns the new row's id
games.add(user_id=ann, day="2026-11-26")        # a foreign key is just an id
games.add(user_id=ann, day="2026-11-27")

assert users.where(name="Ann") == [ann]
assert users[ann].name == "Ann"
users.update(ann, name="Anna")
assert users[ann].name == "Anna"

for game_id, user_id in rp.join(games, users):
    print(users[user_id].name, games[game_id].day)

with rp.batch():
    for game_id in games.where(user_id=ann):
        games.remove(game_id)

assert len(games) == 0
```

Note that ids are automatically added when you create tables with Red Pandas, but you can also bring your own csv files if you want.

## Reference

Short version: `Table`, `add`, `where`, `table[id]`, `update`, `remove`, `join`, `batch`.

### `rp.Table(path, headers=None, ids="uuid7")`

The database interface.

If the file is missing or empty, `headers` is required and creates it. If the file exists and you pass `headers`, they must match its first line exactly.

Attributes: `table.headers` (a list), `table.name`, `table.path`.

| Call                         | Returns               | Notes                                                                                     |
| ---------------------------- | --------------------- | ----------------------------------------------------------------------------------------- |
| `table.add(**values)`        | the new id (`str`)    | Headers you skip are empty. Refuses id header and unknown headers.                        |
| `table.where(**query)`       | list of ids           | Every `header=value` must match. Values compare as text, so `where(day=1)` matches `"1"`. |
| `table[id]`                  | read-only namedtuple  | `table[id].name`. `KeyError` if there is no such id.                                      |
| `table.update(id, **values)` | `None`                | Refuses id header and unknown headers. `KeyError` for an unknown id.                      |
| `table.remove(id)`           | `None`                | `KeyError` for an unknown id.                                                             |
| `len(table)`                 | number of rows        |                                                                                           |
| `for id in table`            | ids, in row order     | Loops over a copy, so removing rows while looping is safe.                                |
| `print(table)`               | first 20 rows as text | Long cells are abbreviated.                                                               |

### `rp.join(left, right)`

Returns a **list** of `(left_id, right_id)`.

`left` must have a header named like `right`'s id header. `right_id` is `None` when the foreign key is empty or points at no row ("Left JOIN"), so check for it.

### `rp.batch()`

A context manager for single-writer designs. Inside the loop, changes stay in memory and each changed table is written only when the outermost `with` ends.

If the block raises, nothing is written and the changed tables are re-read from disk.

Each file is replaced atomically, but the batch as a whole is not: a crash in a batch between two files can leave one written and one not.

## Limits

- **Cells are text.** `add(price=1.5)` stores `"1.5"` and reads back `"1.5"`. Convert with `int()` / `float()`.
- **One writer at a time.** There is no locking. Two processes writing the same file lose updates.
- **Built for small tables.** A table lives in memory and lookups are a dumb scan: keep your files small.
- Well, probably a lot of other things, but it's still quite nice if you use it right
