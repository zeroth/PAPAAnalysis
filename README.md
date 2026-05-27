# PAPA Analysis

Single-molecule spot detection and PAPA cycle analysis for fluorescence microscopy TIFF stacks.

The pipeline runs Spotiflow on every frame, tags each frame to a cycle/group based on a repeating pattern (e.g. `DR / skip / PAPA / skip`), and produces per-cycle particle counts and G1/G2 ratios.

## Scripts

| Script | Purpose |
|---|---|
| [papa_analysis.py](papa_analysis.py) | End-to-end pipeline: spot detection → segmentation mask, blob CSV, per-frame graph, per-cycle totals + ratios |
| [segment.py](segment.py) | Stand-alone segmentation (Spotiflow or `blob_log`) on a TIFF stack |
| [tracking.py](tracking.py) | Link detected blobs across frames with trackpy (single track or cycle mode) |
| [ratio.py](ratio.py) | Concatenate per-cell ratio CSVs into one long-format CSV |

## Setup

Create and activate a virtual environment, then install dependencies.

**Windows (PowerShell):**
```powershell
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**Windows (cmd):**
```cmd
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

**macOS / Linux:**
```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Deactivate when finished:
```
deactivate
```

## Usage

All scripts are invoked from the activated environment. Replace `<...>` placeholders with your paths.

### 1. `papa_analysis.py` — full pipeline

```
python papa_analysis.py <input.tif> <group1_size> <group2_size> [options]
```

**Required arguments**
- `input.tif` — path to TIFF stack
- `group1_size` — number of frames in group 1 (e.g. DR)
- `group2_size` — number of frames in group 2 (e.g. PAPA)

**Options**
- `--skip_frames N` — frames skipped between groups (default: `1`)
- `--spotiflow_model NAME` — pretrained Spotiflow model (default: `general`)
- `--prob_thresh F` — Spotiflow probability threshold (default: model default)
- `--min_distance N` — minimum pixel distance between spots (default: `1`)
- `--spot_radius N` — radius of disks drawn into the mask (default: `1`)
- `--label_group1 STR` — legend label for group 1 (default: `DR`)
- `--label_group2 STR` — legend label for group 2 (default: `PAPA`)
- `--raw` — crop the right half of each frame first and write it to `<stem>_crop.tif`

**Outputs** (written next to the input, replacing the `.tif` extension)
- `<stem>_seg.tif` — segmentation mask stack
- `<stem>_blob.csv` — detected spots (`y, x, intensity, time`)
- `<stem>_combine_graph.png` — particles-per-frame line plot with cycle separators
- `<stem>_ratio.png` — 3-panel bar chart (totals per group, G1/G2 ratio, G2/G1 ratio)
- `<stem>_ratio.csv` — per-cycle totals and ratios
- `<stem>_crop.tif` — only when `--raw` is set

**Example**
```
python papa_analysis.py data/cell1.tif 10 10 --skip_frames 1 --prob_thresh 0.4
```

### 2. `segment.py` — segmentation only

```
python segment.py <input.tif> <output_mask.tif> [options]
```

Two segmentation backends are available:
- Classic `blob_log` (default) — uses background subtraction by morphological reconstruction, then Laplacian-of-Gaussian blob detection.
- Spotiflow (`--use_spotiflow`) — pretrained deep model.

**Key options**
- `--use_spotiflow` — use Spotiflow instead of `blob_log`
- `--spotiflow_model NAME` (default: `general`)
- `--prob_thresh F` — Spotiflow probability threshold
- `--spot_radius N` — mask radius for Spotiflow points (default: `1`)
- `--min_sigma F`, `--max_sigma F`, `--num_sigma N`, `--threshold F` — `blob_log` parameters
- `--disk_size N` — disk radius for background-removal reconstruction (default: `10`)
- `--remove_background_only` — write background-subtracted image, skip detection
- `--save_cleaned` — also save `<output>_cleaned.tif`
- `--save_blobs` — also save `<output>_blobs.csv`
- `--workers N` — thread count (default: `os.cpu_count()`)

**Example**
```
python segment.py data/cell1.tif data/cell1_mask.tif --use_spotiflow --save_blobs
```

### 3. `tracking.py` — link blobs across frames

```
python tracking.py <input.csv> <output.csv> [options]
```

`<input.csv>` must contain `time`, `y`, `x` columns (e.g. the `_blob.csv` written by `papa_analysis.py` or the `_blobs.csv` from `segment.py --save_blobs`).

**Options**
- `--search_range F` — max distance a particle can move between frames (default: `2`)
- `--memory N` — frames a particle may vanish for before being considered lost (default: `3`)
- `--group_size N` — enable cycle mode: link in groups of `N` frames, skipping `1` event frame between groups. Writes `<output>_cycle_summary.csv`.

**Examples**
```
# Single continuous track
python tracking.py data/cell1_blob.csv data/cell1_tracks.csv --search_range 3

# Cycle tracking (groups of 10 frames, 1 event frame between)
python tracking.py data/cell1_blob.csv data/cell1_tracks.csv --group_size 10
```

### 4. `ratio.py` — combine per-cell ratio CSVs

```
python ratio.py <input_dir> <output.csv>
```

Reads every `cell*.csv` in `<input_dir>` (sorted naturally: `cell1, cell2, ..., cell10`) and concatenates them into a single long-format CSV with a leading `cell_id` column.

Each input must have these columns (produced by `papa_analysis.py` as `<stem>_ratio.csv`):
```
cycle, DR_total, PAPA_total, ratio_DR_over_PAPA, ratio_PAPA_over_DR
```

**Example**
```
python ratio.py results/ratios/ results/all_cells_ratios.csv
```

## Typical workflow

```
# 1. Detect spots and compute per-cycle ratios for one cell
python papa_analysis.py data/cell1.tif 10 10

# 2. (optional) Link spots into tracks
python tracking.py data/cell1_blob.csv data/cell1_tracks.csv --group_size 10

# 3. After processing N cells, gather ratios into one table
# (copy each <stem>_ratio.csv as cellN.csv into results/ratios/ first)
python ratio.py results/ratios/ results/all_cells_ratios.csv
```
