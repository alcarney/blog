:title: Customising Page Layout
:date: 2026-12-30
:tags: docutils, html
:identifier: 20261230T125439
:signature: 13=1

Customising the Page Layout
===========================

Moving away from Sphinx means that we need to provide our own extras like sidebars and footers.


.. code:: python
   :name: file://blog/blog/html.py#imports

   import contextlib
   import functools
   import textwrap
   from urllib.parse import urlsplit

   import docutils
   from docutils import nodes
   from docutils.transforms import Transform
   from docutils.writers import DoctreeTranslator
   from docutils.writers.html5_polyglot import HTMLTranslator, Writer

We can use a transform to automatically add document nodes for standard site elements

.. code:: python
   :name: file://blog/blog/html.py#std-layout-transform

   class StandardLayoutTransform(Transform):
       default_priority = 900

       def apply(self):
           self.document += nodes.header("", classes=["site"])
           self.document += nodes.footer("", classes=["site"])

           # Move the docinfo node to the sidebar.
           docinfo = self.get_docinfo()

           self.document += nodes.sidebar("", docinfo, ids=["left-sidebar"])
           self.document += nodes.sidebar("", ids=["right-sidebar"])

       def get_docinfo(self) -> nodes.docinfo:
           docinfo = next(self.document.findall(condition=nodes.docinfo))
           docinfo.parent.children.remove(docinfo)

           for field in docinfo:
               if not isinstance(field, nodes.field):
                   continue

               field_name = field[0].astext()
               if field_name == 'title':
                   docinfo.remove(field)
                   self.document['title'] = field[1].astext()

           return docinfo


Partly because I'm a control freak and partly because I want to handle things slightly differently, I'm writing a custom html translator rather than customise one of the existing translators in docutils.

