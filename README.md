# SRS RGA Visualiser

[![CI](https://github.com/TonyXTYan/SRS-RGA-Visualiser/actions/workflows/ci.yml/badge.svg)](https://github.com/TonyXTYan/SRS-RGA-Visualiser/actions/workflows/ci.yml)

Parser and interactive viewers for **Stanford Research Systems RGA** data: the `.rgadata` files that
SRS's RGASoft writes for its residual gas analysers (RGA100/200/300 series).

- **Compare files:** tick `.rgadata` files in a folder and overlay their spectra in one Plotly graph,
  per file one scan, the mean of every scan, or the mean of a chosen subset; optional normalisation.
- **Analog history:** RGASoft's automated `Analog` archive as a time × mass heat map or a rotatable 3D
  surface, with common residual-gas peaks labelled, a real record-time axis and a difference view.
- **Compare two scans:** two scans side by side with their point-by-point difference.
- **Standalone page or JSON:** one file to a self-contained HTML spectrum viewer, or to JSON.

The binary layout is not a published interchange format. The parser was reverse-engineered from
RGASoft 0.24 files; it checks the magic header, the embedded JSON configuration, the scan sizes and
the record bounds before accepting a file, and refuses anything else rather than guess. Files from
other RGASoft versions may need small changes: issues and pull requests with a sample file are welcome.

It was written for a helium BEC lab's vacuum system and is shared here in case it helps anyone else
with an SRS RGA.

## Install

Python 3.11 or newer.

```bash
git clone https://github.com/TonyXTYan/SRS-RGA-Visualiser.git
cd SRS-RGA-Visualiser
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -e ".[test]"
```

### Where it looks for data

The windows open in the first of:

1. `$RGA_DATA_DIR`, if set;
2. with `$RGA_SHARE_NAME` set, an `RGAData` folder on a network share mounted under `/Volumes`
   (macOS adds `-1`, `-2`, ... to repeated mount names, so every `/Volumes/<name>*` mount is tried;
   `$RGA_SHARE_SUBPATH` names the folder inside the share, default `RGAData`);
3. `~/Documents/RGAData`.

Any folder can also be opened from the window or given on the command line.

## Run

### Compare files interactively

```bash
rga-compare            # or: python -m rga_visualiser.rgadata_compare
```

You can optionally provide the initial folder:

```bash
python -m rga_visualiser.rgadata_compare /path/to/RGAData
```

If no folder is given, the window (and the **Open folder…** dialog) defaults to
the folder described in [Where it looks for data](#where-it-looks-for-data).

Use **Open folder…** to list `.rgadata` files directly inside a folder. Tick
files to add them to the Plotly graph. Highlight a file to choose one scan, the
mean of every scan, or the mean of a checked subset. Normalisation is applied
independently to each displayed trace when enabled.

### View automated Analog history

The automated `Analog` archive can be viewed as a time–mass heat map or as a
rotatable Plotly 3D surface. Each scan becomes one time row; the acquisition
time is taken from the filename and the scan's elapsed time. Ion current uses
a base-10 logarithmic colour/height scale by default. Most of the Viridis
colour range is allocated to the strongest four decades (the maximum down to
`maximum / 10,000`); weaker signals retain a smaller dark colour variation. The
3D height remains the unmodified `log10(current)`. The 3D view has a
**Flatten to top-down view** action and remains freely rotatable with the mouse.
Common residual-gas masses are labelled by default and can be hidden with the
**Show common gas labels** checkbox. In the 3D view, normal numeric AMU ticks
remain on the mass axis while the gas names form a separate angled annotation
row along the far side of that axis, at the plot floor.
**Scale time axis by record time** turns the time axis into a real date axis:
each scan is drawn from its record time until the next scan starts, so pauses
in acquisition show as tall bands holding the last scan. The newest scan is
held for the median interval between scans.
**Show difference from scan** draws every scan minus a reference scan, chosen
in the list below it (the newest scan by default, which follows new scans on
refresh). The colour scale is diverging and centred on zero. With log colour
the difference is in decades, `log10(I / I_ref)`; otherwise it is in amperes.
**Opacity from |difference|** then colours only the sign (red higher, blue
lower) and sets each point's opacity to `|Δ| / max|Δ|` over the scans shown,
so unchanged regions fade out and the largest changes are fully opaque.

```bash
rga-analog             # or: python -m rga_visualiser.analog_heatmap_visualiser
```

The window defaults to the `Analog` folder inside the default data folder.
Loading runs in a background worker. It displays exactly the newest 30 scans
by actual acquisition time (filename timestamp plus each scan's elapsed time)
on the newest valid file's mass grid. Files can overlap, so the loader retains
only the newest N spectra across files, rather than collecting the entire
archive. It skips an older file only when even its maximum representable elapsed time (uint32 milliseconds, approximately 49.7
days) cannot reach the current cutoff. Recent overlapping files may therefore
need checking on load or refresh. Set the scan limit to **All** to load the full
archive using the dominant mass grid.
It is also available from **View Analog history heat map…** in the comparison
window.

Decoded files are cached in `~/.cache/rga_visualiser/scans.sqlite` (`%LOCALAPPDATA%` on Windows;
`$RGA_VISUALISER_CACHE` overrides it), so **Load / refresh** reads only new or changed files from the
share. An entry is used only while the file's size and modification time are
unchanged; files modified in the last 10 s may still be being written and are
always read fresh. Files RGASoft left without a complete spectrum are
remembered as rejected until they change. The status line says how many files
came from the cache. The cache never makes a load fail (a damaged cache is
reported and the files are read directly), and deleting the folder is safe.

### Compare two scans

Click **Compare two scans…** in the comparison window (or run
`rgadata_diff.py` directly) to open a dedicated window for diffing exactly
two individual scans, from the same file or two different files:

```bash
rga-diff               # or: python -m rga_visualiser.rgadata_diff
# or, to preload both sides:
python -m rga_visualiser.rgadata_diff a.rgadata b.rgadata --scan-a 3 --scan-b 5
```

Pick a file and scan independently for **A** and **B** (a **Swap A ↔ B**
button is provided). The plot shows both scans overlaid on top and their
point-by-point difference (`B − A`, A as baseline) below, with a zero line.
If A and B come from files with different mass grids, B is linearly
interpolated onto A's grid over their overlapping mass range. **Normalise
each scan to its own maximum** rescales both scans (independently) before
differencing — useful when comparing scans taken at different sensitivity
settings.

### Generate one standalone visualisation

```bash
rga-visualise \
  /path/to/input.rgadata \
  --output /path/to/rga-spectrum.html
```

Then open the generated HTML file in a browser. The viewer embeds the scan data
but loads D3 7.9.0 from jsDelivr, so the browser needs network access when the
page is opened.

For machine-readable output:

```bash
rga-visualise \
  /path/to/input.rgadata \
  --json /path/to/rga-spectrum.json
```

## Tests

```bash
QT_QPA_PLATFORM=offscreen pytest
```

The tests build synthetic `.rgadata` files, so no instrument data is needed.

## Author

Written by Tony Yan. More projects and contact details are at
[tonyxtyan.github.io](https://tonyxtyan.github.io).

## Licence

MIT, see [LICENSE](LICENSE).
