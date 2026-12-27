// d3d9_backend.h - API-neutral native presentation/backend lifecycle seam.
// This first extraction deliberately covers native context/window lifecycle only.
// D3D9 resources, shaders, state translation and draw submission still live in the GLES shim.
#pragma once

#include "d3d9shim.h"

namespace d3d9shim {

class NativeBackend {
public:
    virtual ~NativeBackend() = default;
    virtual bool initialize(int width, int height) = 0;
    virtual void resize(int width, int height) = 0;
    virtual void present() = 0;
    virtual const char *name() const = 0;
};

// Creates the existing GLES host adapter. The host is copied by the adapter.
NativeBackend *createGLESBackend(const d3d9shim_host *host);

} // namespace d3d9shim
