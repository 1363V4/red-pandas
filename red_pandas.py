# Red Pandas
# ---------
# Version: 1.3.0
# Author: Louis Sunshine
# Permalink: https://github.com/1363V4/red-pandas
# Website: TBD
# Requirements: Python 3.14+


import csv
from collections import namedtuple
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
from uuid import uuid7

_pending = ContextVar("red_pandas_pending", default=None)


def _text(value):
    return "" if value is None else str(value)


class Table:
    def __init__(self, path, headers=None):
        self.path = Path(path).resolve()
        self.name = self.path.name

        exists = self.path.exists() and self.path.stat().st_size > 0
        if exists:
            self._read()
            if headers and list(headers) != self.headers:
                raise ValueError(
                    f"{self.name} has the headers {self.headers}, "
                    f"but you opened it with headers={headers}"
                )
        elif headers:
            self._load(list(headers), [])
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self._write()
        else:
            raise FileNotFoundError(
                f"{self.path} is missing or empty. "
                "To create it, name its columns: headers=['user_id', 'name']"
            )

    def _load(self, headers, rows):
        self.headers = headers
        if rows:
            self.cols = [list(col) for col in zip(*rows)]
        else:
            self.cols = [[] for _ in headers]
        self._index = {row_id: at for at, row_id in enumerate(self.cols[0])}
        self._d_header_col = dict(zip(headers, self.cols))
        self._Row = namedtuple("Row", self.headers)

    def _read(self):
        with self.path.open(newline="", encoding="utf-8-sig") as file:
            reader = csv.reader(file)
            headers = next(reader, [])
            rows = []
            for row in reader:
                if not row:
                    continue
                if len(row) > len(headers):
                    raise ValueError(
                        f"Bug in {self.name} line {reader.line_num}: more cells than columns"
                    )
                rows.append(row + [""] * (len(headers) - len(row)))
        self._load(headers, rows)

    def __len__(self):
        return len(self.cols[0])

    def __iter__(self):
        return iter(list(self.cols[0]))  # nb: loops are safe

    def _at_by_id(self, row_id):
        at = self._index.get(_text(row_id))
        if at is None:
            raise KeyError(f"{self.name} has no {self.headers[0]} {row_id!r}")
        return at

    def __getitem__(self, row_id):
        at = self._at_by_id(row_id)
        return self._Row(*(col[at] for col in self.cols))

    def _stage(self):
        temp = self.path.with_name(self.name + ".tmp")
        with temp.open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file, lineterminator="\n")
            writer.writerow(self.headers)
            writer.writerows(zip(*self.cols))
        return temp

    def _write(self):
        self._stage().replace(self.path)

    def _save(self):
        pending = _pending.get()
        if pending is None:
            self._write()
        else:
            pending.add(self)

    def add(self, /, **query):
        if self.headers[0] in query:
            raise ValueError(
                f"{self.name}: add() makes the {self.headers[0]!r} for you"
            )
        for header in query:
            if header not in self.headers:
                raise KeyError(
                    f"{self.name} has no header {header!r}; its headers are {self.headers}"
                )
        row_id = query[self.headers[0]] = str(uuid7())
        for header, col in zip(self.headers, self.cols):
            col.append(_text(query.get(header)))
        self._index[row_id] = len(self) - 1
        self._save()
        return row_id

    def update(self, row_id, /, **query):
        if self.headers[0] in query:
            raise ValueError(f"{self.name}: an id never changes")
        _d_header_col = {header: self._col_from_header(header) for header in query}
        at = self._at_by_id(row_id)
        for header, value in query.items():
            _d_header_col[header][at] = _text(value)
        self._save()

    def remove(self, row_id):
        at = self._at_by_id(row_id)
        del self._index[self.cols[0][at]]
        for col in self.cols:
            del col[at]
        for after_at in range(at, len(self)):
            self._index[self.cols[0][after_at]] = after_at
        self._save()

    def _col_from_header(self, header):
        col = self._d_header_col.get(header)
        if col is None:
            raise KeyError(
                f"{self.name} has no header {header!r}; its headers are {self.headers}"
            )
        return col

    def where(self, /, **query):
        possible_ats = range(len(self))
        for header, value in query.items():
            col = self._col_from_header(header)
            values = value if isinstance(value, (list, tuple, set)) else [value]
            wanted = {_text(v) for v in values}
            possible_ats = [at for at in possible_ats if col[at] in wanted]
        return [self.cols[0][position] for position in possible_ats]

    def search(self, /, **query):
        return next(iter(self.where(**query)), None)

    def join(self, right):
        join_key = right.headers[0]
        if join_key not in self.headers:
            raise ValueError(f"Join error: {join_key} not in {self.name}")
        return [
            (left_id, right_id if right_id in right._index else None)
            for left_id, right_id in zip(self.cols[0], self._d_header_col[join_key])
        ]

    def __repr__(self):
        def adjust(cell, width):
            if len(cell) > width:
                return cell[: width - 3] + "..."
            else:
                return cell[:width].center(width)

        widths = [len(header) + 5 for header in self.headers]
        widths[0] = 36
        lines = [self.headers, *zip(*(col[:20] for col in self.cols))]
        lines = [[cell.replace("\n", " ") for cell in line] for line in lines]
        output = [
            " | ".join(
                adjust(cell, width) for cell, width in zip(line, widths)
            ).rstrip()
            for line in lines
        ]
        output.insert(1, "   ".join("-" * width for width in widths))
        if len(self) > 20:
            output.append(f"... {len(self) - 20} more rows")
        return "\n".join(output)


@contextmanager
def batch():
    if _pending.get() is not None:
        yield
        return

    changed = set()
    token = _pending.set(changed)
    try:
        yield
        staged = [
            (table._stage(), table.path) for table in changed
        ]  # hope to crash here
        for temp, path in staged:
            temp.replace(path)
    except BaseException:
        for table in changed:
            table._read()
        raise
    finally:
        _pending.reset(token)
