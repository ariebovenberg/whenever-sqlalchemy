import datetime as stdlib_datetime
import os

import pytest
from sqlalchemy import (
    Column,
    Integer,
    Table,
    create_engine,
    func,
    insert,
    select,
    text,
)
from sqlalchemy.dialects import mssql, mysql, oracle, postgresql, sqlite
from sqlalchemy.dialects.mysql.mariadb import loader as mariadb_loader
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column
from whenever import (
    Date,
    Instant,
    OffsetDateTime,
    PlainDateTime,
    Time,
    ZonedDateTime,
    hours,
)

from whenever_sqlalchemy import (
    DateType,
    InstantType,
    PlainDateTimeType,
    TimeType,
    type_annotation_map as whenever_type_annotation_map,
)

_UTC = stdlib_datetime.timezone.utc
_SQLITE = sqlite.dialect()
# Set this to a SQLAlchemy URL, such as
# postgresql+psycopg://postgres:postgres@localhost/postgres,
# to also run the integration tests against PostgreSQL.
_POSTGRES_URL = os.environ.get("WHENEVER_SQLALCHEMY_POSTGRES_URL")


# ── Unit tests (no database) ─────────────────────────────────────────────────


class TestInstantType:
    def test_bind_none(self):
        assert InstantType().process_bind_param(None, _SQLITE) is None

    def test_result_none(self):
        assert InstantType().process_result_value(None, _SQLITE) is None

    def test_bind(self):
        instant = Instant.from_utc(2024, 6, 15, 12, 30, 0)
        result = InstantType().process_bind_param(instant, _SQLITE)
        assert result == stdlib_datetime.datetime(
            2024, 6, 15, 12, 30, tzinfo=_UTC
        )

    def test_result_aware(self):
        dt = stdlib_datetime.datetime(2024, 6, 15, 12, 30, tzinfo=_UTC)
        result = InstantType().process_result_value(dt, postgresql.dialect())
        assert result == Instant.from_utc(2024, 6, 15, 12, 30)

    @pytest.mark.parametrize(
        "dialect",
        [
            _SQLITE,
            mysql.dialect(),
            mariadb_loader("pymysql")(),
            oracle.dialect(),
        ],
    )
    def test_result_naive_read_as_utc(self, dialect):
        # These databases store the column without a time zone. InstantType
        # wrote UTC, so it reads the naive value back as UTC.
        dt = stdlib_datetime.datetime(2024, 6, 15, 12, 30)
        result = InstantType().process_result_value(dt, dialect)
        assert result == Instant.from_utc(2024, 6, 15, 12, 30)

    @pytest.mark.parametrize(
        "dialect", [postgresql.dialect(), mssql.dialect()]
    )
    def test_result_naive_rejected(self, dialect):
        # These databases store a time zone, so a naive value means the
        # column has none and its values aren't necessarily UTC.
        dt = stdlib_datetime.datetime(2024, 6, 15, 12, 30)
        with pytest.raises(ValueError, match="without a time zone"):
            InstantType().process_result_value(dt, dialect)

    def test_nanoseconds_truncated_to_microseconds(self):
        # 500 ns < 1 µs, so it is truncated away
        instant = Instant.from_utc(2024, 1, 1, nanosecond=1_500)
        t = InstantType()
        result = t.process_result_value(
            t.process_bind_param(instant, _SQLITE), _SQLITE
        )
        assert result == Instant.from_utc(2024, 1, 1, nanosecond=1_000)


