#!/usr/bin/env python3
"""Build an evaluation-only fm wrapper for a local Chat Completions server."""

import pathlib
import shlex


def write_provider_fm(folder, base_url, model, real_fm):
    folder = pathlib.Path(folder)
    wrapper = folder / "provider-fm.zsh"
    executable = shlex.quote(str(pathlib.Path(real_fm).resolve()))
    wrapper.write_text(
        "#!/bin/zsh -f\n"
        "# Guardrails and --greedy are specific to Apple's provider interface.\n"
        "# The local llama.cpp server uses --temp 0 for greedy sampling. Keep\n"
        "# every other argument in its original separate position.\n"
        "args=()\n"
        "while (( $# )); do\n"
        "  case $1 in\n"
        "    (--guardrails) shift 2 ;;\n"
        "    (--greedy) shift ;;\n"
        "    (*)\n"
        "      args+=(\"$1\")\n"
        "      shift\n"
        "    ;;\n"
        "  esac\n"
        "done\n"
        f"exec {executable} \"${{args[@]}}\" --model-provider {shlex.quote(base_url)} --model {shlex.quote(model)}\n",
        encoding="utf-8",
    )
    wrapper.chmod(0o700)
    return wrapper
