from collections.abc import Generator
from datetime import timedelta
from pathlib import Path
from typing import Self

from pydantic import BaseModel, Field, model_validator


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

    @classmethod
    def load(cls, file_path: Path) -> Self:
        with file_path.open() as f:
            return cls.model_validate_json(f.read())

    def save(self, file_path: Path) -> None:
        tmp_file_path = file_path.with_suffix(".tmp")
        with tmp_file_path.open("w") as f:
            f.write(self.model_dump_json(indent=2))

        tmp_file_path.rename(file_path)
