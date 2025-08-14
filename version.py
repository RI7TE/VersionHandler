
from __future__ import annotations
import os,sys,ujson as json
from pathlib import Path
from typing import TYPE_CHECKING
sys.path.append(str(Path(__file__).absolute().parent).split('VersionHandler')[0])
if TYPE_CHECKING:
    import typing
import datetime as dt
from collections.abc import Sequence
from typing import TYPE_CHECKING, Callable, NamedTuple

from enum import Enum


from colorama import Back, Cursor, Fore, Style, init


init(autoreset=True)


def show(msg: str, color: str | None = "red") -> str:
    if color and isinstance(color, str):
        color = Fore.__dict__[color.upper()]
    else:
        color = color if color else Fore.RED
    if msg := color + Back.YELLOW + Style.BRIGHT + str(msg):
        print(msg)
    return msg


BASE_DIR = Path(__file__).absolute().parent
VERSION_FILE = BASE_DIR / ".__version__"
VERSION_DATA = BASE_DIR / "version.json"



class Releases(Enum):
    MAJOR = "major"
    MINOR = "minor"
    PATCH = "patch"

class Release(NamedTuple):
    MAJOR: float | int
    MINOR: float| int
    PATCH: float| int

    def __str__(self):
        return f"{self.MAJOR}.{self.MINOR}.{self.PATCH}"
    def __repr__(self):
        return f"Release({self.MAJOR}.{self.MINOR}.{self.PATCH})"


class Version(NamedTuple):
    major: Callable[[int|None],int]
    minor: Callable[[int | None], int]
    patch: Callable[[int | None], int]
    updated: Callable[..., datetime | str]
    release: Callable[..., Release]

def version(version_file:str | Path | None = None) -> Version:
    ver_data = (
        Path(version_file).read_text().strip().splitlines()
        if version_file else VERSION_FILE.read_text().strip().splitlines())
    _major = int(ver_data[0].split(".")[0])
    _minor = int(ver_data[0].split(".")[1])
    _patch = int(ver_data[0].split(".")[2])
    _updated = float(ver_data[1])
    def time_stamp() -> float:
        return dt.datetime.now(dt.UTC).timestamp()
    def major(n:int | None = None) -> int:
        nonlocal _major, _updated
        if _updated := time_stamp() if n else _updated:
            _major = n if n else _major
        return _major
    def minor(n: int | None = None) -> int:
        nonlocal _minor, _updated
        if _updated := time_stamp() if n else _updated:
            _minor = n if n else _minor
        return _minor
    def patch(n: int | None = None) -> int:
        nonlocal _patch, _updated
        if _updated := time_stamp() if n else _updated:
            _patch = n if n else _patch
        return _patch
    def updated() -> str:
        return dt.datetime.fromtimestamp(float(_updated), dt.UTC).isoformat()
    def release():
        return Release(major(),minor(),patch())
    return Version(major, minor, patch, updated, release)

_RT = Release | tuple[float, float, float] | str

