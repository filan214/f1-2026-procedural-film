# Render preflight

| Check | Verified result |
|---|---|
| Blender and colour | 5.2.1 LTS, Khronos PBR Neutral, exposure −1, RGB PNG at 16 bits per channel |
| Blender MCP | Installed server 2.3.1, installed add-on 2.0, protocol 16. The MCP code call created the benchmark scene. |
| Cycles | NVIDIA GeForce RTX 3060 Laptop GPU, OptiX rendering and denoising, 6 GiB VRAM |
| FFmpeg | 8.1.1 full build |
| Isolated Python | 3.13.2, NumPy 2.5.5, SciPy 1.18.1, OpenCV 5.1.0, Pillow 13.0.0 |
| Type | JetBrains Mono Regular from local PyCharm. Barlow Condensed Regular and OFL downloaded with permission. |
| 540 × 960 cube | 3.247 s at 128 samples, threshold 0.03, first render of process |
| 540 × 960 proxy | 1.524 s at 128 samples, threshold 0.03, 200,000 polygons |
| 1080 × 1920 proxy | 5.003 s at 128 samples and 17.640 s at 512 samples, threshold 0.01 for the hook |
| 384-frame proxy estimate | 37.1 minutes, using measured full-resolution rates for both sample budgets |

Wall-clock times cover synchronization, tracing, denoising and writing the PNG. The cube includes first-render startup. The proxy omits the finished car's geometry, shaders, articulated motion and section transparency. The seven hero tests provide the next estimate. The projection excludes stills, encoding, QC, assets and revisions.
