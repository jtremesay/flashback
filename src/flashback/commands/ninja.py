from pathlib import Path
from typing import Any, Self

from pydantic import BaseModel, Field

from flashback.models import (
    CUTSCENE_SIZE,
    FULL_SIZE,
    GAMEPLAY_SIZE,
    Group,
    Project,
    Scene,
    SceneOrGroup,
)
from flashback.templating import env


class NinjaRule(BaseModel):
    name: str
    command: str


class NinjaBuild(BaseModel):
    out: Path
    rule: str
    deps: list[Path] = Field(default_factory=list)
    order_only: list[Path] = Field(default_factory=list)
    vars: dict[str, Any] = Field(default_factory=dict)

    @classmethod
    def create_dir(cls, out: Path) -> Self:
        return cls(out=out, rule="create_dir")


def create_builds_for_scene(
    scene: Scene,
    path: Path,
    video_reference_file: Path,
) -> list[NinjaBuild]:
    if scene.name == "todo":
        return []

    path /= scene.name

    str_path = str(path)
    if str_path == "scenes/cutscenes/main_screen":
        crop_size = FULL_SIZE
    elif str_path.startswith("scenes/cutscenes/"):
        crop_size = CUTSCENE_SIZE
    elif str_path.startswith("scenes/level_"):
        crop_size = GAMEPLAY_SIZE
    else:
        raise ValueError(f"Unknown scene path: {str_path}")

    builds = []

    create_dir_scene_build = NinjaBuild(
        out=path,
        rule="create_dir",
    )
    builds.append(create_dir_scene_build)

    extract_clip = NinjaBuild(
        out=path / "reference.mp4",
        rule="extract_clip",
        deps=[video_reference_file],
        order_only=[path],
        vars={
            "start": scene.reference_clip.start,
            "end": scene.reference_clip.end,
            "crop": crop_size,
        },
    )
    builds.append(extract_clip)

    return builds


def create_builds_for_group(
    group: Group, path: Path, video_reference_file: Path
) -> list[NinjaBuild]:
    path /= group.name

    builds = []
    for scene_or_group in group.scenes:
        builds += create_builds_for_scene_or_group(
            scene_or_group,
            path,
            video_reference_file=video_reference_file,
        )

    return builds


def create_builds_for_scene_or_group(
    item: SceneOrGroup,
    path: Path,
    video_reference_file: Path,
    top_builds: list[Path] | None = None,
) -> list[NinjaBuild]:
    if isinstance(item, Scene):
        return create_builds_for_scene(
            item, path, video_reference_file=video_reference_file
        )
    elif isinstance(item, Group):
        return create_builds_for_group(
            item, path, video_reference_file=video_reference_file
        )
    else:
        raise TypeError(f"Unsupported item type: {type(item)}")


def main():
    video_reference_file = Path("data/reference/flashback_720p.mp4")
    project = Project.load()
    rules: list[NinjaRule] = []
    builds = create_builds_for_scene_or_group(
        project.scenes,
        Path("."),
        video_reference_file=video_reference_file,
    )

    ctx = {
        "rules": rules,
        "builds": builds,
        "custom_vars": {},
    }

    tpl = env.get_template("build.ninja")
    with open("build.ninja", "w") as f:
        f.write(tpl.render(**ctx) + "\n")
