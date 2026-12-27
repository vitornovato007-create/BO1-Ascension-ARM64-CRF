# Native Vulkan: D3D9 shim audit and backend extraction

Status: V1 diagnostic triangle is present on `crf/dxvk-manager-experimental`. This document records the source-level audit that must guide the next implementation stage. It does not claim that BO1 is rendered by Vulkan.

## Audit scope

Reviewed on branch `crf/dxvk-manager-experimental`:
- `src/web/d3d9/d3d9_internal.h`
- `src/web/d3d9/d3d9_device.cpp`
- `src/web/d3d9/d3d9_draw.cpp`
- `src/web/d3d9/d3d9_resources.cpp`
- `src/web/d3d9/d3d9_framebuffer.cpp`
- `src/web/d3d9/d3d9shim.cmake`
- `src/native/native_video.cpp`
- `src/native/native_vulkan_renderer.cpp`

## Findings from the current implementation

### 1. The existing D3D9 shim is GL-coupled, not backend-neutral

- `d3d9_internal.h` includes GLES headers and exposes GL types in shared implementation structures.
- `GLStateCache` stores GL object names and GL state enums.
- `TexStorage` stores a `GLuint` texture, a GL target, GL allocation state, and GL upload methods (`ensureGL`, `flushUploads`, `destroyGL`).
- `Surface` exposes GL-specific methods and state (`ensureGL`, `attach`, renderbuffer name).
- `Device::createContext` obtains a GLES context through `d3d9shim_host::create_context`, then reads capabilities with GL calls.
- Device initialization creates GL framebuffer scratch objects and initializes GL state.
- `d3d9_draw.cpp` implements state application, shader/program caching, vertex attributes, samplers and draw submission using GLES.
- `d3d9_framebuffer.cpp` uses GL framebuffer binding, clear, blit and readback operations.
- `d3d9_resources.cpp` performs GL texture allocation, upload and deletion.

Conclusion: the current classes cannot safely become a Vulkan renderer by changing only the present function or the platform window. The graphics-resource and command paths are GL-specific throughout.

### 2. Existing CPU-side texture data is reusable in concept

`TexStorage::Image::shadow` retains CPU-side D3D-layout bytes and tracks dirty regions, locks, mip levels, faces and volume slices. `TexStorage::lock/unlock` performs the CPU-side lock bookkeeping.

The current GL upload path also contains software decompression selection:
- DXT1 -> RGBA8
- DXT2/DXT3 -> DXT3 RGBA8
- other compressed formats currently fall through to the DXT5 RGBA8 conversion path

This is useful evidence of an existing CPU data model, but its GL allocation/upload implementation must not be reused as Vulkan code. The decoder mappings must be checked against every compressed D3D format actually used by BO1 before treating them as complete.

### 3. Framebuffer and draw operations need explicit Vulkan equivalents

The current framebuffer implementation uses GL FBOs for render-target binding, clears, StretchRect blits, ColorFill and readback. Vulkan will need explicit image layouts, render-pass or equivalent attachment handling, barriers, image copies/blits and staging-buffer readback.

The current draw path uses GL state mutation and GL program binding. Vulkan needs immutable graphics pipelines keyed by shader pair, vertex declaration, render-target/depth formats, blend/depth/stencil/raster state and relevant dynamic state. A direct one-to-one translation of each GL state setter would create excessive pipeline churn.

### 4. Current V1 Vulkan code is only a diagnostic draw

`native_vulkan_renderer.cpp` owns a Vulkan instance/device/surface/swapchain, render pass, command resources and the diagnostic triangle pipeline. Its public API only initializes, presents a colored clear plus triangle, and shuts down. It does not expose D3D9 resources, state, shaders or draw calls.

`native_video.cpp` also contains a standalone Vulkan test lifecycle. It is deliberately separate from the normal game renderer lifecycle. The game window/context selection and renderer lifetime still need an explicit integration design before BO1 can submit Vulkan frames.

### 5. Build isolation is incomplete for a production native-Vulkan profile

The current CMake still builds and links `bo1_d3d9shim` when `BO1_NATIVE_RENDERER` is enabled. The DXVK bridge is conditionally built separately, but the native Vulkan triangle is currently compiled into the engine for Android. A future native-Vulkan game profile must avoid compiling the GLES-only D3D9 shim as the active renderer and must not require DXVK headers, binaries or packaging.

Do not remove the existing GLES or DXVK profiles while the replacement is incomplete.

## Recommended extraction architecture

Keep the engine-facing COM/D3D9 interface and object lifetime model, but move graphics work behind a renderer backend boundary. The boundary should be narrow and explicit rather than exposing GL or Vulkan types to the engine.

Initial backend contract responsibilities:
- device/context creation, reset, frame begin/end and present;
- creation/destruction of buffers, textures and surfaces;
- resource upload and readback;
- shader creation and binding;
- render/sampler/texture-stage state updates;
- vertex/index binding and draw submission;
- clear, render-target binding and resource copies;
- capability reporting and deterministic unsupported-feature diagnostics.

Use opaque backend resource handles. Do not put `GLuint`, `VkImage`, `VkBuffer`, `VkPipeline` or other API-specific handles into the COM-facing interface or the 32-bit game ABI. Keep all Vulkan handles inside the native Vulkan backend.

The first extraction should not attempt to port every D3D9 feature. It should establish the interface and implement a focused vertical slice with tests before moving the full game.

## Next implementation sequence

### V2-A — backend boundary (next coding task)
1. Define a renderer backend interface with opaque handles and explicit result codes.
2. Keep the existing GLES implementation as the default implementation behind that boundary.
3. Add a backend selection/build switch without changing the current runtime default.
4. Add a compile-time/API smoke test proving that the GLES profile still builds through the new boundary.
5. Do not enable Vulkan game rendering yet.

### V2-B — Vulkan vertical slice
1. Implement a Vulkan backend object using the existing V1 WSI/device lifecycle.
2. Add one vertex buffer, one index buffer, a minimal shader pair, and a simple texture-free draw.
3. Add a focused test that submits a known triangle through the backend interface (not through a special hard-coded path).
4. Verify resize/recreate and resource destruction.
5. Keep Vulkan profile opt-in and preserve GLES/DXVK profiles.

### V2-C — D3D9 feature migration
Port in dependency order: buffers and vertex declarations; shader translation/reflection; texture formats/uploads; render targets/depth; raster/sampler states; draw variants; copies/readbacks; queries only if the engine requires them. Build a conformance test for each group.

## Acceptance rules

- A successful Vulkan WSI test is not proof of D3D9 rendering.
- The existing diagnostic triangle is not proof that D3D9 commands are routed to Vulkan.
- Do not route Vulkan selection silently to GLES or DXVK.
- Do not remove GLES or DXVK while the native Vulkan profile is incomplete.
- Do not claim BO1 front-end or map compatibility until the corresponding game scene has been tested on the Vulkan backend.
- Do not dispatch GitHub Actions automatically; the repository owner runs the manual workflow.
