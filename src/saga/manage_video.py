## { MODULE

##
## === DEPENDENCIES
##

## stdlib
import pathlib
import re
import shutil
import tempfile

from dataclasses import dataclass
from fractions import Fraction

## personal (remote)
from heimdall import validate_types
from huginn import manage_cli, manage_log, manage_shell

##
## === DATA TYPES
##


@dataclass(frozen=True)
class _VideoQuality:
    """
    How much detail to give up for a smaller file, in the terms of each format.

    Fields
    ---
    - `h264_crf`, `mpeg4_quantiser`:
        Lower keeps more detail.

    - `gif_num_colors`:
        How many colours the whole GIF shares; at most 256.

    - `gif_dither`:
        How the missing colours are imitated; a regular pattern makes a smaller file than scattered dots.
    """
    h264_crf: int
    mpeg4_quantiser: int
    gif_num_colors: int
    gif_dither: str


##
## === CONSTANTS
##

VIDEO_SUFFIXES: tuple[str, ...] = (".mp4", ".gif")
MAX_GIF_FRAMES_PER_SECOND: int = 50  # a GIF counts in 1/100 s, and browsers slow down frames shorter than 2/100 s

_STANDARD_QUALITY = _VideoQuality(
    h264_crf=18,
    mpeg4_quantiser=3,
    gif_num_colors=256,
    gif_dither="sierra2_4a",
)
_COMPRESSED_QUALITY = _VideoQuality(
    h264_crf=28,
    mpeg4_quantiser=8,
    gif_num_colors=64,
    gif_dither="bayer:bayer_scale=4",
)

_FFMPEG_CMD_START: list[manage_shell.CmdPart] = [
    "ffmpeg",
    "-hide_banner",
    "-nostdin",  # never wait for the keyboard
    ("-loglevel", "error"),
    "-y",  # overwrite output
]

##
## === INPUT CHECKS
##


def _ensure_ffmpeg_is_installed() -> None:
    for program_name in ("ffmpeg", "ffprobe"):
        program_is_installed = shutil.which(program_name) is not None
        if not program_is_installed:
            raise FileNotFoundError(f"`{program_name}` not found; install `ffmpeg`, or load its module on a cluster.")


def _ensure_video_suffix(
    video_path: pathlib.Path,
) -> None:
    if video_path.suffix not in VIDEO_SUFFIXES:
        raise ValueError(f"a video must end in `.mp4` or `.gif`; got {video_path}.")


def _ensure_file_exists(
    file_path: pathlib.Path,
) -> None:
    file_exists = file_path.is_file()
    if not file_exists:
        raise FileNotFoundError(f"file not found: {file_path}.")


def _ensure_paths_differ(
    *,
    input_path: pathlib.Path,
    output_path: pathlib.Path,
) -> None:
    paths_are_same = input_path.resolve() == output_path.resolve()
    if paths_are_same:
        raise ValueError(f"the output must not replace the input while it is being read; got {output_path} for both.")


def _split_name_at_numbers(
    frame_path: pathlib.Path,
) -> list[tuple[float, str]]:
    """Return the name as numbers and texts, so that names sort by their numbers: `frame_2` before `frame_10`."""
    name_parts = re.findall(r"(\d+(?:\.\d+)?)|(\D+)", frame_path.name)
    return [(float(_number or -1), _text) for _number, _text in name_parts]


def _ensure_frames_sort_by_number(
    frame_paths: list[pathlib.Path],
) -> None:
    """Raise if `ffmpeg`, which reads frames in alphabetical order, would play them out of order."""
    paths_by_number = sorted(frame_paths, key=_split_name_at_numbers)
    for path_by_name, path_by_number in zip(sorted(frame_paths), paths_by_number, strict=True):
        if path_by_name != path_by_number:
            raise ValueError(
                f"frames would play out of order: {path_by_name.name} sorts before {path_by_number.name}; "
                + "pad the numbers with zeros to the same length, e.g. `frame_0002.png`.",
            )


##
## === VIDEO PROPERTIES
##


