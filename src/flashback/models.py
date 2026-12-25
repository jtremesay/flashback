from collections.abc import Generator
from datetime import timedelta
from pathlib import Path
from typing import Self

from pydantic import BaseModel, Field, model_validator


class CropSize(BaseModel):
    width: int
    height: int
    x: int = 0
    y: int = 0

    def __str__(self) -> str:
        return f"{self.width}:{self.height}:{self.x}:{self.y}"


FULL_SIZE = CropSize(width=1028, height=720)
GAMEPLAY_SIZE = CropSize(width=822, height=FULL_SIZE.height, x=103)
CUTSCENE_SIZE = CropSize(
    width=770, height=GAMEPLAY_SIZE.height, x=GAMEPLAY_SIZE.x, y=410
)


class Clip(BaseModel):
    start: timedelta
    end: timedelta

    @model_validator(mode="after")
    def check_time_out(self) -> Self:
        if self.end < self.start:
            raise ValueError("end must be greater than or equal to start")

        return self

    @property
    def duration(self) -> timedelta:
        return self.end - self.start

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Clip):
            return NotImplemented

        return self.start == other.start and self.end == other.end


class Scene(BaseModel):
    name: str
    reference_clip: Clip


class Group(BaseModel):
    name: str
    scenes: SceneOrGroupList = Field(default_factory=list)

    def create_scene(self, name: str, reference_clip: Clip) -> Scene:
        scene = Scene(name=name, reference_clip=reference_clip)
        self.add_scene(scene)

        return scene

    def add_scene(self, scene: SceneOrGroup) -> None:
        self.scenes.append(scene)

    def add_scenes(self, scenes: SceneOrGroupList) -> None:
        self.scenes.extend(scenes)

    def iter_scenes(self) -> Generator[Scene]:
        for scene in self.scenes:
            if isinstance(scene, Group):
                yield from scene.iter_scenes()
            else:
                yield scene


type SceneOrGroup = Scene | Group
type SceneOrGroupList = list[SceneOrGroup]


class Project(BaseModel):
    scenes: Group = Field(default_factory=lambda: Group(name="scenes"))
    _load_file_path: Path | None = None

    @classmethod
    def load(cls, file_path: Path = Path("flashback.json")) -> Self:
        with file_path.open() as f:
            p = cls.model_validate_json(f.read())
            p._load_file_path = file_path
            return p

    def save(self, file_path: Path | None = None) -> None:
        if file_path is None:
            if self._load_file_path is None:
                raise ValueError("No file path specified and no file was loaded")

            file_path = self._load_file_path

        tmp_file_path = file_path.with_suffix(".tmp")
        with tmp_file_path.open("w") as f:
            f.write(self.model_dump_json(indent=2))

        tmp_file_path.rename(file_path)
