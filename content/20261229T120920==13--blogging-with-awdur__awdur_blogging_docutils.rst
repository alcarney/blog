:title: Blogging with Awdur
:date: 2026-12-29
:tags: awdur, blogging, docutils
:identifier: 20261229T120920
:signature: 13

Blogging with Awdur
===================

I've gone crazy and have decided to move away from Sphinx for this website.
Not because Sphinx is bad (quite the opposite!) rather I'm already `stretching` it in directions that are `likely to break` and this feels like a good way to flesh out some potential ideas for ``awdur``.

.. code:: python
   :name: file://blog/blog/__init__.py#imports

   import argparse
   import pathlib
   import re

   from docutils import io
   from docutils.core import publish_programmatically
   from docutils.parsers.rst.roles import register_canonical_role

   from blog.html import BlogHtmlWriter
   from blog.roles import kbd_role

Denote
------

Dealing with denote style filenames is probably the main source of my problematic customisations for Sphinx.
But overall I really like the experience and I want to keep it going - with a few tweaks.

- Dropping the ``blog`` keyword.

- Introducing ``:published:``.


Theme
-----



Build Html
----------

.. code:: python
   :name: file://blog/blog/__init__.py#main

   def build_html():
       cli = argparse.ArgumentParser()
       cli.add_argument("-o", "--output", type=pathlib.Path)
       args = cli.parse_args()
       content = pathlib.Path("content")

       settings = {
           'syntax_highlight': 'none', # needed to avoid errors due to missing pygments dependency.
           'stylesheet_dirs': [str(args.output.resolve())],
           'stylesheet_path': 'static/css/styles.css',
       }

       register_canonical_role('kbd', kbd_role)

       for file in content.glob("*.rst"):
           if (output := get_output_filename(args.output, file)) is None:
               continue

           if not output.parent.exists():
               output.parent.mkdir(parents=True)

           publish_programmatically(
               source_class=io.FileInput, source=None, source_path=str(file),
               destination_class=io.FileOutput, destination=None, destination_path=output,
               reader='standalone', reader_name=None,
               parser='restructuredtext', parser_name=None,
               writer=BlogHtmlWriter(), writer_name=None,
               settings=None, settings_spec=None,
               settings_overrides=settings,
               config_section=None,
               enable_exit_status=True,
           )