def _get_frames_per_second(
    video_path: pathlib.Path,
) -> float | None:
    """Return the average number of frames per second; `None` when the file does not say."""
    frame_rate_text = manage_shell.query_cmd_and_capture_output(
        cmd_parts=[
            "ffprobe",
            ("-v", "error"),
            ("-select_streams", "v:0"),
            ("-show_entries", "stream=avg_frame_rate"),
            ("-of", "default=noprint_wrappers=1:nokey=1"),
            str(video_path.resolve()),
        ],
    )
    if frame_rate_text in ("", "0/0"):
        return None
    return float(Fraction(frame_rate_text))


def _check_h264_is_available() -> bool:
    encoders_text = manage_shell.query_cmd_and_capture_output(cmd_parts=["ffmpeg", "-hide_banner", "-encoders"])
    return "libx264 " in encoders_text


##
## === SAVING VIDEOS
##


def _create_directory(
    directory: pathlib.Path,
) -> None:
    """Create the directory if needed; a dry run of a huginn tool creates nothing."""
    if manage_cli.get_built_in_params().dry_run:
        return
    directory.mkdir(
        parents=True,
        exist_ok=True,
    )


def _save_mp4(
    *,
    input_cmd_parts: list[manage_shell.CmdPart],
    filters: list[str],
    video_path: pathlib.Path,
    video_quality: _VideoQuality,
    working_directory: pathlib.Path | None,
    timeout_seconds: float | None,
) -> None:
    codec_cmd_parts: list[manage_shell.CmdPart]
    h264_is_available = _check_h264_is_available()
    if h264_is_available:
        codec_cmd_parts = [
            ("-c:v", "libx264"),
            ("-crf", str(video_quality.h264_crf)),
        ]
    else:
        manage_log.log_outcome(
            "This `ffmpeg` cannot write H.264; using MPEG-4, which most browsers do not play.",
            status=manage_log.OutcomeStatus.WARNING,
        )
        codec_cmd_parts = [
            ("-c:v", "mpeg4"),
            ("-q:v", str(video_quality.mpeg4_quantiser)),
        ]
    even_size_filter = "scale=trunc(iw/2)*2:trunc(ih/2)*2"  # both codecs need an even width and height
    manage_shell.run_cmd_and_show_output(
        cmd_parts=[
            *_FFMPEG_CMD_START,
            *input_cmd_parts,
            ("-vf", ",".join([*filters, even_size_filter])),
            *codec_cmd_parts,
            ("-pix_fmt", "yuv420p"),  # broad compatibility
            ("-movflags", "+faststart"),  # lets a browser start before the whole file has arrived
            str(video_path.resolve()),
        ],
        working_directory=working_directory,
        timeout_seconds=timeout_seconds,
    )


def _save_gif(
    *,
    input_cmd_parts: list[manage_shell.CmdPart],
    filters: list[str],
    video_path: pathlib.Path,
    video_quality: _VideoQuality,
    working_directory: pathlib.Path | None,
    timeout_seconds: float | None,
) -> None:
    """Save a GIF in two passes, colours first; one pass would hold every frame in memory."""
    with tempfile.TemporaryDirectory() as palette_dir:
        palette_path = pathlib.Path(palette_dir) / "palette.png"
        palette_filter = f"palettegen=max_colors={video_quality.gif_num_colors}"
        manage_shell.run_cmd_and_show_output(
            cmd_parts=[
                *_FFMPEG_CMD_START,
                *input_cmd_parts,
                ("-vf", ",".join([*filters, palette_filter])),
                str(palette_path),
            ],
            working_directory=working_directory,
            timeout_seconds=timeout_seconds,
        )
        frame_filters = ",".join(filters) or "null"
        manage_shell.run_cmd_and_show_output(
            cmd_parts=[
                *_FFMPEG_CMD_START,
                *input_cmd_parts,
                ("-i", str(palette_path)),
                ("-lavfi", f"[0:v]{frame_filters}[frames];[frames][1:v]paletteuse=dither={video_quality.gif_dither}"),
                str(video_path.resolve()),
            ],
            working_directory=working_directory,
            timeout_seconds=timeout_seconds,
        )


def _save_video(
    *,
    input_cmd_parts: list[manage_shell.CmdPart],
    video_path: pathlib.Path,
    filters: list[str] | None = None,
    video_quality: _VideoQuality = _STANDARD_QUALITY,
    working_directory: pathlib.Path | None = None,
    timeout_seconds: float | None = None,
) -> None:
    """Save the input as the format that `video_path` ends in, and create its parent directory if needed."""
    if filters is None:
        filters = []
    if video_path.suffix == ".gif":
        save_fn = _save_gif
    else:
        save_fn = _save_mp4
    _create_directory(video_path.parent)
    save_fn(
        input_cmd_parts=input_cmd_parts,
        filters=filters,
        video_path=video_path,
        video_quality=video_quality,
        working_directory=working_directory,
        timeout_seconds=timeout_seconds,
    )


