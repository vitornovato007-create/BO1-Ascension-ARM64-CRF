# V2-A status: initial native backend lifecycle seam

Branch: `crf/dxvk-manager-experimental`

## Scope implemented

This change introduces a small API-neutral `NativeBackend` interface for the native D3D9 shim lifecycle:
- initialize the native graphics context;
- resize the drawable;
- present/swap the drawable;
- report the backend name.

The current GLES host callbacks are now wrapped by `GLESBackend`. Native `Device::createContext`, resize handling and `Present` use this adapter. The adapter copies the registered host callback struct so its lifetime does not depend on the caller's temporary struct.

The existing WebGL/Emscripten context path remains unchanged. The native default remains GLES. No Vulkan backend is selected or registered by this change.

## Explicit limitations

This is the first V2-A extraction slice, not the complete D3D9 renderer abstraction.

The following remain directly GLES-specific and have not yet been moved behind backend operations:
- GL state cache and state application;
- texture and surface allocation/upload/destruction;
- vertex/index buffer allocation and uploads;
- shader translation/compilation/program cache;
- framebuffer creation, clears, blits and readbacks;
- D3D9 draw submission and query handling.

The next V2-A increment must move these operations behind opaque backend resources and commands. Only after that boundary is broad enough should a Vulkan implementation be attached.

## Compatibility and validation

- GLES remains the only native implementation and default.
- DXVK bridge code and renderer selection are not changed.
- The V1 Vulkan triangle source and pipeline are not changed.
- The triangle has **not** been reported as tested on the target phone; this status makes no claim that it works.
- No build, APK generation, device run or GitHub Actions workflow was executed for this change.

## Files in this slice

- `src/web/d3d9/d3d9_backend.h`: API-neutral lifecycle interface.
- `src/web/d3d9/d3d9_backend_gles.cpp`: existing native host callbacks wrapped as GLES backend.
- `src/web/d3d9/d3d9_internal.h`: backend interface included by the shim.
- `src/web/d3d9/d3d9_device.h`: native backend ownership added to Device.
- `src/web/d3d9/d3d9_device.cpp`: context creation, resize and present routed through the adapter.

The CMake source glob in `d3d9shim.cmake` already includes `d3d9_*.cpp`, so the new implementation is part of the shim target without changing build configuration.
