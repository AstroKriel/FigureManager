## { U-TEST

##
## === DEPENDENCIES
##

## stdlib
import unittest

## third-party
import numpy

from matplotlib import pyplot as mpl_pyplot
from numpy.typing import NDArray

## personal (remote)
from heimdall import bounds_types

## local
from saga import (
    color_palettes,
    manage_figure,
    plot_data,
)

##
## === CONSTANTS
##

_AXIS0_BOUNDS = bounds_types.StrictlyIncreasingBounds(
    lower=0.0,
    upper=1.0,
)
_AXIS1_BOUNDS = bounds_types.StrictlyIncreasingBounds(
    lower=-2.0,
    upper=2.0,
)

## values and texture of an image
_IMAGE_SHAPE = (4, 8)
_RANDOM_GENERATOR = numpy.random.default_rng(seed=1)
_ARRAY_2D = _RANDOM_GENERATOR.random(_IMAGE_SHAPE)
_TEXTURE_ARRAY_2D = _RANDOM_GENERATOR.random(_IMAGE_SHAPE)

##
## === HELPER FUNCTIONS
##


def _make_marked_rgb_image() -> plot_data.RGBImage:
    """A 4 x 3 black image indexed [x, y], red at (x=3, y=0) and green at (x=0, y=2)."""
    red = numpy.zeros((4, 3))
    green = numpy.zeros((4, 3))
    blue = numpy.zeros((4, 3))
    red[3, 0] = 1.0
    green[0, 2] = 1.0
    return plot_data.RGBImage(
        red=red,
        green=green,
        blue=blue,
    )


def _make_array_axes(
    *,
    data_format: plot_data.DataFormat,
) -> plot_data.ArrayAxes:
    return plot_data.ArrayAxes(
        data_format=data_format,
        axis0_bounds=_AXIS0_BOUNDS,
        axis1_bounds=_AXIS1_BOUNDS,
    )


##
## === TEST SUITE
##


class TestArrayAxes(unittest.TestCase):

    def test_xy_maps_axis0_to_x(
        self,
    ):
        array_axes = plot_data.ArrayAxes(
            data_format="xy",
            axis0_bounds=_AXIS0_BOUNDS,
            axis1_bounds=_AXIS1_BOUNDS,
        )
        self.assertEqual(
            array_axes.x_bounds,
            _AXIS0_BOUNDS,
        )
        self.assertEqual(
            array_axes.y_bounds,
            _AXIS1_BOUNDS,
        )

    def test_ij_maps_axis0_to_y(
        self,
    ):
        array_axes = plot_data.ArrayAxes(
            data_format="ij",
            axis0_bounds=_AXIS0_BOUNDS,
            axis1_bounds=_AXIS1_BOUNDS,
        )
        self.assertEqual(
            array_axes.x_bounds,
            _AXIS1_BOUNDS,
        )
        self.assertEqual(
            array_axes.y_bounds,
            _AXIS0_BOUNDS,
        )

    def test_rejects_unknown_data_format(
        self,
    ):
        with self.assertRaises(ValueError):
            plot_data.ArrayAxes(
                data_format="yx",  # pyright: ignore[reportArgumentType]
                axis0_bounds=_AXIS0_BOUNDS,
                axis1_bounds=_AXIS1_BOUNDS,
            )

    def test_rejects_bounds_as_tuple(
        self,
    ):
        with self.assertRaises(TypeError):
            plot_data.ArrayAxes(
                data_format="xy",
                axis0_bounds=(0.0, 1.0),  # pyright: ignore[reportArgumentType]
                axis1_bounds=_AXIS1_BOUNDS,
            )


