#!/usr/bin/env -S uv run awdur/bootstrap/stage0.py execute
Build
=====

This documents and implements the build process for my blog.

Since I want to blog about the process of building the blog, most of the detail is in ``content/`` and is included here.
While it's probably possible to render this document to html, that's not it's main purpose.

Instead, it's here to provide the front-end to the build process.

.. include:: content/20261229T120920==13--blogging-with-awdur__awdur_blogging_docutils.rst
.. include:: content/20261230T125439==13=1--customising-page-layout__docutils_html.rst
.. include:: content/20261230T135417==13=2--my-blog-theme__css_html.rst
.. include:: content/20270101T140801==13=3--denote-integration__denote_docutils.rst
.. include:: content/20270101T141040==13=4--custom-roles__docutils.rst

.. code:: python
   :name: file://blog/main.py

   from blog import build_html
   build_html()


.. TODO: Figure out a nice way to export css.
