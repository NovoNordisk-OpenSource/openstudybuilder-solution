import importlib
import io
import pkgutil
import sys
import threading
from concurrent.futures import ThreadPoolExecutor

import docx
import docx.opc.oxml as opc_oxml
import docx.oxml.parser as oxml_parser
from bs4 import BeautifulSoup
from docx import Document
from docx.oxml.text.paragraph import CT_P
from lxml import etree

from clinical_mdr_api.services.utils import docx_builder
from clinical_mdr_api.services.utils.docx_thread_parser import (
    ORIGINALS,
    OxmlElement,
    install_thread_local_docx_parsers,
    opc_parse_xml,
    opc_thread_parser,
    oxml_thread_parser,
    parse_xml,
)

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
# the parsers python-docx 1.2 creates at module level; all others would be new
KNOWN_SHARED_PARSERS = {"docx.oxml.parser.oxml_parser", "docx.opc.oxml.oxml_parser"}


def import_all_docx_modules() -> None:
    for module_info in pkgutil.walk_packages(docx.__path__, prefix="docx."):
        importlib.import_module(module_info.name)


def parsers_in_new_thread() -> tuple[etree.XMLParser, etree.XMLParser]:
    with ThreadPoolExecutor(1) as executor:
        return executor.submit(
            lambda: (oxml_thread_parser(), opc_thread_parser())
        ).result()


def test_each_thread_gets_its_own_parsers():
    first = parsers_in_new_thread()
    second = parsers_in_new_thread()

    assert first[0] is not second[0]
    assert first[1] is not second[1]
    assert oxml_thread_parser() is oxml_thread_parser()
    assert opc_thread_parser() is opc_thread_parser()
    assert oxml_thread_parser() is not oxml_parser.oxml_parser
    assert opc_thread_parser() is not opc_oxml.oxml_parser


def test_no_module_still_uses_the_shared_python_docx_parsers():
    # submodules imported after the install pick up the patched source functions
    import_all_docx_modules()
    install_thread_local_docx_parsers()
    originals = {id(function) for function in ORIGINALS.values()}

    leftovers = [
        f"{module_name}.{attr}"
        for module_name, module in list(sys.modules.items())
        for attr, value in list(getattr(module, "__dict__", {}).items())
        if id(value) in originals
    ]

    assert leftovers == []
    assert oxml_parser.parse_xml is parse_xml
    assert oxml_parser.OxmlElement is OxmlElement
    assert opc_oxml.parse_xml is opc_parse_xml
    assert docx_builder.OxmlElement is OxmlElement


def test_python_docx_has_no_other_module_level_parsers():
    import_all_docx_modules()

    parsers = {
        f"{module_name}.{attr}"
        for module_name, module in list(sys.modules.items())
        if module_name == "docx" or module_name.startswith("docx.")
        for attr, value in list(vars(module).items())
        if isinstance(value, etree.XMLParser)
    }

    assert parsers == KNOWN_SHARED_PARSERS


def test_replacements_produce_python_docx_element_classes():
    parsed = parse_xml(f'<w:p xmlns:w="{W_NS}"/>')
    created = OxmlElement("w:p")

    assert isinstance(parsed, CT_P)
    assert isinstance(created, CT_P)


def build_and_reload_document(seed: int) -> int:
    document = Document()
    table = document.add_table(rows=10, cols=5)
    for row in table.rows:
        for cell in row.cells:
            cell.text = f"cell {seed}"
    stream = io.BytesIO()
    document.save(stream)
    stream.seek(0)
    reloaded = Document(stream)
    # another lxml user in the same thread, outside python-docx
    BeautifulSoup(f"<p><b>x{seed}</b><sup>1</sup></p>", "lxml").get_text()
    return len(reloaded.tables[0].rows)


def test_concurrent_builds_in_several_threads_succeed():
    barrier = threading.Barrier(4)

    def build(seed: int) -> list[int]:
        barrier.wait()
        return [build_and_reload_document(seed * 100 + i) for i in range(5)]

    with ThreadPoolExecutor(4) as executor:
        results = list(executor.map(build, range(4)))

    assert results == [[10] * 5] * 4