class TestPlot2DArrayAxisLimits(unittest.TestCase):

    def _draw_and_get_axis_limits(
        self,
        *,
        data_format: plot_data.DataFormat,
    ) -> tuple[tuple[float, float], tuple[float, float]]:
        figure, panel = manage_figure.create_figure()
        plot_data.plot_2d_array(
            panel=panel,
            array_2d=numpy.ones((4, 8)),
            array_axes=plot_data.ArrayAxes(
                data_format=data_format,
                axis0_bounds=_AXIS0_BOUNDS,
                axis1_bounds=_AXIS1_BOUNDS,
            ),
            add_colorbar=False,
        )
        x_limits = panel.get_xlim()
        y_limits = panel.get_ylim()
        mpl_pyplot.close(figure)
        return (
            (float(x_limits[0]), float(x_limits[1])),
            (float(y_limits[0]), float(y_limits[1])),
        )

    def test_xy_draws_axis0_along_x(
        self,
    ):
        x_limits, y_limits = self._draw_and_get_axis_limits(data_format="xy")
        self.assertEqual(
            x_limits,
            (0.0, 1.0),
        )
        self.assertEqual(
            y_limits,
            (-2.0, 2.0),
        )

    def test_ij_draws_axis0_along_y(
        self,
    ):
        x_limits, y_limits = self._draw_and_get_axis_limits(data_format="ij")
        self.assertEqual(
            x_limits,
            (-2.0, 2.0),
        )
        self.assertEqual(
            y_limits,
            (0.0, 1.0),
        )


class TestOverlayGrid(unittest.TestCase):
    """An overlay drawn with the same `ArrayAxes` as `plot_2d_array` puts each value on the image cell holding it."""

    def _draw_marked_cell(
        self,
        *,
        data_format: plot_data.DataFormat,
    ) -> tuple[tuple[float, float], float]:
        """Draw a (4, 8) array, one at index [3, 0] and zero elsewhere, as an image and as quivers; return the arrow position and the image value under it."""
        array_2d = numpy.zeros((4, 8))
        array_2d[3, 0] = 1.0
        array_axes = _make_array_axes(data_format=data_format)
        figure, panel = manage_figure.create_figure()
        plot_data.plot_2d_array(
            panel=panel,
            array_2d=array_2d,
            array_axes=array_axes,
            add_colorbar=False,
        )
        quiver = plot_data.plot_2d_quiver(
            panel=panel,
            array_2d_rows=array_2d,
            array_2d_cols=array_2d,
            array_axes=array_axes,
            num_quivers=100,
        )
        arrow_index = int(numpy.flatnonzero(numpy.asarray(quiver.U))[0])
        arrow_x = float(numpy.asarray(quiver.X).ravel()[arrow_index])
        arrow_y = float(numpy.asarray(quiver.Y).ravel()[arrow_index])
        image = panel.get_images()[0]
        image_array = numpy.asarray(image.get_array())
        x_min, x_max, y_min, y_max = image.get_extent()
        num_rows, num_cols = image_array.shape
        col_index = int((arrow_x - x_min) / (x_max - x_min) * num_cols)
        row_index = int((arrow_y - y_min) / (y_max - y_min) * num_rows)
        image_value = float(image_array[row_index, col_index])
        mpl_pyplot.close(figure)
        return (arrow_x, arrow_y), image_value

    def test_xy_overlay_sits_on_the_cell_centre(
        self,
    ):
        arrow_position, image_value = self._draw_marked_cell(data_format="xy")
        self.assertEqual(arrow_position, (0.875, -1.75))
        self.assertEqual(image_value, 1.0)

    def test_ij_overlay_sits_on_the_cell_centre(
        self,
    ):
        arrow_position, image_value = self._draw_marked_cell(data_format="ij")
        self.assertEqual(arrow_position, (-1.75, 0.875))
        self.assertEqual(image_value, 1.0)


class TestInferredColorbarBounds(unittest.TestCase):

    def _draw_and_get_value_bounds(
        self,
        *,
        array_2d: NDArray[numpy.float64],
    ) -> tuple[float, float]:
        figure, panel = manage_figure.create_figure()
        palette = plot_data.plot_2d_array(
            panel=panel,
            array_2d=array_2d,
            array_axes=plot_data.ArrayAxes(
                data_format="ij",
                axis0_bounds=_AXIS0_BOUNDS,
                axis1_bounds=_AXIS1_BOUNDS,
            ),
            add_colorbar=False,
        )
        mpl_pyplot.close(figure)
        mpl_norm = palette.mpl_norm
        assert mpl_norm.vmin is not None
        assert mpl_norm.vmax is not None
        return (float(mpl_norm.vmin), float(mpl_norm.vmax))

    def test_bounds_contain_negative_data(
        self,
    ):
        array_2d = numpy.array([[-10.0, -5.0], [-2.0, -1.0]])
        min_value, max_value = self._draw_and_get_value_bounds(array_2d=array_2d)
        self.assertLess(min_value, -10.0)
        self.assertGreater(max_value, -1.0)

    def test_bounds_contain_positive_data(
        self,
    ):
        array_2d = numpy.array([[1.0, 2.0], [5.0, 10.0]])
        min_value, max_value = self._draw_and_get_value_bounds(array_2d=array_2d)
        self.assertAlmostEqual(min_value, 0.99)
        self.assertAlmostEqual(max_value, 10.1)


