:title: Custom Roles
:date: 2027-01-01
:tags: docutils
:identifier: 20270101T141040
:signature: 13=4

Custom Roles
============

Some are essentially re-implementing parts of Sphinx I lost when moving to my own setup.

.. code:: python
   :name: file://blog/blog/roles.py#imports

   from docutils import nodes

``kbd``
-------

.. code:: python
   :name: file://blog/blog/roles.py#kbd-role

   def kbd_role(role, rawtext, text, lineno, inliner, options=None, content=None):
       return [nodes.inline(rawtext, text, classes=['kbd'])], []
