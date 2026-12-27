// d3d9_backend_gles.cpp - native GLES implementation of the backend lifecycle seam.
#include "d3d9_backend.h"

namespace d3d9shim {
namespace {

class GLESBackend final : public NativeBackend {
public:
    explicit GLESBackend(const d3d9shim_host &host) : m_host(host) {}

    bool initialize(int width, int height) override
    {
        return m_host.create_context && m_host.create_context(width, height) != 0;
    }

    void resize(int width, int height) override
    {
        if (m_host.resize)
            m_host.resize(width, height);
    }

    void present() override
    {
        if (m_host.swap)
            m_host.swap();
    }

    const char *name() const override { return "OpenGL ES 3"; }

private:
    d3d9shim_host m_host{};
};

} // namespace

NativeBackend *createGLESBackend(const d3d9shim_host *host)
{
    if (!host || !host->create_context)
        return nullptr;
    return new GLESBackend(*host);
}

} // namespace d3d9shim
