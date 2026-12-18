# PixelLab — Smart Image Processing and Analysis System

Digital Image Processing final practical project  
Student: Emad Alaa Jaber  
Instructor: Dr. Samy Salamah

## Start on Windows

1. Extract the ZIP to its own folder (do not run from inside ZIP).
2. Install Python 3.10 or newer if not already installed.
3. Double-click **START_WINDOWS.bat**. If NumPy and Pillow are already installed in the selected Python, it runs immediately. Otherwise it creates a virtual environment and installs them (internet needed once for installation).
4. The default browser opens PixelLab. If it does not open, copy the printed local address into the browser. Keep the terminal open. Close with Ctrl+C.

Alternatively, in PowerShell inside the extracted PixelLab directory:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

On Linux / macOS: `python3 -m venv .venv`, `source .venv/bin/activate`, `python -m pip install -r requirements.txt`, `python main.py`.

All processing runs locally on 127.0.0.1. No account, cloud API or network connection is needed after dependencies are installed. A normal browser with JavaScript is required. Input JPG, PNG, BMP, TIFF up to 2 MP / 30 MB; decoded images are normalized to 8-bit L or RGB. Use Reset to return to the original; Previous result chains operations, e.g. noise → median.

## Modules
- Representation: RGB, grayscale, separate R/G/B channels, histogram.
- Enhancement: log transform, percentile contrast stretch, CDF equalization.
- Filtering and noise: mean, median, Gaussian, Laplacian sharpening, local Wiener, Gaussian noise, salt & pepper.
- Edges: Roberts, Prewitt, Sobel, Laplacian, Canny implemented step by step.
- Segmentation: global, Otsu, adaptive, RGB/HSI color mask; mask and extracted region.
- Features: histogram, mean, population variance/std; connected components, pixel area, pixel-side perimeter, bounding box, CSV.
- Color: HSI planes and RGB round trip, complement, color slicing/segmentation, RGB or intensity-only smoothing/sharpening; HSI equations follow course notes.
- Compression: JPEG encoding/decoding via Pillow, real input and JPEG byte counts, ratio, MSE/PSNR. Save result exports the actual JPEG stream for JPEG processing; other results use PNG.

Quality measures compare primary result to original; input MSE/PSNR compare to the immediate source. If shapes differ in channel count, grayscale is replicated to RGB. Exact equality gives infinite PSNR. Histograms use rounded BT.601 grayscale.

## Project structure
```
main.py                 Local HTTP server and JSON endpoints
pixelcore/
  basic.py              Intensity transforms / histogram / metrics
  spatial.py            Explicit filters, noise, derivative operators
  color.py              HSI conversion, color masks, color processing
  regions.py            Thresholding, BFS components and geometry
  files.py              Decode, PNG, JPEG I/O
  catalog.py            Algorithm definitions, parameter validation, dispatch
web/                    HTML, CSS, JavaScript graphical interface
samples/                Three demonstration inputs
tests/                  33 unit / HTTP tests + experiment and GUI check scripts
results/                Measured data and test log; experiments regenerate output images
docs/                   Learning notes (private course report is not published)
```

## Verify and demonstrate
```
python -m unittest discover -s tests -v
python tests/experiments.py
```
Optional visual test: install playwright for the test only (`python -m pip install playwright`; `python -m playwright install chromium`). Run the server and then `python tests/capture_gui.py` in a second terminal. It captures actual interface screenshots into results. Set PIXELLAB_CHROMIUM to a chromium executable if you prefer system Chromium. Browser test was not executed successfully in the authoring environment because no usable local Chromium binary was provided. The numeric and HTTP tests were executed successfully. For report submission, capture actual screenshots on your computer; the report's interface diagram is a layout guide rather than a live screenshot. The private course report is retained separately.

Suggested demo:
1. Low contrast → Contrast stretching, then equalization; compare histograms.
2. Natural peppers → Salt & pepper noise (5%, seed 42) → Previous result → Median filter (3). Compare MSE and PSNR against original. Reset.
3. Natural peppers → Canny, compare Sobel, etc.
4. Six objects → Otsu Dark; then Object measurements Dark, threshold 128, min area 30, 8-connected. Show Object boxes and export CSV.
5. Peppers → RGB → HSI → RGB; compare complement and color slicing.
6. Peppers → JPEG 20, 50, 90 on Original; compare byte counts and PSNR.

## Image provenance
- peppers.jpg: USC-SIPI Peppers (4.2.07), 512x512 JPEG extracted from page 3 of the student's Assignment 1 PDF. The original source is already JPEG in this extract; the compression test is a re-encoding comparison.
- low_contrast.png: programmatically derived from the Splash photograph cropped from the student's Assignment 2 PDF, page 3 (round(90 + 0.28 * RGB)). The cropped reference is included as splash_reference.png.
- objects.png: synthetic six-object image drawn for this project.
- All numerical and output examples are generated by tests/experiments.py.

## Deploy to Render

The root `render.yaml` defines a **free** Python web service. Connect this repository on Render and create a Blueprint, or choose a Web Service with:
- Runtime: Python 3.12.8
- Build command: `python -m pip install -r requirements.txt`
- Start command: `python main.py --host 0.0.0.0 --no-browser`
- Instance: Free
- Environment variable: `PIXELLAB_HOSTED=1`
- Health check: `/health`

Hosted mode binds to the platform's PORT, restricts images to 1 megapixel / 8 MB per file and processes one request at a time to limit memory on the free tier. Uploaded image contents are sent to the Python service for processing, but are not written to disk. Do not upload confidential images to the public demo. Local mode preserves the original limits and launch behavior. Free services can sleep when inactive. The first request after inactivity may take longer.