def _limit_gif_frame_rate(
    *,
    frames_per_second: float | None,
    video_path: pathlib.Path,
) -> list[str]:
    """Return the filter that drops the frames that a GIF is too slow to show; empty when it can show them all."""
    if (video_path.suffix != ".gif") or (frames_per_second is None):
        return []
    if frames_per_second <= MAX_GIF_FRAMES_PER_SECOND:
        return []
    manage_log.log_note(
        f"a GIF shows at most {MAX_GIF_FRAMES_PER_SECOND} frames per second; "
        + f"dropping some of the {frames_per_second:g}, so that it plays at the same speed.",
    )
    return [f"fps={MAX_GIF_FRAMES_PER_SECOND}"]


def _log_saved_video(
    video_path: pathlib.Path,
) -> None:
    manage_log.log_outcome(
        "Saved video.",
        status=manage_log.OutcomeStatus.SUCCESS,
        items={"file": str(video_path)},
    )


##
## === FRAMES
##


def animate_frames_to_video(
    *,
    frames_dir: str | pathlib.Path,
    video_path: str | pathlib.Path,
    pattern: str = "frame_*.png",
    frames_per_second: int = 30,
    timeout_seconds: float | None = None,
) -> None:
    """
    Join the frames in `frames_dir` that match `pattern` into an `.mp4` or a `.gif`, in the order of their names.

    Raises when numbers without leading zeros would put the frames out of order. Creates the parent directory of
    `video_path` if needed. Needs `ffmpeg`.
    """
    frames_dir = pathlib.Path(frames_dir)
    video_path = pathlib.Path(video_path)
    _ensure_ffmpeg_is_installed()
    _ensure_video_suffix(video_path)
    validate_types.ensure_finite_int(
        param=frames_per_second,
        param_name="frames_per_second",
        require_positive=True,
        allow_zero=False,
    )
    frame_paths = list(frames_dir.glob(pattern))
    if len(frame_paths) == 0:
        raise FileNotFoundError(f"no frames found: `{pattern}`; searched in {frames_dir}.")
    _ensure_frames_sort_by_number(frame_paths)
    _save_video(
        input_cmd_parts=[
            ("-framerate", str(frames_per_second)),
            ("-pattern_type", "glob"),
            ("-i", pattern),
        ],
        filters=_limit_gif_frame_rate(
            frames_per_second=frames_per_second,
            video_path=video_path,
        ),
        video_path=video_path,
        working_directory=frames_dir,  # a `*` or `[` in the name of the directory would be read as a pattern
        timeout_seconds=timeout_seconds,
    )
    manage_log.log_outcome(
        "Saved video.",
        status=manage_log.OutcomeStatus.SUCCESS,
        items={
            "file": str(video_path),
            "frames": len(frame_paths),
            "frames per second": frames_per_second,
        },
    )


def extract_frames(
    *,
    video_path: str | pathlib.Path,
    frames_dir: str | pathlib.Path,
) -> None:
    """
    Save every frame of a video or GIF as `frame_<number>.png` in `frames_dir`, which is created if needed.

    Raises when `frames_dir` already holds files, since old frames would mix with the new ones. Needs `ffmpeg`.
    """
    video_path = pathlib.Path(video_path)
    frames_dir = pathlib.Path(frames_dir)
    _ensure_ffmpeg_is_installed()
    _ensure_file_exists(video_path)
    directory_has_files = frames_dir.is_dir() and any(frames_dir.iterdir())
    if directory_has_files:
        raise ValueError(f"directory already holds files, which would mix with the frames: {frames_dir}.")
    frames_per_second = _get_frames_per_second(video_path)
    _create_directory(frames_dir)
    manage_shell.run_cmd_and_show_output(
        cmd_parts=[
            *_FFMPEG_CMD_START,
            ("-i", str(video_path.resolve())),
            ("-fps_mode", "passthrough"),  # each frame once, however long it is shown
            "frame_%06d.png",
        ],
        working_directory=frames_dir,  # a `%` in the name of the directory would be read as a number
    )
    items: dict[str, object] = {
        "directory": str(frames_dir),
        "frames": len(list(frames_dir.glob("frame_*.png"))),
    }
    if frames_per_second is not None:
        items["frames per second"] = f"{frames_per_second:.4g}"
    manage_log.log_outcome(
        "Saved frames.",
        status=manage_log.OutcomeStatus.SUCCESS,
        items=items,
    )


