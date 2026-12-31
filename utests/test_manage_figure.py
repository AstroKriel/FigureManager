## { U-TEST

##
## === DEPENDENCIES
##

## stdlib
import os
import subprocess
import sys
import tempfile
import unittest

from pathlib import Path

## third-party
import numpy

from matplotlib import pyplot as mpl_pyplot

## local
from saga import (
    annotate_panel,
    box_positions,
    manage_figure,
)

##
## === HELPER FUNCTIONS
##


def _run_in_new_process(
    *,
    code: str,
    backend_name: str | None = None,
) -> str:
    """Run `code` with no display in reach, and return what it printed; `backend_name` is the user's own choice."""
    env_vars = {
        name: value
        for name, value in os.environ.items()
        if name not in ("DISPLAY", "WAYLAND_DISPLAY", "MPLBACKEND")
    }
    if backend_name is not None:
        env_vars["MPLBACKEND"] = backend_name
    result = subprocess.run(
        [sys.executable, "-c", code],
        env=env_vars,
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip()


##
## === TEST SUITE
##


class TestMatplotlibBackend(unittest.TestCase):

    def test_chosen_backend_is_kept(
        self,
    ):
        printed_text = _run_in_new_process(
            code="import matplotlib; from saga import manage_figure; print(matplotlib.get_backend())",
            backend_name="svg",
        )
        self.assertEqual(
            printed_text,
            "svg",
        )

    def test_figure_saves_without_a_display(
        self,
    ):
        with tempfile.TemporaryDirectory() as temp_dir:
            figure_path = Path(temp_dir) / "figure.png"
            _run_in_new_process(
                code=(
                    "from saga import manage_figure;"
                    " figure, _ = manage_figure.create_figure();"
                    f" manage_figure.save_and_close_figure(figure=figure, figure_path={str(figure_path)!r})"
                ),
            )
            self.assertTrue(figure_path.is_file())

    def test_figure_saves_after_its_window_is_closed(
        self,
    ):
        figure, panel = manage_figure.create_figure()
        ## a box around text is measured when it is made, and again when the figure is saved
        mpl_pyplot.close(figure)
        annotate_panel.add_text(
            panel=panel,
            x_pos_fraction=0.5,
            y_pos_fraction=0.5,
            label="text",
            box_alpha=0.5,
            box_edge_fade_em=0.3,
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            figure_path = Path(temp_dir) / "figure.png"
            manage_figure.save_and_close_figure(
                figure=figure,
                figure_path=figure_path,
                verbose=False,
            )
            self.assertTrue(figure_path.is_file())


class TestSaveAndCloseFigure_Closing(unittest.TestCase):

    def tearDown(
        self,
    ):
        mpl_pyplot.close("all")

    def test_figure_is_closed_after_saving(
        self,
    ):
        figure, _ = manage_figure.create_figure()
        with tempfile.TemporaryDirectory() as temp_dir:
            figure_path = Path(temp_dir) / "figure.png"
            manage_figure.save_and_close_figure(
                figure=figure,
                figure_path=figure_path,
                verbose=False,
            )
            self.assertTrue(figure_path.is_file())
        self.assertNotIn(
            figure.number,
            mpl_pyplot.get_fignums(),
        )

    def test_missing_directory_raises_and_closes_figure(
        self,
    ):
        figure, _ = manage_figure.create_figure()
        with tempfile.TemporaryDirectory() as temp_dir:
            figure_path = Path(temp_dir) / "missing" / "figure.png"
            with self.assertRaises(FileNotFoundError):
                manage_figure.save_and_close_figure(
                    figure=figure,
                    figure_path=figure_path,
                    verbose=False,
                )
        self.assertNotIn(
            figure.number,
            mpl_pyplot.get_fignums(),
        )


class TestGetFigure_Panels(unittest.TestCase):

    def tearDown(
        self,
    ):
        mpl_pyplot.close("all")

    def test_panels_on_one_figure_return_it(
        self,
    ):
        figure, panel_grid = manage_figure.create_figure(
            num_panel_rows=1,
            num_panel_cols=2,
        )
        self.assertIs(
            manage_figure.get_figure(panels=list(panel_grid.flatten())),
            figure,
        )

    def test_panels_on_two_figures_raise(
        self,
    ):
        _, panel_a = manage_figure.create_figure()
        _, panel_b = manage_figure.create_figure()
        with self.assertRaises(ValueError):
            manage_figure.get_figure(panels=[panel_a, panel_b])


class TestCreateFigure_PanelAspectRatio(unittest.TestCase):

    def tearDown(
        self,
    ):
        mpl_pyplot.close("all")

    def test_infinite_panel_aspect_ratio_raises(
        self,
    ):
        with self.assertRaises(ValueError):
            manage_figure.create_figure(panel_aspect_ratio=numpy.inf)


class TestPlaceAxisLabels_Sides(unittest.TestCase):

    def tearDown(
        self,
    ):
        mpl_pyplot.close("all")

    def _assert_y_axis_on_right(
        self,
        panel: manage_figure.Panel,
    ) -> None:
        y_tick_params = panel.yaxis.get_tick_params()
        self.assertEqual(
            panel.yaxis.get_label_position(),
            "right",
        )
        self.assertFalse(y_tick_params["labelleft"])
        self.assertTrue(y_tick_params["labelright"])
        self.assertTrue(y_tick_params["left"])
        self.assertTrue(y_tick_params["right"])

    def test_main_panel_y_axis_moves_to_the_right(
        self,
    ):
        _, panel = manage_figure.create_figure()
        manage_figure.place_axis_labels(
            panel=panel,
            y_label_side=box_positions.Positions.Side.Right,
        )
        self._assert_y_axis_on_right(panel)

    def test_inset_panel_y_axis_moves_to_the_right(
        self,
    ):
        _, panel = manage_figure.create_figure()
        inset_panel = panel.inset_axes((0.5, 0.5, 0.4, 0.4))
        manage_figure.place_axis_labels(
            panel=inset_panel,
            y_label_side=box_positions.Positions.Side.Right,
        )
        self._assert_y_axis_on_right(inset_panel)

    def test_main_panel_x_axis_moves_to_the_top(
        self,
    ):
        _, panel = manage_figure.create_figure()
        manage_figure.place_axis_labels(
            panel=panel,
            x_label_side=box_positions.Positions.Side.Top,
        )
        x_tick_params = panel.xaxis.get_tick_params()
        self.assertEqual(
            panel.xaxis.get_label_position(),
            "top",
        )
        self.assertTrue(x_tick_params["labeltop"])
        self.assertFalse(x_tick_params["labelbottom"])

    def test_axis_left_as_none_is_unchanged(
        self,
    ):
        _, panel = manage_figure.create_figure()
        x_label_position_before = panel.xaxis.get_label_position()
        x_tick_params_before = panel.xaxis.get_tick_params()
        manage_figure.place_axis_labels(
            panel=panel,
            y_label_side=box_positions.Positions.Side.Right,
        )
        self.assertEqual(
            panel.xaxis.get_label_position(),
            x_label_position_before,
        )
        self.assertEqual(
            panel.xaxis.get_tick_params(),
            x_tick_params_before,
        )

    def test_y_axis_on_top_raises(
        self,
    ):
        _, panel = manage_figure.create_figure()
        with self.assertRaises(ValueError):
            manage_figure.place_axis_labels(
                panel=panel,
                y_label_side=box_positions.Positions.Side.Top,
            )

    def test_x_axis_on_left_raises(
        self,
    ):
        _, panel = manage_figure.create_figure()
        with self.assertRaises(ValueError):
            manage_figure.place_axis_labels(
                panel=panel,
                x_label_side=box_positions.Positions.Side.Left,
            )

    def test_inset_panel_takes_its_label_sides(
        self,
    ):
        _, panel = manage_figure.create_figure()
        inset_panel = manage_figure.add_inset_panel(
            panel=panel,
            y_label=r"$y$",
            x_label_side=box_positions.Positions.Side.Bottom,
            y_label_side=box_positions.Positions.Side.Right,
        )
        self.assertEqual(
            inset_panel.xaxis.get_label_position(),
            "bottom",
        )
        self._assert_y_axis_on_right(inset_panel)


##
## === ENTRY POINT
##

if __name__ == "__main__":
    unittest.main()

## } U-TEST
