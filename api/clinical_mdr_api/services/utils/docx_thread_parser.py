"""Per-thread lxml parsers for python-docx.

python-docx parses all XML through two module-level `XMLParser` objects
(`docx.oxml.parser.oxml_parser` and `docx.opc.oxml.oxml_parser`). lxml lets a thread that has
no string dictionary yet adopt the dictionary of the parser it first parses with. A parser
shared across threads carries the dictionary of the last thread that used it, so fresh worker
threads end up sharing one libxml2 dictionary. Every other lxml user in those threads
(BeautifulSoup "lxml", openpyxl, ...) then writes to it without a lock, which corrupts parses
(`XMLSyntaxError`) and can crash the process. Serializing DOCX builds with a lock does not
prevent this, because the other lxml users run outside it.

`install_thread_local_docx_parsers()` replaces the three python-docx functions that use those
parsers with versions that use a parser owned by the calling thread. Each thread then has its
own dictionary, so DOCX builds can run concurrently with each other and with other lxml users.
"""

import sys
import threading
from collections.abc import Callable
from typing import Any

import docx.opc.oxml as opc_oxml
import docx.oxml.parser as oxml_parser
from docx.oxml.ns import NamespacePrefixedTag
from lxml import etree

_local = threading.local()


def _new_parser(lookup: etree.ElementNamespaceClassLookup) -> etree.XMLParser:
    # same options as python-docx's module-level parsers
    parser = etree.XMLParser(remove_blank_text=True, resolve_entities=False)
    parser.set_element_class_lookup(lookup)
    return parser


def oxml_thread_parser() -> etree.XMLParser:
    parser = getattr(_local, "oxml", None)
    if parser is None:
        parser = _local.oxml = _new_parser(oxml_parser.element_class_lookup)
    return parser


def opc_thread_parser() -> etree.XMLParser:
    parser = getattr(_local, "opc", None)
    if parser is None:
        parser = _local.opc = _new_parser(opc_oxml.element_class_lookup)
    return parser


def parse_xml(xml: str | bytes) -> Any:
    """Replacement for `docx.oxml.parser.parse_xml`."""
    return etree.fromstring(xml, oxml_thread_parser())


def OxmlElement(  # pylint: disable=invalid-name
    nsptag_str: str,
    attrs: dict[str, str] | None = None,
    nsdecls: dict[str, str] | None = None,
) -> Any:
    """Replacement for `docx.oxml.parser.OxmlElement`."""
    nsptag = NamespacePrefixedTag(nsptag_str)
    if nsdecls is None:
        nsdecls = nsptag.nsmap
    return oxml_thread_parser().makeelement(
        nsptag.clark_name, attrib=attrs, nsmap=nsdecls
    )


def opc_parse_xml(text: str) -> etree._Element:
    """Replacement for `docx.opc.oxml.parse_xml`."""
    return etree.fromstring(text, opc_thread_parser())


# captured before anything is rebound, so every copy can be found by identity
ORIGINALS: dict[str, Callable[..., Any]] = {
    "parse_xml": oxml_parser.parse_xml,
    "OxmlElement": oxml_parser.OxmlElement,
    "opc_parse_xml": opc_oxml.parse_xml,
}
_REPLACEMENTS: dict[int, Callable[..., Any]] = {
    id(ORIGINALS["parse_xml"]): parse_xml,
    id(ORIGINALS["OxmlElement"]): OxmlElement,
    id(ORIGINALS["opc_parse_xml"]): opc_parse_xml,
}


def install_thread_local_docx_parsers() -> None:
    """Rebind every reference to the python-docx parse functions in loaded modules.

    `from docx.oxml.parser import parse_xml` copies the function into the importing module,
    so patching `docx.oxml.parser` alone is not enough. Modules imported later pick up the
    replacements from the patched source modules. Idempotent.
    """
    for module in list(sys.modules.values()):
        namespace = getattr(module, "__dict__", None)
        if namespace is None:
            continue
        for name in ("parse_xml", "OxmlElement"):
            replacement = _REPLACEMENTS.get(id(namespace.get(name)))
            if replacement is not None:
                namespace[name] = replacement