##
## === CHANGING A VIDEO
##


def convert_video(
    *,
    input_path: str | pathlib.Path,
    output_path: str | pathlib.Path,
) -> None:
    """Save a video or GIF as the format that `output_path` ends in, `.mp4` or `.gif`; needs `ffmpeg`."""
    input_path = pathlib.Path(input_path)
    output_path = pathlib.Path(output_path)
    _ensure_ffmpeg_is_installed()
    _ensure_file_exists(input_path)
    _ensure_video_suffix(output_path)
    if input_path.suffix == output_path.suffix:
        raise ValueError(f"the input is already a `{input_path.suffix}`: {input_path}.")
    _save_video(
        input_cmd_parts=[("-i", str(input_path.resolve()))],
        filters=_limit_gif_frame_rate(
            frames_per_second=_get_frames_per_second(input_path),
            video_path=output_path,
        ),
        video_path=output_path,
    )
    _log_saved_video(output_path)


def resize_video(
    *,
    input_path: str | pathlib.Path,
    output_path: str | pathlib.Path,
    num_pixels_wide: int,
) -> None:
    """Save a copy of a video or GIF at another width, with the height in proportion; needs `ffmpeg`."""
    input_path = pathlib.Path(input_path)
    output_path = pathlib.Path(output_path)
    _ensure_ffmpeg_is_installed()
    _ensure_file_exists(input_path)
    _ensure_video_suffix(output_path)
    _ensure_paths_differ(
        input_path=input_path,
        output_path=output_path,
    )
    validate_types.ensure_finite_int(
        param=num_pixels_wide,
        param_name="num_pixels_wide",
        require_positive=True,
        allow_zero=False,
    )
    width_is_odd = num_pixels_wide % 2 == 1
    if (output_path.suffix == ".mp4") and width_is_odd:
        raise ValueError(f"the width of an `.mp4` must be even; got `{num_pixels_wide}`.")
    if output_path.suffix == ".mp4":
        height_text = "-2"  # in proportion, and even
    else:
        height_text = "-1"  # in proportion
    _save_video(
        input_cmd_parts=[("-i", str(input_path.resolve()))],
        filters=[f"scale={num_pixels_wide}:{height_text}:flags=lanczos"],
        video_path=output_path,
    )
    _log_saved_video(output_path)


def compress_video(
    *,
    input_path: str | pathlib.Path,
    output_path: str | pathlib.Path,
) -> None:
    """
    Save a copy of a video or GIF with less detail, at the same width and height; needs `ffmpeg`.

    When the copy is not smaller, it is deleted, and only the original is left.
    """
    input_path = pathlib.Path(input_path)
    output_path = pathlib.Path(output_path)
    _ensure_ffmpeg_is_installed()
    _ensure_file_exists(input_path)
    _ensure_video_suffix(output_path)
    _ensure_paths_differ(
        input_path=input_path,
        output_path=output_path,
    )
    _save_video(
        input_cmd_parts=[("-i", str(input_path.resolve()))],
        video_path=output_path,
        video_quality=_COMPRESSED_QUALITY,
    )
    if manage_cli.get_built_in_params().dry_run:
        _log_saved_video(output_path)
        return
    num_bytes_before = input_path.stat().st_size
    num_bytes_after = output_path.stat().st_size
    if num_bytes_after >= num_bytes_before:
        output_path.unlink()
        manage_log.log_outcome(
            "Already as small as compressing makes it; no copy was kept.",
            status=manage_log.OutcomeStatus.SKIPPED,
            items={"file": str(input_path)},
        )
        return
    manage_log.log_outcome(
        "Saved video.",
        status=manage_log.OutcomeStatus.SUCCESS,
        items={
            "file": str(output_path),
            "size": f"{num_bytes_before / 1e6:.2f} MB -> {num_bytes_after / 1e6:.2f} MB",
        },
    )


## } MODULE
