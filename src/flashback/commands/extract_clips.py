from collections.abc import Iterable
from pathlib import Path
from xml.etree import ElementTree as ET

from flashback.models import Clip, Project


def extract_clips_from_root(kdenlive_file: Path) -> list[Clip]:
    root = ET.parse(kdenlive_file).getroot()

    resources: dict[str, str] = {}
    for chain_n in root.findall(".//chain"):
        chain_id = chain_n.attrib["id"]
        resource_n = chain_n.find("property[@name='resource']")
        assert resource_n is not None and resource_n.text is not None, (
            f"Resource property not found in chain {chain_id}"
        )
        print(f"Found resource for chain {chain_id}: {resource_n.text}")
        resources[chain_id] = resource_n.text

    for tractor_n in root.findall(".//tractor"):
        if (
            prop_name_n := tractor_n.find("property[@name='kdenlive:track_name']")
        ) is not None and prop_name_n.text == "main":
            print(f"Found main track in tractor with ID: {tractor_n.attrib['id']}")

            clips: list[Clip] = []
            for track_n in tractor_n.findall("track"):
                playlist_id = track_n.attrib["producer"]
                print(f"Found playlist ID for track: {playlist_id}")
                if (
                    playlist_n := root.find(f".//playlist[@id='{playlist_id}']")
                ) is None:
                    raise ValueError(f"Playlist with ID {playlist_id} not found")

                clips.extend(
                    [
                        Clip(
                            start=entry_n.attrib["in"],
                            end=entry_n.attrib["out"],
                        )
                        for entry_n in playlist_n.findall("entry")
                    ]
                )

            return clips

    raise ValueError("No main track found in any tractor")


def main(argv: Iterable[str] | None = None):
    project_dir = Path.cwd()
    project_file = project_dir / "flashback.json"

    print(f"Loading project from {project_file}")
    try:
        project = Project.load(project_file)
    except FileNotFoundError as e:
        print(f"Failed to load project file: {e}")
        return

    data_dir = project_dir / "data"
    kdenlive_file = data_dir / "flashback.kdenlive"

    print(f"Loading Kdenlive project from {kdenlive_file}")

    extracted_clips = sorted(
        extract_clips_from_root(kdenlive_file), key=lambda c: c.start
    )
    print(f"Extracted {len(extracted_clips)} clips")

    project_clips = sorted(
        project.scenes.iter_scenes(), key=lambda s: s.reference_clip.start
    )
    print(f"Project has {len(project_clips)} clips")

    # Check that all project clips exist in the extracted clips
    has_missing_clips = False
    for project_clip in project_clips:
        if not any(
            extracted_clip == project_clip.reference_clip
            for extracted_clip in extracted_clips
        ):
            print(
                f"Project clip {project_clip.name} ({project_clip.reference_clip.start} - {project_clip.reference_clip.end}) is missing in extracted clips"
            )
            has_missing_clips = True
    if has_missing_clips:
        print("Some project clips are missing in the extracted clips, aborting.")
        return

    # Extract the new clips has new scenes not in the project
    count = 0
    for extracted_clip in extracted_clips:
        if not any(
            extracted_clip == project_clip.reference_clip
            for project_clip in project_clips
        ):
            print(f"Extracting clip ({extracted_clip.start} - {extracted_clip.end})")
            count += 1
            project.scenes.create_scene(
                name=f"new_scene_{count:03}", reference_clip=extracted_clip
            )
    project.save(project_file)
