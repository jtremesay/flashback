from pathlib import Path
from typing import Self

from pydantic import BaseModel, Field

from flashback.models import Group, Project, Scene, SceneOrGroup
from flashback.templating import env


class NinjaRule(BaseModel):
    name: str
    command: str


class NinjaBuild(BaseModel):
    out: Path
    rule: str
    deps: list[Path] = Field(default_factory=list)
    order_only: list[Path] = Field(default_factory=list)
    vars: dict[str, str] = Field(default_factory=dict)

    @classmethod
    def create_dir(cls, out: Path) -> Self:
        return cls(out=out, rule="create_dir")


def create_builds_for_scene(
    scene: Scene,
    path: Path,
    video_reference_file: Path,
    top_builds: list[Path] | None = None,
) -> list[NinjaBuild]:
    if scene.name == "todo":
        return []

    path /= scene.name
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
            "start": str(scene.reference_clip.start),
            "end": str(scene.reference_clip.end),
        },
    )
    builds.append(extract_clip)
    if top_builds is not None:
        top_builds.append(extract_clip.out)

    return builds


def create_builds_for_group(
    group: Group,
    path: Path,
    video_reference_file: Path,
    top_builds: list[Path] | None = None,
) -> list[NinjaBuild]:
    path /= group.name

    builds = []
    for scene_or_group in group.scenes:
        builds += create_builds_for_scene_or_group(
            scene_or_group,
            path,
            video_reference_file=video_reference_file,
            top_builds=top_builds,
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
            item, path, video_reference_file=video_reference_file, top_builds=top_builds
        )
    elif isinstance(item, Group):
        return create_builds_for_group(
            item, path, video_reference_file=video_reference_file, top_builds=top_builds
        )
    else:
        raise TypeError(f"Unsupported item type: {type(item)}")


def main():
    video_reference_file = Path("data/reference/flashback_720p_cropped.mp4")
    project = Project.load()
    rules: list[NinjaRule] = []
    top_builds: list[Path] = []
    builds = create_builds_for_scene_or_group(
        project.scenes,
        Path("."),
        video_reference_file=video_reference_file,
        top_builds=top_builds,
    )

    ctx = {
        "rules": rules,
        "builds": builds,
        "top_builds": top_builds,
        "custom_vars": {},
    }

    tpl = env.get_template("build.ninja")
    with open("build.ninja", "w") as f:
        f.write(tpl.render(**ctx) + "\n")
