:title: Rethinking Awdur
:date: 2026-12-14
:tags: docutils, python
:identifier: 20261214T201448
:signature: 12=1

Rethinking ``awdur``
====================

.. container:: post-teaser

   `awdur <https://github.com/swyddfa/awdur>`__ is my attempt at building a tool for literate programming on top of
   `docutils <https://docutils.sourceforge.io/docs/index.html>`__ and/or `sphinx <https://www.sphinx-doc.org/en/master/>`__.

    I think there are some interesting ideas in `awdur v0.3.0 <https://pypi.org/project/awdur/0.3.0/>`__ and I'm already using it in many places on this site but let's just say aspects of both the tool's implementation and its usage are not sparking joy.

    I've decided that I need to take a step back and experiment more, both with the mechanics of implementing a literate programming tool and the art of writing the literate programs themselves.

To enable this experimentation, I do need some minimal version of ``awdur``, but what?
The simplest implementation would be a script that either renders a document to html, or concatenates all the code blocks in the document into a single file.
It was easy to implement however you very quickly realise the limitations of that approach and before long I decided a more sophisticated baseline was needed.

``awdur``: Stage 0
------------------

I'm calling this script "Stage 0" in the hope that it's expressive enough for me to eventually bootstrap the "final" version of ``awdur`` out of it.

Naming Code Blocks
""""""""""""""""""
Writing any non-trivial literate program requires you to name you code blocks so that you can describe how they should be assembled into the final program.

Currently, ``awdur`` allows you to place code blocks ``:in-projects:``, ``:in-files:`` within those projects, and ``:in-slots:`` within those files, even ``:at-revisions:`` of the project.
If multiple code blocks share the same ``(project, file, slot, revision)`` data, ``awdur`` concatenates them together, which I have found to be quite useful.
However, this approach does have some drawbacks:

- If a ``slot`` is composed of multiple code blocks, they all need to be duplicated at a later ``revision``, even if only a single block has changed.
- Having 4 separate (non-standard) fields to carry the metadata around introduces a fair amount of overhead just making sure each value it propagated to where it needs to be.

At some point, I realised that docutils' `code:: <https://docutils.sourceforge.io/docs/ref/rst/directives.html#code>`__ directive supports ``:names:`` out of the box and I wondered if I could come up with some naming scheme that would allow me to piggyback on the existing field.

Then I realised I could just use a URI (Universal Resource Identifier - :rfc:`3986`)::

  <scheme>://<authority>/<path>?<query>#<fragment>

