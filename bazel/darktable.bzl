"""Build actions for generated configuration, module compilation, and staging."""

load("@rules_cc//cc:cc_binary.bzl", "cc_binary")

def _configure_impl(ctx):
    output = ctx.outputs.out
    ctx.actions.run_shell(
        inputs = [ctx.file.template, ctx.file._tool],
        outputs = [output],
        arguments = [ctx.file._tool.path, ctx.file.template.path, output.path] +
                    [key + "=" + value for key, value in ctx.attr.values.items()],
        command = 'exec python3 "$@"',
        mnemonic = "DarktableConfigure",
        use_default_shell_env = True,
    )

configure = rule(
    implementation = _configure_impl,
    attrs = {
        "out": attr.output(mandatory = True),
        "template": attr.label(allow_single_file = True, mandatory = True),
        "values": attr.string_dict(),
        "_tool": attr.label(allow_single_file = True, default = Label("//bazel:configure.py")),
    },
)

def module(directory, name, sources, api, deps = [], copts = []):
    output = directory + "/lib" + name + ".so"
    cc_binary(
        name = output,
        srcs = sources,
        copts = [
            "-fopenmp",
            "-fvisibility=hidden",
            "-include",
            "common/module_api.h",
            "-include",
            api,
        ] + copts,
        deps = ["//:module_headers"] + deps,
        linkshared = True,
        linkstatic = True,
        linkopts = ["-fopenmp"],
    )
    return ":" + output

def _distribution_impl(ctx):
    install = ctx.actions.declare_directory("darktable-install")
    inputs = {}
    for target, destination in ctx.attr.files.items():
        for file in target.files.to_list():
            inputs[file] = destination if destination else file.short_path
    for file in ctx.files.resources:
        if file.short_path.startswith("data/"):
            relative = file.short_path[len("data/"):]
        elif file.short_path.startswith("third_party/rawspeed/data/"):
            relative = "rawspeed/" + file.basename
        elif file.short_path.startswith("third_party/"):
            relative = file.short_path[len("third_party/"):]
        else:
            relative = file.basename
        inputs[file] = "share/darktable/" + relative
    ctx.actions.run_shell(
        inputs = list(inputs.keys()) + [ctx.file._tool],
        outputs = [install],
        arguments = [ctx.file._tool.path, install.path] +
                    [file.path + "=" + path for file, path in inputs.items()],
        command = 'exec python3 "$@"',
        mnemonic = "DarktableDistribution",
        use_default_shell_env = True,
    )
    return DefaultInfo(files = depset([install]))

distribution = rule(
    implementation = _distribution_impl,
    attrs = {
        "files": attr.label_keyed_string_dict(allow_files = True),
        "resources": attr.label_list(allow_files = True),
        "_tool": attr.label(allow_single_file = True, default = Label("//bazel:stage.py")),
    },
)

def _launcher_impl(ctx):
    install = ctx.file.distribution
    executable = ctx.actions.declare_file(ctx.label.name)
    ctx.actions.write(
        executable,
        """#!/bin/sh
set -eu
runfiles=${{RUNFILES_DIR:-"$0.runfiles"}}
install_dir=$(cd "$runfiles/{workspace}/{install}" && pwd -P)
if [ -n "${{BUILD_WORKING_DIRECTORY:-}}" ]; then
  cd "$BUILD_WORKING_DIRECTORY"
fi
exec "$install_dir/bin/{program}" "$@"
""".format(workspace = ctx.workspace_name, install = install.short_path, program = ctx.label.name),
        is_executable = True,
    )
    return DefaultInfo(executable = executable, runfiles = ctx.runfiles(files = [install]))

launcher = rule(
    implementation = _launcher_impl,
    attrs = {"distribution": attr.label(allow_single_file = True, mandatory = True)},
    executable = True,
)