class TestTexturedImage(unittest.TestCase):

    def tearDown(
        self,
    ):
        mpl_pyplot.close("all")

    def _draw_image(
        self,
        *,
        array_2d: NDArray[numpy.float64],
        texture_array_2d: NDArray[numpy.float64] | None,
        texture_strength: float = 0.6,
        data_format: plot_data.DataFormat = "xy",
    ) -> tuple[NDArray[numpy.float64], color_palettes.ColorPalette]:
        _, panel = manage_figure.create_figure()
        palette = plot_data.plot_2d_array(
            panel=panel,
            array_2d=array_2d,
            array_axes=_make_array_axes(data_format=data_format),
            texture_array_2d=texture_array_2d,
            texture_strength=texture_strength,
            add_colorbar=False,
        )
        image = panel.get_images()[0]
        masked_image_array = image.get_array()
        assert masked_image_array is not None
        image_array = numpy.ma.getdata(masked_image_array)
        return image_array.astype(numpy.float64), palette

    def test_no_texture_draws_the_values_themselves(
        self,
    ):
        image_array, _ = self._draw_image(
            array_2d=_ARRAY_2D,
            texture_array_2d=None,
        )
        numpy.testing.assert_array_equal(image_array, _ARRAY_2D.T)

    def test_each_pixel_is_darkened_by_its_own_texture(
        self,
    ):
        for data_format in ("xy", "ij"):
            with self.subTest(data_format=data_format):
                image_array, palette = self._draw_image(
                    array_2d=_ARRAY_2D,
                    texture_array_2d=_TEXTURE_ARRAY_2D,
                    texture_strength=0.5,
                    data_format=data_format,
                )
                normalised_values = palette.mpl_norm(_ARRAY_2D)
                colors = palette.mpl_cmap(normalised_values)[..., :3]
                expected_brightness = 0.5 + 0.5 * _TEXTURE_ARRAY_2D
                expected_colors = colors * expected_brightness[..., numpy.newaxis]
                if data_format == "xy":
                    expected_colors = numpy.swapaxes(expected_colors, 0, 1)
                numpy.testing.assert_allclose(image_array[..., :3], expected_colors)

    def test_full_texture_leaves_the_colours_unchanged(
        self,
    ):
        image_array, palette = self._draw_image(
            array_2d=_ARRAY_2D,
            texture_array_2d=numpy.ones(_IMAGE_SHAPE),
        )
        normalised_values = palette.mpl_norm(_ARRAY_2D.T)
        expected_colors = palette.mpl_cmap(normalised_values)
        numpy.testing.assert_allclose(image_array, expected_colors)

    def test_nan_cell_stays_clear(
        self,
    ):
        array_2d = _ARRAY_2D.copy()
        array_2d[1, 2] = numpy.nan
        image_array, _ = self._draw_image(
            array_2d=array_2d,
            texture_array_2d=_TEXTURE_ARRAY_2D,
        )
        opacities = image_array[..., 3]
        self.assertEqual(opacities[2, 1], 0.0)
        num_clear_pixels = numpy.count_nonzero(opacities == 0.0)
        self.assertEqual(num_clear_pixels, 1)

    def test_rejects_invalid_texture(
        self,
    ):
        invalid_texture_arrays = {
            "other shape": numpy.ones((8, 4)),
            "above 1": numpy.full(_IMAGE_SHAPE, 1.5),
            "below 0": numpy.full(_IMAGE_SHAPE, -0.5),
            "nan": numpy.full(_IMAGE_SHAPE, numpy.nan),
        }
        for texture_name, texture_array_2d in invalid_texture_arrays.items():
            with self.subTest(texture=texture_name), self.assertRaises(ValueError):
                self._draw_image(
                    array_2d=_ARRAY_2D,
                    texture_array_2d=texture_array_2d,
                )

    def test_rejects_strength_outside_unit_range(
        self,
    ):
        for texture_strength in (-0.1, 1.1):
            with self.subTest(texture_strength=texture_strength), self.assertRaises(ValueError):
                self._draw_image(
                    array_2d=_ARRAY_2D,
                    texture_array_2d=_TEXTURE_ARRAY_2D,
                    texture_strength=texture_strength,
                )


