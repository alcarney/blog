:title: Denote Integration
:date: 2027-01-01
:tags: denote, docutils
:identifier: 20270101T140801
:signature: 13=3

Denote Integration
==================

Dealing with denote style filenames is probably the main source of my problematic customisations for Sphinx.
But overall I really like the experience and I want to keep it going - with a few tweaks.

.. code:: python
   :name: file://blog/blog/__init__.py#denote-filename

   DENOTE_FILENAME = re.compile(
       r"""
       (?P<identifier>\d{8}T\d{6})
       (==(?P<signature>[^-]+))?
       --(?P<title>[^_]+)
       (__(?P<tags>[^.]+))?
       """,
       re.VERBOSE,
   )

As before, rather than use the full denote filename in the url, files get mapped to ``notes/<identifier>``

.. code:: python
   :name: file://blog/blog/__init__.py#get-output-filename

   def get_output_filename(outdir: pathlib.Path,file: pathlib.Path) -> pathlib.Path | None:
       if (match := DENOTE_FILENAME.match(file.name)) is None:
           print(f"Skipping non denote filename: {file.name!r}")
           return None

       return outdir / "notes" / match.group("identifier") / "index.html"


- Dropping the ``blog`` keyword.

- Introducing ``:published:``.
