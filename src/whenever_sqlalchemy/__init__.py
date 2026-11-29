"""SQLAlchemy column types for ``whenever``."""

import datetime as _stdlib
from types import MappingProxyType
from typing import TypeVar

import sqlalchemy as _sa
from sqlalchemy.engine import Dialect
from sqlalchemy.types import TypeDecorator
from whenever import Date, Instant, PlainDateTime, Time

__all__ = [
    "DateType",
    "InstantType",
    "PlainDateTimeType",
    "TimeType",
    "type_annotation_map",
]

_UTC = _stdlib.timezone.utc
_T = TypeVar("_T")

# Dialects whose ``DateTime(timezone=True)`` column stores no time zone.
# Their drivers return naive datetimes, which hold the UTC values that
# InstantType wrote. On any other dialect, a naive value means the column
# has no time zone, and its values aren't necessarily UTC.
_NAIVE_UTC_DIALECTS = frozenset({"sqlite", "mysql", "mariadb", "oracle"})


def _require(value: object, cls: type[_T], column_type: str) -> _T:
    # Most whenever types have a ``to_stdlib()`` method, so without this
    # check a value of the wrong type is silently stored as something else.
    # For example, a ZonedDateTime in an InstantType column loses its offset
    # on databases that store datetimes without a timezone.
    if not isinstance(value, cls):
        raise TypeError(
            f"{column_type} accepts only whenever.{cls.__name__}, "
            f"got {type(value).__qualname__}"
        )
    return value


class InstantType(TypeDecorator[Instant]):
    """SQLAlchemy column type for :class:`~whenever.Instant`.

    Uses SQLAlchemy's ``DateTime(timezone=True)``: ``TIMESTAMP WITH TIME
    ZONE`` on PostgreSQL and ``DATETIMEOFFSET`` on SQL Server. Nanoseconds are
    truncated to microseconds on storage.

    SQLite, MySQL, MariaDB, and Oracle store this column without a time zone.
    On those databases, values are written in UTC and values without a time
    zone are read as UTC. On other databases, reading a value without a time
    zone raises :class:`ValueError`.
    """

    impl = _sa.DateTime(timezone=True)
    cache_ok = True

    @property
    def python_type(self) -> type[Instant]:
        return Instant

    def process_bind_param(
        self, value: Instant | None, dialect: Dialect
    ) -> _stdlib.datetime | None:
        if value is None:
            return None
        return _require(value, Instant, type(self).__name__).to_stdlib()

    def process_result_value(
        self, value: _stdlib.datetime | None, dialect: Dialect
    ) -> Instant | None:
        if value is None:
            return None
        if value.tzinfo is None:
            if dialect.name not in _NAIVE_UTC_DIALECTS:
                raise ValueError(
                    f"{type(self).__name__} read a datetime without a time "
                    f"zone from {dialect.name}. The column probably has no "
                    "time zone, for example TIMESTAMP WITHOUT TIME ZONE. "
                    "Change the column to store a time zone, "
                    "or use PlainDateTimeType."
                )
            value = value.replace(tzinfo=_UTC)
        return Instant(value)


class PlainDateTimeType(TypeDecorator[PlainDateTime]):
    """SQLAlchemy column type for :class:`~whenever.PlainDateTime`.

    Stored as ``TIMESTAMP`` (without timezone).
    Nanoseconds are truncated to microseconds on storage.
    """

    impl = _sa.DateTime(timezone=False)
    cache_ok = True

    @property
    def python_type(self) -> type[PlainDateTime]:
        return PlainDateTime

    def process_bind_param(
        self, value: PlainDateTime | None, dialect: Dialect
    ) -> _stdlib.datetime | None:
        if value is None:
            return None
        return _require(value, PlainDateTime, type(self).__name__).to_stdlib()

    def process_result_value(
        self, value: _stdlib.datetime | None, dialect: Dialect
    ) -> PlainDateTime | None:
        if value is None:
            return None
        return PlainDateTime(value)


class DateType(TypeDecorator[Date]):
    """SQLAlchemy column type for :class:`~whenever.Date`.

    Stored as ``DATE``.
    """

    impl = _sa.Date()
    cache_ok = True

    @property
    def python_type(self) -> type[Date]:
        return Date

    def process_bind_param(
        self, value: Date | None, dialect: Dialect
    ) -> _stdlib.date | None:
        if value is None:
            return None
        return _require(value, Date, type(self).__name__).to_stdlib()

    def process_result_value(
        self, value: _stdlib.date | None, dialect: Dialect
    ) -> Date | None:
        if value is None:
            return None
        return Date(value)


class TimeType(TypeDecorator[Time]):
    """SQLAlchemy column type for :class:`~whenever.Time`.

    Stored as ``TIME``.
    Nanoseconds are truncated to microseconds on storage.
    """

    impl = _sa.Time()
    cache_ok = True

    @property
    def python_type(self) -> type[Time]:
        return Time

    def process_bind_param(
        self, value: Time | None, dialect: Dialect
    ) -> _stdlib.time | None:
        if value is None:
            return None
        return _require(value, Time, type(self).__name__).to_stdlib()

    def process_result_value(
        self, value: _stdlib.time | None, dialect: Dialect
    ) -> Time | None:
        if value is None:
            return None
        return Time(value)


# Read-only, so that one user's additions don't leak into every other
# importer. Merge it into your own map with ``{**type_annotation_map, ...}``.
type_annotation_map = MappingProxyType(
    {
        Instant: InstantType(),
        PlainDateTime: PlainDateTimeType(),
        Date: DateType(),
        Time: TimeType(),
    }
)