class TestPlotPDF(unittest.TestCase):

    def tearDown(
        self,
    ):
        mpl_pyplot.close("all")

    def _draw_step_segments(
        self,
        *,
        bin_edges: NDArray[numpy.float64],
        densities: NDArray[numpy.float64],
    ) -> list[NDArray[numpy.float64]]:
        _, panel = manage_figure.create_figure()
        step_patch = plot_data.plot_pdf(
            panel=panel,
            bin_edges=bin_edges,
            densities=densities,
        )
        step_polygons = step_patch.get_path().to_polygons(closed_only=False)
        return [numpy.asarray(_polygon, dtype=numpy.float64) for _polygon in step_polygons]

    def test_outline_starts_and_ends_at_the_data(
        self,
    ):
        step_segments = self._draw_step_segments(
            bin_edges=numpy.array([-0.5, 0.5, 1.5, 2.5]),
            densities=numpy.array([0.2, 0.5, 0.3]),
        )
        self.assertEqual(len(step_segments), 1)
        step_vertices = step_segments[0]
        numpy.testing.assert_allclose(step_vertices[0], [-0.5, numpy.log10(0.2)])
        numpy.testing.assert_allclose(step_vertices[-1], [2.5, numpy.log10(0.3)])

    def test_each_step_spans_its_bin_edges(
        self,
    ):
        bin_edges = numpy.array([0.0, 1.0, 3.0, 3.5])
        densities = numpy.array([0.2, 0.3, 0.4])
        step_vertices = self._draw_step_segments(
            bin_edges=bin_edges,
            densities=densities,
        )[0]
        for bin_index, density in enumerate(densities):
            vertex_is_on_step = numpy.isclose(step_vertices[:, 1], numpy.log10(density))
            step_x_values = step_vertices[vertex_is_on_step, 0]
            numpy.testing.assert_allclose(
                [step_x_values.min(), step_x_values.max()],
                bin_edges[bin_index:bin_index + 2],
            )

    def test_empty_bin_leaves_a_gap(
        self,
    ):
        step_segments = self._draw_step_segments(
            bin_edges=numpy.array([-0.5, 0.5, 1.5, 2.5, 3.5]),
            densities=numpy.array([0.4, 0.0, 0.3, 0.3]),
        )
        self.assertEqual(len(step_segments), 2)
        for step_vertices in step_segments:
            self.assertTrue(numpy.all(numpy.isfinite(step_vertices)))

    def test_accepts_int_counts(
        self,
    ):
        step_segments = self._draw_step_segments(
            bin_edges=numpy.array([0, 1, 2]),
            densities=numpy.array([1, 10]),
        )
        numpy.testing.assert_allclose(step_segments[0][-1], [2.0, 1.0])

    def _assert_raises(
        self,
        *,
        bin_edges: NDArray[numpy.float64],
        densities: NDArray[numpy.float64],
        message_part: str,
    ) -> None:
        with self.assertRaisesRegex(ValueError, message_part):
            self._draw_step_segments(
                bin_edges=bin_edges,
                densities=densities,
            )

    def test_bin_centers_in_place_of_edges_raise(
        self,
    ):
        self._assert_raises(
            bin_edges=numpy.array([0.0, 1.0]),
            densities=numpy.array([0.5, 0.5]),
            message_part="one more value",
        )

    def test_bad_values_raise(
        self,
    ):
        good_edges = numpy.array([0.0, 1.0, 2.0])
        good_densities = numpy.array([0.5, 0.5])
        self._assert_raises(
            bin_edges=numpy.array([0.0, 2.0, 1.0]),
            densities=good_densities,
            message_part="bin_edges",
        )
        for bad_densities in ([0.5, -0.5], [0.5, numpy.nan], [0.0, 0.0]):
            self._assert_raises(
                bin_edges=good_edges,
                densities=numpy.array(bad_densities),
                message_part="densities",
            )


