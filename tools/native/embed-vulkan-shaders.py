#!/usr/bin/env python3
"""Compile Vulkan GLSL shaders and embed their SPIR-V words in a C++ header."""
import pathlib
import subprocess
import sys

if len(sys.argv) != 5:
    raise SystemExit("usage: embed-vulkan-shaders.py glslangValidator vertex.glsl fragment.glsl output.h")

compiler, vertex, fragment, output = sys.argv[1:]
root = pathlib.Path(output).resolve().parent
root.mkdir(parents=True, exist_ok=True)

def compile_shader(source, stage, name):
    binary = root / (name + ".spv")
    subprocess.run(
        [compiler, "-V", "--target-env", "vulkan1.1", "-S", stage, "-o", str(binary), source],
        check=True,
    )
    data = binary.read_bytes()
    if len(data) < 20 or len(data) % 4:
        raise RuntimeError(f"invalid SPIR-V output: {binary}")
    words = [int.from_bytes(data[i:i + 4], "little") for i in range(0, len(data), 4)]
    return words

def declaration(name, words):
    values = ",\n    ".join(
        ", ".join(f"0x{word:08x}u" for word in words[i:i + 8])
        for i in range(0, len(words), 8)
    )
    return f"static const uint32_t {name}[] = {{\n    {values}\n}};\n"

vert = compile_shader(vertex, "vert", "bo1_triangle_vert")
frag = compile_shader(fragment, "frag", "bo1_triangle_frag")
text = "// Generated; do not edit. SPIR-V target: Vulkan 1.1.\n#pragma once\n#include <cstdint>\n"
text += declaration("bo1_vk_triangle_vert_spv", vert)
text += declaration("bo1_vk_triangle_frag_spv", frag)
pathlib.Path(output).write_text(text, encoding="utf-8")
print(f"Embedded Vulkan shaders: vertex={len(vert)} words fragment={len(frag)} words")