class VersionHandler:
    _filename_: str = ".__version__"
    _data_filename_:str= "version.json"
    def __init__(self, app_directory:Path | str):
        self._app_directory = Path(app_directory)
        self.version:Version = version()
        self._version_file = self._app_directory / self._filename_
        self._data_file = self._app_directory / self._data_filename_
        if not self._version_file.exists():
            self._version_file.write_text("0.0.0\n0")
        self._data_file = self._app_directory / self._data_filename_
        if not self._data_file.exists():
            self._data_file.write_text(self.make_version_data(self.version.release()))


    def __call__(self, **kwds):
        major = kwds.get("major")
        minor = kwds.get("minor")
        patch = kwds.get("patch")
        release = kwds.get("release")
        if major:
            self.version.major(major)
        if minor:
            self.version.minor(minor)
        if patch:
            self.version.patch(patch)
        elif release:
            major, minor, patch = self._parse_release(release)
            self.version.major(major)
            self.version.minor(minor)
            self.version.patch(patch)
        self.save_version(self.version.release(), self.make_timestamp())
        return self
    def _parse_release(self, release:str):
        return Release(*tuple(map(int, release.split("."))))
    def make_timestamp(self)->float:
        return dt.datetime.now(dt.UTC).timestamp()

    def make_datetime(self)->str:
        return dt.datetime.now(dt.UTC).isoformat()

    def convert_timestamp(self, timestamp: str | float) -> str:
        return dt.datetime.fromtimestamp(float(timestamp),dt.UTC).isoformat()
    @property
    def release(self) -> _RT:
        return self.version.release()

    @property
    def updated_at(self) -> datetime | str:
        return self.version.updated()

    @property
    def data_file(self) -> Path:
        return self._data_file
    @property
    def version_file(self) -> Path:
        return self._version_file

    @property
    def current_version(self):
        return json.loads(self.data_file.read_text())["current"][0]["version"]

    @property
    def version_tuple(self) -> _RT:
        return self._parse_release(self.current_version)

    @property
    def previous_version(self):
        return json.loads(self.data_file.read_text())["previous"][0]["version"]

    @property
    def previous_updated(self):
        return json.loads(self.data_file.read_text())["previous"][1]["updated"]

    def save_version(
        self, release: _RT, updated_at: str | datetime | float
    ):
        self._version_file.write_text(f"{release}\n{updated_at}")
        self._data_file.write_text(self.make_version_data(release))

    update = __call__

    def _make_version_data(self, release:_RT, updated_at:str | datetime):
        return f'{{"version": "{release}"}}', f'{{"updated": "{updated_at}"}}'


    def make_version_data(self, new_release: _RT) -> str:
        old_version = self.version.release()
        old_time = self.updated_at
        new_time = self.make_datetime()
        old_data = self._make_version_data(old_version, old_time)
        new_data = self._make_version_data(new_release, new_time)
        return f'''{{

        "current": [
         {new_data[0]},
         {new_data[1]}
        ],
        "previous": [
            {old_data[0]},
            {old_data[1]}
        ]
        }}
        '''
    def __str__(self) -> str:
        return str(self.current_version)

    def __repr__(self) -> str:
        return f"Version({self.version.release()})"

    def __eq__(self, other:VersionHandler ) -> bool:
        return self.version_tuple == other.version_tuple

    def __ne__(self, other: VersionHandler) -> bool:
        return self.version_tuple != other.version_tuple

    def __lt__(self, other: VersionHandler):
        return self.version_tuple < other.version_tuple

    def __le__(self, other: VersionHandler):
        return self.version_tuple <= other.version_tuple

    def __gt__(self, other: VersionHandler):
        return self.version_tuple > other.version_tuple

    def __ge__(self, other: VersionHandler):
        return self.version_tuple >= other.version_tuple

    def __hash__(self) -> int:
        return hash(self.version_tuple)

    def __iadd__(self, n:Sequence | float)->VersionHandler:
        if isinstance(n, str):
            n = self._parse_release(n)
        elif isinstance(n, (int,float)):
            self.__call__(major=n)
            return self
        if len(n) == 1:
            self.__call__(major=n)
            return self
        if len(n) == 2:
            self.__call__(major=n[0], minor=n[1])
            return self
        if len(n) == 3:
            self.__call__(major=n[0], minor=n[1], patch=n[2])
            return self
        return self

    def rollback(self, version: _RT| float | None = None, *, release_type: Releases | None = Releases.MAJOR):
        release_type = release_type or Releases.MAJOR
        _maj, _min, _pat = self.version.release()
        if version and isinstance(version, (int,float)):
            if release_type == Releases.MAJOR:
                _maj = version
            elif release_type == Releases.MINOR:
                _min = version
            elif release_type == Releases.PATCH:
                _pat = version
        elif version and isinstance(version, str):
            _maj, _min, _pat = self._parse_release(version)
        elif version and isinstance(version, (Release, tuple)):
            _maj, _min, _pat = version
        if version:
            version = Release(_maj, _min, _pat)
            self.save_version(version, self.make_timestamp())
        else:
            self.save_version(self.previous_version, self.make_timestamp())
        return self

if __name__ == "__main__":
    ver1 = VersionHandler(BASE_DIR)
    ver2 = VersionHandler(BASE_DIR)
    show(ver1.current_version)
    show(ver2.current_version)
    ver1 = ver1.rollback((0,1,0))
    show(ver1.current_version)