class TestRGBImage(unittest.TestCase):

    def test_stacks_channels_last_in_rgb_order(
        self,
    ):
        rgb_array = _make_marked_rgb_image().stack_channels_last()
        self.assertEqual(
            rgb_array.shape,
            (4, 3, 3),
        )
        numpy.testing.assert_array_equal(rgb_array[3, 0], (1.0, 0.0, 0.0))
        numpy.testing.assert_array_equal(rgb_array[0, 2], (0.0, 1.0, 0.0))

    def test_rejects_a_1d_channel(
        self,
    ):
        with self.assertRaises(ValueError):
            plot_data.RGBImage(
                red=numpy.zeros(4),  # pyright: ignore[reportArgumentType]
                green=numpy.zeros((4, 3)),
                blue=numpy.zeros((4, 3)),
            )

    def test_rejects_channels_of_different_shapes(
        self,
    ):
        with self.assertRaises(ValueError):
            plot_data.RGBImage(
                red=numpy.zeros((4, 3)),
                green=numpy.zeros((4, 3)),
                blue=numpy.zeros((3, 4)),
            )

    def test_rejects_values_outside_zero_to_one(
        self,
    ):
        red = numpy.zeros((4, 3))
        red[1, 1] = 1.5
        with self.assertRaises(ValueError):
            plot_data.RGBImage(
                red=red,
                green=numpy.zeros((4, 3)),
                blue=numpy.zeros((4, 3)),
            )


class TestPlot2DRgbImage(unittest.TestCase):

    def tearDown(
        self,
    ):
        mpl_pyplot.close("all")

    def test_xy_puts_axis0_along_columns(
        self,
    ):
        _, panel = manage_figure.create_figure()
        plot_data.plot_2d_rgb_image(
            panel=panel,
            rgb_image=_make_marked_rgb_image(),
            array_axes=_make_array_axes(data_format="xy"),
        )
        drawn_array = numpy.asarray(panel.images[0].get_array())
        self.assertEqual(
            drawn_array.shape,
            (3, 4, 3),
        )
        numpy.testing.assert_array_equal(drawn_array[0, 3], (1.0, 0.0, 0.0))
        numpy.testing.assert_array_equal(drawn_array[2, 0], (0.0, 1.0, 0.0))

    def test_ij_draws_unchanged(
        self,
    ):
        _, panel = manage_figure.create_figure()
        rgb_image = _make_marked_rgb_image()
        plot_data.plot_2d_rgb_image(
            panel=panel,
            rgb_image=rgb_image,
            array_axes=_make_array_axes(data_format="ij"),
        )
        numpy.testing.assert_array_equal(
            numpy.asarray(panel.images[0].get_array()),
            rgb_image.stack_channels_last(),
        )

    def test_array_axes_set_the_extent_and_limits(
        self,
    ):
        _, panel = manage_figure.create_figure()
        plot_data.plot_2d_rgb_image(
            panel=panel,
            rgb_image=_make_marked_rgb_image(),
            array_axes=_make_array_axes(data_format="xy"),
        )
        self.assertEqual(
            tuple(panel.images[0].get_extent()),
            (0.0, 1.0, -2.0, 2.0),
        )
        self.assertEqual(
            panel.get_xlim(),
            (0.0, 1.0),
        )
        self.assertEqual(
            panel.get_ylim(),
            (-2.0, 2.0),
        )

    def test_rejects_a_bare_array(
        self,
    ):
        _, panel = manage_figure.create_figure()
        with self.assertRaises(TypeError):
            plot_data.plot_2d_rgb_image(
                panel=panel,
                rgb_image=numpy.zeros((4, 3, 3)),  # pyright: ignore[reportArgumentType]
                array_axes=_make_array_axes(data_format="xy"),
            )


## } U-TEST