.. code:: python
   :name: file://blog/blog/html.py#html-translator

   class BlogHtmlTranslator(DoctreeTranslator):

       def __init__(self, document):
           super().__init__(document)
           self.head: list[str] = []
           self.header: list[str] = []
           self.main: list[str] = []
           self.left_sidebar: list[str] = []
           self.right_sidebar: list[str] = []
           self.footer: list[str] = []

           # Tracks the current region we are writing into.
           self.current: list[str] | None = None

           self.section_level = 0

       # Borrow some helpers from the builtin translators
       attval = HTMLTranslator.attval
       encode = HTMLTranslator.encode
       in_mailto = False
       open_tag = HTMLTranslator.starttag
       special_characters = HTMLTranslator.special_characters

       def visit_document(self, node: nodes.document):
           self.head.extend([
               f'<meta charset="{node.settings.output_encoding}" />',
               '<meta name="viewport" content="width=device-width, initial-scale=1.0" />',
               f'<meta name="generator" content="Docutils {docutils.__version__}: https://docutils.sourceforge.io/" />'
               f'<title>{node.get("title", "") + " |"} alcarney.me</title>',
               '<link rel="stylesheet" href="/static/css/styles.css" type="text/css" />',
            ])
           self.main.append("<main>")
           self.main.append(self.open_tag(node, "article"))
           self.current = self.main

       def depart_document(self, node: nodes.document):
           self.main.append("</article></main>")

       def visit_section(self, node: nodes.section):
           self.section_level += 1
           self.current.append(self.open_tag(node, "section"))

       def depart_section(self, node: nodes.section):
           self.section_level -= 1
           self.current.append("</section>")

       def visit_header(self, node: nodes.header):
           self.header.append(self.open_tag(node, "header"))
           self.current = self.header

       def depart_header(self, node: nodes.header):
           self.header.append("</header>")
           self.current = self.main

       def visit_footer(self, node: nodes.footer):
           self.footer.append(self.open_tag(node, "footer"))
           self.current = self.footer

       def depart_footer(self, node: nodes.footer):
           self.footer.append("</footer>")
           self.current = self.main

       def visit_sidebar(self, node: nodes.sidebar):
           if 'left-sidebar' in node['ids']:
               self.current = self.left_sidebar
           else:
               self.current = self.right_sidebar

           self.current.append(self.open_tag(node, "aside"))

       def depart_sidebar(self, node: nodes.sidebar):
           self.current.append("</aside>")
           self.current = self.main

       def visit_docinfo(self, node: nodes.docinfo):
           self.current.append(self.open_tag(node, "dl"))

       def depart_docinfo(self, node: nodes.docinfo):
           self.current.append("</dl>")

       def visit_title(self, node: nodes.title):
           if isinstance(node.parent, nodes.Admonition):
               self.current.append(
                  self.open_tag(node, 'p', '', CLASS='admonition-title'))
           else:
               self.current.append(self.open_tag(node, f"h{self.section_level}"))

       def depart_title(self, node: nodes.title):
           self.current.append(f"</h{self.section_level}>")

       def visit_field(self, node: nodes.field): ...
       def depart_field(self, node: nodes.field): ...

       def visit_field_name(self, node: nodes.field_name):
           self.current.append(self.open_tag(node, "dt"))

       def depart_field_name(self, node: nodes.field_name):
           self.current.append("</dt>")

       def visit_field_body(self, node: nodes.field_body):
           self.current.append(self.open_tag(node, "dd"))

       def depart_field_body(self, node: nodes.field_body):
           self.current.append("</dd>")

       visit_definition_list = visit_docinfo
       visit_definition_list_item = visit_field
       visit_term = visit_field_name
       visit_definition = visit_field_body

       depart_definition_list = depart_docinfo
       depart_definition_list_item = depart_field
       depart_term = depart_field_name
       depart_definition = depart_field_body

       def visit_date(self, node: nodes.date):
           self.current.append("<dt>created</dt><dd>")

       def depart_date(self, node: nodes.date):
           self.current.append("</dd>")

       def visit_admonition(self, node: nodes.admonition):
           self.current.append(self.open_tag(node, "aside", classes=['admonition']))

       def depart_admonition(self, node: nodes.admonition):
           self.current.append("</aside>")

       def visit_block_quote(self, node: nodes.block_quote) -> None:
           self.current.append(self.open_tag(node, 'blockquote'))

       def depart_block_quote(self, node:nodes.block_quote) -> None:
           self.current.append('</blockquote>')

       def visit_literal_block(self, node: nodes.literal_block):
           self.current.append("<figure>")
           for name in node.attributes.get('names', []):
               if (uri := urlsplit(name)).scheme != "":
                   # TODO: Something prettier.
                   self.current.append(f"<figcaption>{self.encode(name)}</figcaption>")

           self.current.append(self.open_tag(node, "pre", CLASS='code-block'))

       def depart_literal_block(self, node: nodes.literal_block):
           self.current.append("</pre></figure>")

       def visit_bullet_list(self, node: nodes.bullet_list):
           self.current.append(self.open_tag(node, "ul"))

       def depart_bullet_list(self, node: nodes.bullet_list):
           self.current.append("</ul>")

       def visit_list_item(self, node: nodes.list_item):
           self.current.append(self.open_tag(node, "li"))

       def depart_list_item(self, node: nodes.list_item):
           self.current.append("</li>")

       def visit_table(self, node: nodes.table):
           self.current.append(self.open_tag(node, "table"))

       def depart_table(self, node: nodes.table):
           self.current.append("</table>")

       def visit_tgroup(self, nodes: nodes.tgroup): ...
       def depart_tgroup(self, nodes: nodes.tgroup): ...

       def visit_colspec(self, nodes: nodes.colspec): ...
       def depart_colspec(self, nodes: nodes.colspec): ...

       def visit_tbody(self, node: nodes.tbody):
           self.current.append(self.open_tag(node, "tbody"))

       def depart_tbody(self, node: nodes.tbody):
           self.current.append("</tbody>")

       def visit_thead(self, node: nodes.thead):
           self.current.append(self.open_tag(node, "thead"))

       def depart_thead(self, node: nodes.thead):
           self.current.append("</thead>")

       def visit_row(self, node: nodes.row):
           self.current.append(self.open_tag(node, "tr"))

       def depart_row(self, node: nodes.row):
           self.current.append("</tr>")

       def visit_entry(self, node: nodes.entry):
           self.current.append(self.open_tag(node, "td"))

       def depart_entry(self, node: nodes.entry):
           self.current.append("</td>")

       def visit_container(self, node: nodes.container):
           self.current.append(self.open_tag(node, "div", suffix=''))

       def depart_container(self, node: nodes.container):
           self.current.append("</div>")

       def visit_raw(self, node: nodes.raw):
           if "html" in node.get('format', '').split():
               self.current.append(node.astext())
           raise nodes.SkipNode

       def depart_raw(self, node: nodes.raw): ...

       def visit_paragraph(self, node: nodes.paragraph):
           self.current.append(self.open_tag(node, "p"))

       def depart_paragraph(self, node: nodes.paragraph):
           self.current.append("</p>")

       def visit_literal(self, node: nodes.literal):
           self.current.append(self.open_tag(node, "code", suffix='', CLASS="literal"))
           self.current.append("<span class=\"pre\">")

       def depart_literal(self, node: nodes.literal):
           self.current.append("</span></code>")

       def visit_reference(self, node: nodes.reference):
           attrs = {}
           if 'refuri' in node:
              attrs['href'] = node['refuri']
           elif 'refid' in node:
              attrs['href'] = f"#{node['refid']}"
           else:
              self.document.reporter.warning(f"unknown reference type: {node.attributes}")

           self.current.append(self.open_tag(node, "a", **attrs))

       def depart_reference(self, node: nodes.reference):
           self.current.append("</a>")

       def visit_target(self, node: nodes.target):
           # TODO: How to handle these?
           pass

       def depart_target(self, node: nodes.target): ...

       def visit_emphasis(self, node: nodes.emphasis):
           self.current.append(self.open_tag(node, "em", suffix=''))

       def depart_emphasis(self, node: nodes.emphasis):
           self.current.append("</em>")

       def visit_strong(self, node: nodes.strong):
           self.current.append(self.open_tag(node, "strong", suffix=''))

       def depart_strong(self, node: nodes.strong):
           self.current.append("</strong>")

       def visit_superscript(self, node: nodes.superscript):
           self.current.append(self.open_tag(node, "sup", suffix=''))

       def depart_superscript(self, node: nodes.superscript):
           self.current.append("</sup>")

       def visit_inline(self, node: nodes.inline):
           tag = "span"
           if 'kbd' in node['classes']:
               tag = 'kbd'

           self.current.append(self.open_tag(node, tag, suffix=''))

       def depart_inline(self, node: nodes.inline):
           tag = "span"
           if 'kbd' in node['classes']:
               tag = 'kbd'

           self.current.append(f"</{tag}>")

       def visit_Text(self, node: nodes.Text):
           self.current.append(self.encode(node.astext()))

       def depart_Text(self, node: nodes.Text): ...

       _skipped_nodes = (nodes.system_message, nodes.problematic)

       def unknown_visit(self, node: nodes.Node):
           if not isinstance(node, self._skipped_nodes):
               self.document.reporter.warning(
                   f"unknown node type: {node.__class__.__name__}", base_node=node
               )

       def unknown_departure(self, node: nodes.Node): ...



Bringing it all together is the writer.

.. code:: python
   :name: file://blog/blog/html.py#html-writer

   class BlogHtmlWriter(Writer):

       settings_default_overrides = {
           'embed_stylesheet': False,
           'section_self_link': True,
       }

       # Need to align with fields on self.translator_class
       visitor_attributes = (
           "head",
           "header",
           "left_sidebar", "main", "right_sidebar",
           "footer",
       )

       def __init__(self):
           super().__init__()
           self.translator_class = BlogHtmlTranslator

       def get_transforms(self):
           return super().get_transforms() + [StandardLayoutTransform]

       def translate(self):
           super().translate()

       def apply_template(self):
           template = textwrap.dedent("""\
           <!DOCTYPE html>
           <html>
           <head>
           %(head)s
           </head>
           <body><div class="grid">
            %(header)s
            %(main)s
            %(left_sidebar)s
            %(right_sidebar)s
            %(footer)s
            </div></body></html>
           """)
           return template % self.interpolation_dict()