class TestPlainDateTimeType:
    def test_bind_none(self):
        assert PlainDateTimeType().process_bind_param(None, _SQLITE) is None

    def test_result_none(self):
        assert PlainDateTimeType().process_result_value(None, _SQLITE) is None

    def test_bind(self):
        pdt = PlainDateTime(2024, 6, 15, 12, 30, 0)
        result = PlainDateTimeType().process_bind_param(pdt, _SQLITE)
        assert result == stdlib_datetime.datetime(2024, 6, 15, 12, 30, 0)
        assert result.tzinfo is None

    def test_result(self):
        dt = stdlib_datetime.datetime(2024, 6, 15, 12, 30, 0)
        result = PlainDateTimeType().process_result_value(dt, _SQLITE)
        assert result == PlainDateTime(2024, 6, 15, 12, 30, 0)

    def test_nanoseconds_truncated_to_microseconds(self):
        pdt = PlainDateTime(2024, 1, 1, nanosecond=1_500)
        t = PlainDateTimeType()
        result = t.process_result_value(
            t.process_bind_param(pdt, _SQLITE), _SQLITE
        )
        assert result == PlainDateTime(2024, 1, 1, nanosecond=1_000)


class TestDateType:
    def test_bind_none(self):
        assert DateType().process_bind_param(None, _SQLITE) is None

    def test_result_none(self):
        assert DateType().process_result_value(None, _SQLITE) is None

    def test_bind(self):
        d = Date(2024, 6, 15)
        result = DateType().process_bind_param(d, _SQLITE)
        assert result == stdlib_datetime.date(2024, 6, 15)

    def test_result(self):
        d = stdlib_datetime.date(2024, 6, 15)
        result = DateType().process_result_value(d, _SQLITE)
        assert result == Date(2024, 6, 15)


class TestTimeType:
    def test_bind_none(self):
        assert TimeType().process_bind_param(None, _SQLITE) is None

    def test_result_none(self):
        assert TimeType().process_result_value(None, _SQLITE) is None

    def test_bind(self):
        t = Time(12, 30, 45)
        result = TimeType().process_bind_param(t, _SQLITE)
        assert result == stdlib_datetime.time(12, 30, 45)

    def test_result(self):
        t = stdlib_datetime.time(12, 30, 45)
        result = TimeType().process_result_value(t, _SQLITE)
        assert result == Time(12, 30, 45)

    def test_nanoseconds_truncated_to_microseconds(self):
        t = Time(12, 30, 45, nanosecond=1_500)
        typ = TimeType()
        result = typ.process_result_value(
            typ.process_bind_param(t, _SQLITE), _SQLITE
        )
        assert result == Time(12, 30, 45, nanosecond=1_000)


@pytest.mark.parametrize(
    "column_type, value",
    [
        (InstantType(), ZonedDateTime(2024, 6, 15, 12, tz="Europe/Amsterdam")),
        (InstantType(), OffsetDateTime(2024, 6, 15, 12, offset=hours(2))),
        (InstantType(), PlainDateTime(2024, 6, 15, 12)),
        (InstantType(), stdlib_datetime.datetime(2024, 6, 15, tzinfo=_UTC)),
        (PlainDateTimeType(), Instant.from_utc(2024, 6, 15, 12)),
        (PlainDateTimeType(), stdlib_datetime.datetime(2024, 6, 15)),
        (DateType(), Instant.from_utc(2024, 6, 15, 23)),
        (DateType(), stdlib_datetime.date(2024, 6, 15)),
        (TimeType(), PlainDateTime(2024, 6, 15, 12)),
        (TimeType(), stdlib_datetime.time(12)),
    ],
)
def test_bind_rejects_other_types(column_type, value):
    with pytest.raises(TypeError, match=type(column_type).__name__):
        column_type.process_bind_param(value, _SQLITE)


@pytest.mark.parametrize(
    "column_type, expected",
    [
        (InstantType(), Instant),
        (PlainDateTimeType(), PlainDateTime),
        (DateType(), Date),
        (TimeType(), Time),
    ],
)
def test_python_type(column_type, expected):
    assert column_type.python_type is expected


def test_type_annotation_map_is_read_only():
    with pytest.raises(TypeError):
        whenever_type_annotation_map[int] = InstantType()


# ── Integration tests (full ORM and Core roundtrip) ──────────────────────────
#
# Each test runs on in-memory SQLite, and also on PostgreSQL if
# WHENEVER_SQLALCHEMY_POSTGRES_URL is set.


