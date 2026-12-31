## { U-TEST

##
## === DEPENDENCIES
##

## stdlib
import shutil
import subprocess
import tempfile
import unittest
import unittest.mock

from pathlib import Path

## third-party
import numpy

from matplotlib import image as mpl_image

## personal
from huginn import manage_shell

## local
from saga import manage_figure, manage_video

##
## === HELPER FUNCTIONS
##

FFMPEG_IS_INSTALLED = shutil.which("ffmpeg") is not None


def _save_frames(
    *,
    frames_dir: Path,
    num_frames: int = 12,
    num_digits: int = 4,
) -> None:
    """Save frames of noise that brighten with time, 65 pixels wide and 49 high."""
    frames_dir.mkdir()
    rng = numpy.random.default_rng(seed=1)
    for frame_index in range(num_frames):
        brightness = (frame_index + 1) / num_frames
        frame = brightness * rng.random((49, 65, 3))
        mpl_image.imsave(frames_dir / f"frame_{frame_index:0{num_digits}d}.png", frame)


def _probe_video(
    video_path: Path,
) -> dict[str, str]:
    """Return what `ffprobe` measures of a video, by counting its frames rather than trusting its header."""
    result = subprocess.run(
        [
            "ffprobe",
            *("-v", "error", "-count_frames"),
            *("-show_entries", "stream=codec_name,width,height,nb_read_frames,avg_frame_rate,duration"),
            *("-of", "default=noprint_wrappers=1"),
            str(video_path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return dict(_line.split("=", 1) for _line in result.stdout.splitlines())


##
## === TEST SUITE
##


class _TestInScratchDirectory(unittest.TestCase):

    def setUp(
        self,
    ):
        scratch_directory = tempfile.TemporaryDirectory()
        self.addCleanup(scratch_directory.cleanup)
        self.scratch_dir = Path(scratch_directory.name)
        self.frames_dir = self.scratch_dir / "frames [x=0.5] 100%"


@unittest.skipUnless(FFMPEG_IS_INSTALLED, "needs `ffmpeg`")
class TestAnimateFramesToVideo(_TestInScratchDirectory):

    def test_mp4_is_h264_with_every_frame(
        self,
    ):
        _save_frames(frames_dir=self.frames_dir)
        video_path = self.scratch_dir / "new" / "movie.mp4"
        manage_video.animate_frames_to_video(
            frames_dir=self.frames_dir,
            video_path=video_path,
            frames_per_second=10,
        )
        video_info = _probe_video(video_path)
        self.assertEqual(video_info["codec_name"], "h264")
        self.assertEqual(video_info["nb_read_frames"], "12")
        self.assertEqual(video_info["avg_frame_rate"], "10/1")
        self.assertEqual((video_info["width"], video_info["height"]), ("64", "48"))

    def test_gif_keeps_every_frame_and_an_odd_size(
        self,
    ):
        _save_frames(frames_dir=self.frames_dir)
        video_path = self.scratch_dir / "movie.gif"
        manage_figure.animate_frames_to_video(
            frames_dir=self.frames_dir,
            video_path=video_path,
            frames_per_second=10,
        )
        video_info = _probe_video(video_path)
        self.assertEqual(video_info["codec_name"], "gif")
        self.assertEqual(video_info["nb_read_frames"], "12")
        self.assertEqual((video_info["width"], video_info["height"]), ("65", "49"))

    def test_fast_gif_drops_frames_and_keeps_its_speed(
        self,
    ):
        _save_frames(
            frames_dir=self.frames_dir,
            num_frames=100,
        )
        video_path = self.scratch_dir / "movie.gif"
        manage_video.animate_frames_to_video(
            frames_dir=self.frames_dir,
            video_path=video_path,
            frames_per_second=100,
        )
        video_info = _probe_video(video_path)
        self.assertEqual(video_info["nb_read_frames"], "50")
        self.assertAlmostEqual(float(video_info["duration"]), 1.0, places=2)

    def test_mpeg4_is_the_fallback(
        self,
    ):
        _save_frames(frames_dir=self.frames_dir)
        video_path = self.scratch_dir / "movie.mp4"
        with unittest.mock.patch.object(
            manage_video,
            "_check_h264_is_available",
            return_value=False,
        ):
            manage_video.animate_frames_to_video(
                frames_dir=self.frames_dir,
                video_path=video_path,
            )
        self.assertEqual(_probe_video(video_path)["codec_name"], "mpeg4")

    def test_numbers_without_leading_zeros_are_refused(
        self,
    ):
        _save_frames(
            frames_dir=self.frames_dir,
            num_digits=1,
        )
        with self.assertRaisesRegex(ValueError, "out of order"):
            manage_video.animate_frames_to_video(
                frames_dir=self.frames_dir,
                video_path=self.scratch_dir / "movie.mp4",
            )

    def test_no_frames_and_other_formats_are_refused(
        self,
    ):
        self.frames_dir.mkdir()
        with self.assertRaisesRegex(FileNotFoundError, "no frames found"):
            manage_video.animate_frames_to_video(
                frames_dir=self.frames_dir,
                video_path=self.scratch_dir / "movie.mp4",
            )
        with self.assertRaisesRegex(ValueError, "must end in"):
            manage_video.animate_frames_to_video(
                frames_dir=self.frames_dir,
                video_path=self.scratch_dir / "movie.avi",
            )


class TestFrameOrder(unittest.TestCase):

    def test_decimals_and_padded_numbers_are_in_order(
        self,
    ):
        for frame_names in (
            ["frame_0002.png", "frame_0010.png"],
            ["value=0.10.png", "value=0.9.png"],
            ["index=001-part=0.png", "index=002-part=0.png"],
        ):
            with self.subTest(frame_names=frame_names):
                manage_video._ensure_frames_sort_by_number([Path(_name) for _name in frame_names])


@unittest.skipUnless(FFMPEG_IS_INSTALLED, "needs `ffmpeg`")
class TestChangeVideo(_TestInScratchDirectory):

    def setUp(
        self,
    ):
        super().setUp()
        _save_frames(frames_dir=self.frames_dir)
        self.mp4_path = self.scratch_dir / "movie.mp4"
        self.gif_path = self.scratch_dir / "movie.gif"
        for video_path in (self.mp4_path, self.gif_path):
            manage_video.animate_frames_to_video(
                frames_dir=self.frames_dir,
                video_path=video_path,
                frames_per_second=10,
            )

    def test_extract_frames_returns_every_frame(
        self,
    ):
        for video_path in (self.mp4_path, self.gif_path):
            with self.subTest(video_path=video_path.name):
                extracted_dir = self.scratch_dir / f"{video_path.suffix[1:]} 100% frames"
                manage_video.extract_frames(
                    video_path=video_path,
                    frames_dir=extracted_dir,
                )
                frame_paths = sorted(extracted_dir.glob("frame_*.png"))
                self.assertEqual(len(frame_paths), 12)
                brightnesses = [float(mpl_image.imread(_path)[..., :3].mean()) for _path in frame_paths]
                self.assertEqual(brightnesses, sorted(brightnesses))

    def test_extract_frames_refuses_a_directory_with_files(
        self,
    ):
        with self.assertRaisesRegex(ValueError, "already holds files"):
            manage_video.extract_frames(
                video_path=self.mp4_path,
                frames_dir=self.frames_dir,
            )

    def test_convert_works_both_ways(
        self,
    ):
        for input_path, output_name, codec_name in (
            (self.mp4_path, "converted.gif", "gif"),
            (self.gif_path, "converted.mp4", "h264"),
        ):
            with self.subTest(output_name=output_name):
                output_path = self.scratch_dir / output_name
                manage_video.convert_video(
                    input_path=input_path,
                    output_path=output_path,
                )
                video_info = _probe_video(output_path)
                self.assertEqual(video_info["codec_name"], codec_name)
                self.assertEqual(video_info["nb_read_frames"], "12")
                self.assertAlmostEqual(float(video_info["duration"]), 1.2, places=1)

    def test_resize_keeps_the_proportions(
        self,
    ):
        for input_path in (self.mp4_path, self.gif_path):
            with self.subTest(input_path=input_path.name):
                output_path = self.scratch_dir / f"small{input_path.suffix}"
                manage_video.resize_video(
                    input_path=input_path,
                    output_path=output_path,
                    num_pixels_wide=32,
                )
                video_info = _probe_video(output_path)
                self.assertEqual((video_info["width"], video_info["height"]), ("32", "24"))
                self.assertEqual(video_info["nb_read_frames"], "12")

    def test_resize_refuses_an_odd_width_and_its_own_input(
        self,
    ):
        with self.assertRaisesRegex(ValueError, "must be even"):
            manage_video.resize_video(
                input_path=self.mp4_path,
                output_path=self.scratch_dir / "small.mp4",
                num_pixels_wide=33,
            )
        with self.assertRaisesRegex(ValueError, "must not replace the input"):
            manage_video.resize_video(
                input_path=self.mp4_path,
                output_path=self.mp4_path,
                num_pixels_wide=32,
            )

    def test_compress_makes_a_smaller_copy(
        self,
    ):
        for input_path in (self.mp4_path, self.gif_path):
            with self.subTest(input_path=input_path.name):
                output_path = self.scratch_dir / f"compressed{input_path.suffix}"
                manage_video.compress_video(
                    input_path=input_path,
                    output_path=output_path,
                )
                self.assertLess(output_path.stat().st_size, input_path.stat().st_size)

    def test_compress_keeps_no_copy_that_is_not_smaller(
        self,
    ):
        tiny_path = self.scratch_dir / "tiny.mp4"
        manage_shell.run_cmd_and_show_output(
            cmd_parts=[
                "ffmpeg",
                *("-v", "error"),
                *("-i", str(self.mp4_path)),
                *("-crf", "51"),
                str(tiny_path),
            ],
        )
        output_path = self.scratch_dir / "compressed.mp4"
        manage_video.compress_video(
            input_path=tiny_path,
            output_path=output_path,
        )
        self.assertTrue(tiny_path.is_file())
        self.assertFalse(output_path.exists())


##
## === ENTRY POINT
##

if __name__ == "__main__":
    unittest.main()

## } U-TEST