Web addresses (e.g. ``https://www.alcarney.me/blog``) are probably the canonical example of a URI.

However, if we get somewhat creative with the interpretation of some of the components we can use a URI to encode all the information currently tracked by ``awdur``::

  file://<project>@<revision>/<file>#<slot>

for example: ``file://awdur@r1/bootstrap/stage0.py#imports``.

Setup
-----

First, the script declares a :pep:`723` inline script metadata block to bring in `docutils <https://docutils.sourceforge.io/>`__ as the only external dependency

.. code:: python
   :name: file://awdur@r1/bootstrap/stage0.py#script-meta

   # /// script
   # dependencies = [
   #   "docutils",
   # ]
   # ///


Not the most interesting of details, but in the absence of anything "smart" the script's imports need to be defined somewhere.

.. code:: python
   :name: file://awdur@r1/bootstrap/stage0.py#imports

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

Rendering files
---------------

Rendering documents as HTML files is the simplest feature since ``docutils`` already implements it out of the box.
All we need to do is to define a cli parser for the command to provide the arguments expected by the script's ``main()`` function.

.. code:: python
   :name: file://awdur@r1/bootstrap/stage0.py#define-render-command

   def define_render_command(commands):
       parser = commands.add_parser("render", help="render a document as a HTML file.")
       parser.set_defaults(writer="html5")

       parser.add_argument("document", help="the document to process")
       parser.add_argument("-o", "--output", help="the file to write to", default="-")

Exporting Files
---------------

Now that the assembly of files is handled elsewhere, exporting the files to disk is straightforward enough.

.. code:: python
   :name: file://awdur@r1/bootstrap/stage0.py#define-export-command

   def define_export_command(commands):
       parser = commands.add_parser("export", help="export files defined in a document to disk.")
       parser.set_defaults(writer=FileUriWriter())

       parser.add_argument("document", help="the document to process")
       parser.add_argument("-o", "--output", help="the folder to write to", default="-")


``file://`` Handling
""""""""""""""""""""

Assembling files defined in a document can be achieved by iterating over all the code blocks and sorting them into dictionary, using the associated filepath as the key.

So that it can be reused in multiple places, I think it makes sense for this to be a transform.

.. code:: python
   :name: file://awdur@r1/bootstrap/stage0.py#file-uri-assembler

   class FileUriAssembler(Transform):

       default_priority = 500

       def __init__(self, document: nodes.document, startnode: nodes.Node | None = None):
           super().__init__(document, startnode)
           self.files = {}

       def apply(self):
           for code_block in self.document.findall(condition=nodes.literal_block):
               for name in code_block['names']:
                   if (uri := urlsplit(name)).scheme != 'file':
                       continue
                   file = self.files.setdefault(uri.path, []).append(code_block.astext())

           self.document['files'] = {
               filename: '\n\n'.join(blocks) for filename, blocks in self.files.items()
           }

Of course, this doesn't implement the full vision behind the uri scheme but it covers enough to be useful.

``file://`` Writing
"""""""""""""""""""

.. code:: python
   :name: file://awdur@r1/bootstrap/stage0.py#file-uri-writer

   class FileUriWriter(Writer):

       def get_transforms(self):
           return super().get_transforms() + [FileUriAssembler]

       def write(self, document: nodes.document, destination: io.Output):
           self.document = document
           self.destination = destination

           files = document.attributes.get('files', {})
           if (output := destination.destination_path) == '-':
               document.reporter.error("You must provide a directory to write to.")
               return

           base = pathlib.Path(output)
           for filename, content in files.items():
               if filename.startswith('/'):
                   filepath = base / filename[1:]
               else:
                   filepath = base / filename

               if not filepath.parent.exists():
                   filepath.parent.mkdir(parents=True)

               filepath.write_text(content)
               print(f"Exported {filepath.relative_to('.')}")


Executing Files
---------------

Where the document defines ``*.py`` files we can go further and execute their contents directly without first exporting them to files on disk.

.. code:: python
   :name: file://awdur@r1/bootstrap/stage0.py#define-execute-command

   def define_execute_command(commands):
       parser = commands.add_parser("execute", help="execute a python file defined in a document.")
       parser.set_defaults(
           writer=PythonFileRunner(),
           output='-',  # stdout
       )

       parser.add_argument("document", help="the document to process")
       parser.add_argument("target", help="the python file to execute")
       parser.add_argument(
           "target_args",
           nargs=argparse.REMAINDER,
           help="arguments to pass to the python file",
       )

.. code:: python
   :name: file://awdur@r1/bootstrap/stage0.py#python-file-runner

   class PythonFileRunner(Writer):

       def get_transforms(self):
           return super().get_transforms() + [FileUriAssembler]

       def write(self, document: nodes.document, destination: io.Output):
           self.document = document
           self.destination = destination

           settings = self.document.settings
           if (target := settings.cli['target']) is None:
               document.reporter.error("You must specify a target to run")
               return

           # Make the files defined by this document importable
           finder = DictionaryModuleFinder(document)
           sys.meta_path.append(finder)

           files = document.attributes.get('files', {})
           if (file := files.get(target)) is None:
               document.reporter.error(f"Target {target!r} is not defined")
               return

           # Compile the file to be executed.
           code = compile(file, target, 'exec')

           # Execute the file, making sure to make it look like it was called
           # with the correct arguments.
           sys_argv, sys.argv = sys.argv, [target, *settings.cli['target_args']]
           exec(code)

           # Restore the original set of arguments.
           sys.argv = sys_argv

There are a lot of issues that come with executing the file in-process like this but it's not intended to be a general solution.
Instead I'm hoping this is the first pass of a mechanism allowing documents to take control over their own publishing.

As with most things in Python, the import system can be extended, and it's surprisingly easy to do - once you know how the pieces fit together.

Module Discovery
""""""""""""""""

The first component we need is a `meta path finder <https://docs.python.org/3/library/importlib.html#importlib.abc.MetaPathFinder>`__,
these are responsible for taking a module name e.g. ``docutils.nodes`` and returning a
`ModuleSpec <https://docs.python.org/3/library/importlib.html#importlib.machinery.ModuleSpec>`__ that describes how to load it.

For the implementation of our meta path finder, we'll assume we have access to a module dictionary that maps file names to their corresponding source code.

.. code:: python
   :name: file://awdur@r1/bootstrap/stage0.py#dict-module-finder

   class DictionaryModuleFinder(importlib.abc.MetaPathFinder):

       def __init__(self, document: nodes.document):
           files = document.attributes.get("files", {})
           self.modules = {
               filename_to_modname(p): code
               for f, code in files.items()
               if (p := pathlib.Path(f)).suffix == '.py'
           }
           self.loader = DictionaryModuleLoader(self.modules)

       def find_spec(self, fullname: str, path: str | None, target = None):
           if fullname in self.modules:
               is_package = len([k for k in self.modules if k.startswith(f'{fullname}.')]) > 0
               return importlib.util.spec_from_loader(fullname, self.loader, is_package=is_package)

The only interesting thing to note here is that to support nested modules i.e. the ``y`` in ``x.y`` we need to indicate if the parent module (``x``) is a package.

Oh, and the ability to transform a filepath into its corresponding module name.

.. code:: python
   :name: file://awdur@r1/bootstrap/stage0.py#filename-to-modname

   def filename_to_modname(filepath: pathlib.Path) -> str:
       parents = filepath.parts[:-1]
       if parents[0] == '/':
           parents = parents[1:]

       if filepath.stem == '__init__':
           return '.'.join(parents)

       return '.'.join([*parents, filepath.stem])


Module Loading
""""""""""""""

Once you've discovered a module you need to be able to load the code it contains.
Thankfully, there's the `InspectLoader <https://docs.python.org/3/library/importlib.html#importlib.abc.InspectLoader>`__ class we can use as the base.
The only method we have to implement is the one that provides the module's source code.

.. code:: python
   :name: file://awdur@r1/bootstrap/stage0.py#dict-mod-loader

   class DictionaryModuleLoader(importlib.abc.InspectLoader):

       def __init__(self, modules: dict[str, str]):
           self.modules = modules

       def get_source(self, fullname: str):
           return self.modules.get(fullname)


``main()``
----------

With most of the details taken care of, its time to bring them all together in the main script.

.. code:: python
   :name: file://awdur@r1/bootstrap/stage0.py#main

   def main():
       cli = argparse.ArgumentParser(description="awdur: stage 0")
       commands = cli.add_subparsers(title="commands")

       define_render_command(commands)
       define_export_command(commands)
       define_execute_command(commands)

       args = cli.parse_args()
       if not hasattr(args, 'document'):
           cli.print_help()
           sys.exit(1)

       settings = {
           'syntax_highlight': 'none', # needed to avoid errors due to missing pygments dependency.
           'cli': vars(args), # pass cli arguments as document settings under the 'cli' attribute
       }

       publish_programmatically(
           source_class=io.FileInput, source=None, source_path=args.document,
           destination_class=io.FileOutput, destination=None, destination_path=args.output,
           reader='standalone', reader_name=None,
           parser='restructuredtext', parser_name=None,
           writer=args.writer, writer_name=None,
           settings=None, settings_spec=None,
           settings_overrides=settings,
           config_section=None,
           enable_exit_status=True,
       )

   if __name__ == '__main__':
       main()