class _Base(DeclarativeBase):
    type_annotation_map = whenever_type_annotation_map


class _Event(_Base):
    __tablename__ = "event"
    id: Mapped[int] = mapped_column(primary_key=True)
    instant: Mapped[Instant | None]
    plain_dt: Mapped[PlainDateTime | None]
    date: Mapped[Date | None]
    time: Mapped[Time | None]


class _ServerDefaultEvent(_Base):
    __tablename__ = "server_default_event"
    id: Mapped[int] = mapped_column(primary_key=True)
    # server_default bypasses process_bind_param;
    # process_result_value still runs
    instant: Mapped[Instant] = mapped_column(
        server_default=func.current_timestamp()
    )
    plain_dt: Mapped[PlainDateTime] = mapped_column(
        server_default=func.current_timestamp()
    )


_core_event = Table(
    "core_event",
    _Base.metadata,
    Column("id", Integer, primary_key=True),
    Column("instant", InstantType),
    Column("plain_dt", PlainDateTimeType),
    Column("date", DateType),
    Column("time", TimeType),
)

_ROW = {
    "instant": Instant.from_utc(
        2024, 6, 15, 12, 30, 45, nanosecond=123_456_000
    ),
    "plain_dt": PlainDateTime(
        2023, 12, 31, 23, 59, 59, nanosecond=999_999_000
    ),
    "date": Date(2024, 1, 1),
    "time": Time(8, 0, 0, nanosecond=1_000),
}


@pytest.fixture(
    params=[
        pytest.param("sqlite://", id="sqlite"),
        pytest.param(
            _POSTGRES_URL,
            id="postgresql",
            marks=pytest.mark.skipif(
                _POSTGRES_URL is None,
                reason="WHENEVER_SQLALCHEMY_POSTGRES_URL is not set",
            ),
        ),
    ],
)
def engine(request):
    engine = create_engine(request.param)
    _Base.metadata.create_all(engine)
    yield engine
    _Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def session(engine):
    with Session(engine) as session:
        yield session


@pytest.mark.parametrize("field", _ROW)
def test_roundtrip(session, field):
    session.add(_Event(**{field: _ROW[field]}))
    session.commit()
    session.expire_all()
    assert getattr(session.scalars(select(_Event)).one(), field) == _ROW[field]


def test_null_values(session):
    session.add(_Event())
    session.commit()
    session.expire_all()
    result = session.scalars(select(_Event)).one()
    assert result.instant is None
    assert result.plain_dt is None
    assert result.date is None
    assert result.time is None


def test_core_table(engine):
    with engine.begin() as conn:
        conn.execute(insert(_core_event).values(**_ROW))
        result = conn.execute(select(_core_event)).one()
    assert result._asdict() == {"id": 1, **_ROW}


def test_where_clause(session):
    session.add_all([_Event(**_ROW), _Event()])
    session.commit()
    stmt = select(_Event.id).where(
        _Event.instant == _ROW["instant"],
        _Event.plain_dt == _ROW["plain_dt"],
        _Event.date == _ROW["date"],
        _Event.time == _ROW["time"],
    )
    assert session.scalars(stmt).all() == [1]


def test_server_default(session):
    # The database sets the values; process_result_value converts them.
    session.add(_ServerDefaultEvent())
    session.commit()
    session.expire_all()
    result = session.scalars(select(_ServerDefaultEvent)).one()
    assert isinstance(result.instant, Instant)
    assert isinstance(result.plain_dt, PlainDateTime)


def test_instant_from_column_without_time_zone(engine):
    if engine.dialect.name == "sqlite":
        pytest.skip("SQLite returns datetimes as text from a raw query")
    stmt = text("SELECT CAST('2024-06-15 12:00' AS TIMESTAMP) AS value")
    with engine.connect() as conn:
        with pytest.raises(ValueError, match="without a time zone"):
            conn.execute(stmt.columns(value=InstantType())).one()
