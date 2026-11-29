# Changelog

## 0.2.0 (2026-11-29)

**Breaking changes**

- Column types accept only their own `whenever` type and raise `TypeError`
  for other values. Before, a `ZonedDateTime` or `OffsetDateTime` in an
  `InstantType` column was stored without a `TypeError`. On databases that
  store the column without a time zone, such as SQLite, the stored instant
  was off by the UTC offset.
- `type_annotation_map` is read-only. Merge it into your own map with
  `{**type_annotation_map, ...}` instead of changing it in place.
- `from whenever_sqlalchemy import *` imports only the column types and
  `type_annotation_map`.
- `InstantType` raises `ValueError` when it reads a datetime without a time
  zone on a database that stores time zones, such as PostgreSQL. Before, it
  read the value as UTC, which is wrong for a `TIMESTAMP WITHOUT TIME ZONE`
  column whose values aren't UTC. SQLite, MySQL, MariaDB, and Oracle store
  the column without a time zone, so on those databases values without a time
  zone are still read as UTC.
- Requires whenever 0.11 or later, SQLAlchemy 2.0 or later, and Python 3.11
  or later.
- The `dev` extra is removed. Development dependencies are in the `dev`
  dependency group: `pip install -e . --group dev`.

**Improvements**

- The column types are generic `TypeDecorator`s, so type checkers infer the
  `whenever` type in expressions such as `cast(x, InstantType())`.
- Supports Python 3.15.
- The README shows how to store a `ZonedDateTime` so that you can decide
  later how to handle time zone rule changes.

**Fixes**

- `python_type` returns the `whenever` class, for example `Instant`.
- The build requires setuptools 77 or later, which supports the `license`
  field.
- The changelog link in the package metadata points to this repository.

## 0.1.0 (2026-04-05)

Initial release.

- `InstantType` — maps `Instant` to ``TIMESTAMP WITH TIME ZONE``
- `PlainDateTimeType` — maps `PlainDateTime` to ``TIMESTAMP``
- `DateType` — maps `Date` to ``DATE``
- `TimeType` — maps `Time` to ``TIME``
- `type_annotation_map` — ready-to-use dict for SQLAlchemy 2.x `Mapped[]` annotations
