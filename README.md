# FigureManager (`saga`; goddess of history)

A figure drawn at one size and shrunk to fit a page ends up with text that is too small to read, and annotations placed by hand move whenever the figure changes. `saga` draws matplotlib figures at the width they are printed at, so that text keeps the size it was given, and fits the margins to the labels when a figure is saved. It also covers styling, colour palettes, colorbars, legends, text, and boxes, along with plots of 2D arrays and binned distributions. It takes plain arrays, and works in any project that uses matplotlib.

The same plot for the full width of a page (left) and for half of it (right), with text of the same size in both:

<p align="center">
  <img src="gallery/scatter-page-width=full.png" width="65%" alt="Three scattered series on a figure as wide as the page, with two legends and an inset" />
  <img src="gallery/scatter-page-width=half.png" width="32.5%" alt="One scattered series on a figure half as wide as the page, with text of the same size" />
</p>

A 2D array under arrows, streamlines, and contours, with one colorbar across the row:

<p align="center">
  <img src="gallery/2d-arrays.png" width="98%" alt="The vorticity of a vortex drawn three times, under arrows, streamlines, and contours, below one shared colorbar" />
</p>

---

## Getting set up

To work on the package itself:

```bash
git clone git@github.com:AstroKriel/FigureManager.git
cd FigureManager
uv sync
```

To use it in another project, name it in that project's `pyproject.toml`, pinned to a commit:

```toml
dependencies = ["saga"]

[tool.uv.sources]
saga = { git = "https://github.com/AstroKriel/FigureManager.git", rev = "<commit-hash>" }
```

LaTeX sets the text when it is installed; otherwise matplotlib does. Videos and GIFs need `ffmpeg`.

---

## Quick start

### Drawing a figure for a page

```python
import numpy

from saga import manage_figure, style_figure

figure, panel = manage_figure.create_figure(
    figure_layout=style_figure.HALF_PAGE_FIGURE_LAYOUT,
)
x_values = numpy.linspace(0.0, 10.0, 200)
panel.plot(x_values, numpy.sin(x_values))
panel.set_xlabel(r"$x$")
panel.set_ylabel(r"$\sin(x)$")
manage_figure.save_and_close_figure(
    figure=figure,
    figure_path="sine.png",
)
```

The panel is an ordinary matplotlib `Axes`. For a page of another width, make a `style_figure.FigureLayout` of your own.

> **Note:** to look at a figure before it is saved, call `pyplot.show()` first; resizing its window also resizes the figure. On a machine without a display, figures are saved and no window opens.

### Drawing a 2D array

```python
import numpy
from heimdall import bounds_types

from saga import manage_figure, plot_data

axis_bounds = bounds_types.StrictlyIncreasingBounds(
    lower=0.0,
    upper=1.0,
)
figure, panel = manage_figure.create_figure(panel_aspect_ratio=1.0)
plot_data.plot_2d_array(
    panel=panel,
    array_2d=numpy.random.default_rng(seed=1).random((32, 32)),
    array_axes=plot_data.ArrayAxes(
        data_format="xy",
        axis0_bounds=axis_bounds,
        axis1_bounds=axis_bounds,
    ),
    colorbar_label="value",
)
manage_figure.save_and_close_figure(
    figure=figure,
    figure_path="array.png",
)
```

### Joining frames into a video

```python
from saga import manage_video

manage_video.animate_frames_to_video(
    frames_dir="frames",
    video_path="video.mp4",
    pattern="*.png",
)
manage_video.convert_video(
    input_path="video.mp4",
    output_path="video.gif",
)
```

A path that ends in `.mp4` gives a video, and one that ends in `.gif` gives a GIF. `manage_video` also resizes and compresses both, and saves their frames as images.

> **Note:** videos are H.264, which browsers play. Where `ffmpeg` was built without it, they are MPEG-4 instead, with a warning; most browsers do not play those.

### Running every demo

```bash
uv run demos/run_all.py
```

---

## Running the test suite

```bash
uv run pytest
uv run basedpyright
```

---

## Project layout

```text
FigureManager/
├── src/
│   └── saga/  # making and saving figures, and drawing data on them
│       ├── annotate_panel/  # text, boxes, legends, and curves
│       ├── color_palettes/  # sequential, diverging, and discrete palettes
│       ├── layout_figure/  # margins, gaps, and fitting a figure to its labels
│       └── style_figure/  # themes, text sizes, and page widths
├── demos/  # scripts that show how to use it
├── gallery/  # the figures shown above
└── utests/  # unit tests
```

---

## License

This project is licensed under the MIT License; see the [LICENSE.md](./LICENSE.md) file for details.
