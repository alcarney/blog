# /// script
# dependencies = [
#   "docutils",
# ]
# ///

import argparse
import importlib
import importlib.abc
import importlib.util
import pathlib
import sys
from urllib.parse import urlsplit

from docutils import io, nodes
from docutils.core import publish_programmatically
from docutils.transforms import Transform
from docutils.writers import Writer


def define_render_command(commands):
    parser = commands.add_parser("render", help="render a document as a HTML file.")
    parser.set_defaults(writer="html5")

    parser.add_argument("document", help="the document to process")
    parser.add_argument("-o", "--output", help="the file to write to", default="-")


def define_export_command(commands):
    parser = commands.add_parser(
        "export", help="export files defined in a document to disk."
    )
    parser.set_defaults(writer=FileUriWriter())

    parser.add_argument("document", help="the document to process")
    parser.add_argument("-o", "--output", help="the folder to write to", default="-")


class FileUriAssembler(Transform):
    default_priority = 500

    def __init__(self, document: nodes.document, startnode: nodes.Node | None = None):
        super().__init__(document, startnode)
        self.files = {}

    def apply(self):
        for code_block in self.document.findall(condition=nodes.literal_block):
            for name in code_block["names"]:
                if (uri := urlsplit(name)).scheme != "file":
                    continue
                file = self.files.setdefault(uri.path, []).append(code_block.astext())

        self.document["files"] = {
            filename: "\n\n".join(blocks) for filename, blocks in self.files.items()
        }


class FileUriWriter(Writer):
    def get_transforms(self):
        return super().get_transforms() + [FileUriAssembler]

    def write(self, document: nodes.document, destination: io.Output):
        self.document = document
        self.destination = destination

        files = document.attributes.get("files", {})
        if (output := destination.destination_path) == "-":
            document.reporter.error("You must provide a directory to write to.")
            return

        base = pathlib.Path(output)
        for filename, content in files.items():
            if filename.startswith("/"):
                filepath = base / filename[1:]
            else:
                filepath = base / filename

            if not filepath.parent.exists():
                filepath.parent.mkdir(parents=True)

            filepath.write_text(content)
            print(f"Exported {filepath.relative_to('.')}")


def define_execute_command(commands):
    parser = commands.add_parser(
        "execute", help="execute a python file defined in a document."
    )
    parser.set_defaults(
        writer=PythonFileRunner(),
        output="-",  # stdout
    )

    parser.add_argument("document", help="the document to process")
    parser.add_argument("target", help="the python file to execute")
    parser.add_argument(
        "target_args",
        nargs=argparse.REMAINDER,
        help="arguments to pass to the python file",
    )


class PythonFileRunner(Writer):
    def get_transforms(self):
        return super().get_transforms() + [FileUriAssembler]

    def write(self, document: nodes.document, destination: io.Output):
        self.document = document
        self.destination = destination

        settings = self.document.settings
        if (target := settings.cli["target"]) is None:
            document.reporter.error("You must specify a target to run")
            return

        # Make the files defined by this document importable
        finder = DictionaryModuleFinder(document)
        sys.meta_path.append(finder)

        files = document.attributes.get("files", {})
        if (file := files.get(target)) is None:
            document.reporter.error(f"Target {target!r} is not defined")
            return

        # Compile the file to be executed.
        code = compile(file, target, "exec")

        # Execute the file, making sure to make it look like it was called
        # with the correct arguments.
        sys_argv, sys.argv = sys.argv, [target, *settings.cli["target_args"]]
        exec(code)

        # Restore the original set of arguments.
        sys.argv = sys_argv


class DictionaryModuleFinder(importlib.abc.MetaPathFinder):
    def __init__(self, document: nodes.document):
        files = document.attributes.get("files", {})
        self.modules = {
            filename_to_modname(p): code
            for f, code in files.items()
            if (p := pathlib.Path(f)).suffix == ".py"
        }
        self.loader = DictionaryModuleLoader(self.modules)

    def find_spec(self, fullname: str, path: str | None, target=None):
        if fullname in self.modules:
            is_package = (
                len([k for k in self.modules if k.startswith(f"{fullname}.")]) > 0
            )
            return importlib.util.spec_from_loader(
                fullname, self.loader, is_package=is_package
            )


def filename_to_modname(filepath: pathlib.Path) -> str:
    parents = filepath.parts[:-1]
    if parents[0] == "/":
        parents = parents[1:]

    if filepath.stem == "__init__":
        return ".".join(parents)

    return ".".join([*parents, filepath.stem])


class DictionaryModuleLoader(importlib.abc.InspectLoader):
    def __init__(self, modules: dict[str, str]):
        self.modules = modules

    def get_source(self, fullname: str):
        return self.modules.get(fullname)


def main():
    cli = argparse.ArgumentParser(description="awdur: stage 0")
    commands = cli.add_subparsers(title="commands")

    define_render_command(commands)
    define_export_command(commands)
    define_execute_command(commands)

    args = cli.parse_args()
    if not hasattr(args, "document"):
        cli.print_help()
        sys.exit(1)

    settings = {
        "syntax_highlight": "none",  # needed to avoid errors due to missing pygments dependency.
        "cli": vars(
            args
        ),  # pass cli arguments as document settings under the 'cli' attribute
    }

    publish_programmatically(
        source_class=io.FileInput,
        source=None,
        source_path=args.document,
        destination_class=io.FileOutput,
        destination=None,
        destination_path=args.output,
        reader="standalone",
        reader_name=None,
        parser="restructuredtext",
        parser_name=None,
        writer=args.writer,
        writer_name=None,
        settings=None,
        settings_spec=None,
        settings_overrides=settings,
        config_section=None,
        enable_exit_status=True,
    )


if __name__ == "__main__":
    main()
