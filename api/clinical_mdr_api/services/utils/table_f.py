import os
from collections import defaultdict
from collections.abc import Iterable, Mapping
from typing import Annotated, Any, cast

import yattag
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches
from openpyxl import Workbook, load_workbook
from openpyxl.styles import NamedStyle
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.worksheet.worksheet import Worksheet
from pydantic import BaseModel, ConfigDict, Field, PrivateAttr

from clinical_mdr_api.domains.study_selections.study_selection_base import SoAItemType
from clinical_mdr_api.services.utils.docx_builder import DocxBuilder
from common.telemetry import trace_calls

CHAR_WIDTHS = {
    "i": 0.5,
    "l": 0.5,
    "t": 0.6,
    "r": 0.6,
    " ": 0.5,
    "w": 1.5,
    "m": 1.5,
    "f": 0.7,
    "j": 0.7,
    "k": 0.7,
    "a": 1.0,
    "b": 1.0,
    "c": 1.0,
    "d": 1.0,
    "e": 1.0,
    "g": 1.0,
    "h": 1.0,
    "n": 1.0,
    "o": 1.0,
    "p": 1.0,
    "q": 1.0,
    "s": 1.0,
    "u": 1.0,
    "v": 1.0,
    "x": 1.0,
    "y": 1.0,
    "z": 1.0,
    "A": 1.2,
    "B": 1.2,
    "C": 1.2,
    "D": 1.2,
    "E": 1.2,
    "F": 1.2,
    "G": 1.2,
    "H": 1.2,
    "I": 0.6,
    "J": 1.2,
    "K": 1.2,
    "L": 1.2,
    "M": 1.5,
    "N": 1.2,
    "O": 1.2,
    "P": 1.2,
    "Q": 1.2,
    "R": 1.2,
    "S": 1.2,
    "T": 1.2,
    "U": 1.2,
    "V": 1.2,
    "W": 1.5,
    "X": 1.2,
    "Y": 1.2,
    "Z": 1.2,
    "0": 1.0,
    "1": 0.8,
    "2": 1.0,
    "3": 1.0,
    "4": 1.0,
    "5": 1.0,
    "6": 1.0,
    "7": 1.0,
    "8": 1.0,
    "9": 1.0,
    ".": 0.5,
    ",": 0.5,
    ";": 0.5,
    ":": 0.5,
    "!": 0.5,
    "?": 0.5,
    "-": 0.5,
    "_": 0.5,
    "(": 0.6,
    ")": 0.6,
    "[": 0.6,
    "]": 0.6,
    "{": 0.6,
    "}": 0.6,
    "/": 0.6,
    "\\": 0.6,
    "|": 0.4,
    "'": 0.3,
    '"': 0.4,
}


class Ref(BaseModel):
    type: Annotated[str | None, Field(description="Referenced item type")]
    uid: Annotated[str, Field(description="Referenced item uid")]
    model_config = ConfigDict(frozen=True)

    def __init__(self, type_=None, uid=None, **kwargs):
        if type_ is not None:
            kwargs["type"] = type_
        if uid is not None:
            kwargs["uid"] = uid
        super().__init__(**kwargs)


class TableCell(BaseModel):
    text: Annotated[str, Field(description="Text contents of cell")] = ""
    span: Annotated[
        int, Field(description="Horizontal spanning of cell, 1 by default")
    ] = 1
    style: Annotated[
        str | None,
        Field(
            description="Associated style to cell", json_schema_extra={"nullable": True}
        ),
    ] = None
    refs: Annotated[
        list[Ref] | None,
        Field(description="Reference to item", json_schema_extra={"nullable": True}),
    ] = None
    footnotes: Annotated[
        list[str] | None,
        Field(description="Referenced footnotes", json_schema_extra={"nullable": True}),
    ] = None
    vertical: Annotated[
        bool | None,
        Field(description="Text text direction", json_schema_extra={"nullable": True}),
    ] = None
    propagated: Annotated[
        bool | None,
        Field(
            description="References of the cell were propagated from hidden rows",
            json_schema_extra={"nullable": True},
        ),
    ] = None

    def __init__(self, text=None, **kwargs):
        if text is not None:
            kwargs["text"] = text
        super().__init__(**kwargs)


class TableRow(BaseModel):
    cells: list[TableCell] = Field(
        default_factory=list, description="Table cells in the row"
    )
    hide: Annotated[bool, Field(description="Hide row from display")] = False
    order: Annotated[
        int | None,
        Field(description="Order of a given row inside its parents"),
    ] = None
    level: Annotated[
        int | None,
        Field(description="Integer that represents SoAItem associated with given row"),
    ] = None
    merged: Annotated[
        bool | None,
        Field(
            description="Hidden row of a SoA group merged with others on top of the "
            "Protocol SoA, with nothing beneath it"
        ),
    ] = None
    # An activity group row of the rows merged across SoA groups on top of the Protocol SoA, a
    # top-level row whatever rows come before it. Not serialized, so the tables do not change.
    _merged_group: bool = PrivateAttr(default=False)

    @property
    def merged_group(self) -> bool:
        return self._merged_group

    @merged_group.setter
    def merged_group(self, value: bool) -> None:
        self._merged_group = value

    def __init__(self, cells=None, **kwargs):
        if cells is not None:
            kwargs["cells"] = cells
        super().__init__(**kwargs)


class SimpleFootnote(BaseModel):
    uid: Annotated[str, Field(description="StudySoAFootnote.uid")]
    text_html: Annotated[
        str,
        Field(
            description="HTML text of footnote", json_schema_extra={"format": "html"}
        ),
    ]
    text_plain: Annotated[str, Field(description="Plain text of footnote")]


class TableWithFootnotes(BaseModel):
    rows: list[TableRow] = Field(default_factory=list, description="List of table rows")
    footnotes: Annotated[
        dict[str, SimpleFootnote] | None,
        Field(
            description="Mapping of symbols and table footnotes",
            json_schema_extra={"nullable": True},
        ),
    ] = None
    num_header_rows: Annotated[int, Field(description="Number of header rows")] = 0
    num_header_cols: Annotated[int, Field(description="Number of header columns")] = 0
    title: Annotated[
        str | None,
        Field(
            description="Table title (when rendered to HTML)",
            json_schema_extra={"nullable": True},
        ),
    ] = None
    id: Annotated[
        str | None,
        Field(
            description="Table id (when rendered to HTML)",
            json_schema_extra={"nullable": True},
        ),
    ] = None


@trace_calls()
def table_to_docx(
    table: TableWithFootnotes,
    styles: Mapping[str, tuple[str, Any]] | None = None,
    template: str | None = None,
) -> DocxBuilder:
    return tables_to_docx(
        [table],
        styles,
        template,
    )


@trace_calls()
def tables_to_docx(
    tables: Iterable[TableWithFootnotes],
    styles: Mapping[str, tuple[str, Any]] | None = None,
    template: str | None = None,
) -> DocxBuilder:

    def add_table(table: TableWithFootnotes):
        # assume horizontal table dimension from number of cells in first row
        num_cols = sum(c.span for c in table.rows[0].cells)

        # adds a table to the document
        x_table = docx.create_table(
            num_rows=sum(1 for row in table.rows if not row.hide),
            num_columns=num_cols,
        )

        # set width of first column
        x_table.columns[0].width = Inches(4)

        # cache porperty for performance issues, see github.com/python-openxml/python-docx/issues/174
        x_cells = x_table._cells
        x_rows = x_table.rows

        for r, t_row in enumerate(row for row in table.rows if not row.hide):
            num_merge, merge_to = 0, None

            # set header row to repeat on each page
            if r < table.num_header_rows:
                docx.repeat_table_header(x_rows[r])

            for c, t_cell in enumerate(t_row.cells):
                x_cell = x_cells[r * num_cols + c]

                # merge with previous spanning cell
                if num_merge:
                    merge_to.merge(x_cell)
                    num_merge -= 1
                    continue

                # skip invisible cells (should not get here if spans are coherent)
                if t_cell.span < 1:
                    continue

                # when cell span > 1 merge the following N cells into this one
                num_merge = t_cell.span - 1
                merge_to = x_cell

                # all docx cells host one or more paragraph for contents
                x_para = x_cell.paragraphs[0]

                # set cell text in the paragraph
                if t_cell.text:
                    x_para.text = t_cell.text

                # resolve style name and apply to paragraph
                style_name = (
                    styles.get(t_cell.style or "", [None])[0] if styles else None
                )
                if style_name:
                    x_para.style = style_name

                # center non-header columns
                if c >= table.num_header_cols:
                    x_para.alignment = WD_ALIGN_PARAGRAPH.CENTER

                # set vertical text direction
                if t_cell.vertical:
                    docx.set_vertical_cell_direction(x_cell, "btLr")

                # add footnote symbols to a run within the paragraph
                if t_cell.footnotes:
                    run = x_para.add_run("\u00a0".join(t_cell.footnotes))
                    run.font.bold = True
                    run.font.superscript = True

        # add footnotes
        if table.footnotes:
            style_name = styles.get("footnote", [None])[0] if styles else None

            for symbol, footnote in table.footnotes.items():
                # each footnote is a new paragraph at the end of the document
                x_para = docx.document.add_paragraph(style=style_name)

                # footnote symbols into a run (like <span>) with superscript
                run = x_para.add_run(symbol)
                run.font.bold = True
                run.font.superscript = True

                # footnote text with glue and spacing into a distinct run
                x_para.add_run(footnote.text_plain)

    # parses an empty template DOCX file into a helper class
    docx = DocxBuilder(
        styles=styles, landscape=True, margins=[0.5, 0.5, 0.5, 0.5], template=template
    )

    for i, table in enumerate(tables):
        if i:
            # add a page break between tables
            docx.add_page_break()

        add_table(table)

    return docx


@trace_calls
def table_to_html(table: TableWithFootnotes, css_style: str | None = None) -> str:
    """Renders a single TableWithFootnotes into an HTML document with a single table"""
    return tables_to_html([table], css_style)


@trace_calls
def tables_to_html(
    tables: Iterable[TableWithFootnotes],
    css_style: str | None = None,
    include_uids: bool = False,
    include_hidden_rows: bool = False,
) -> str:
    """Renders a list of TableWithFootnotes into an HTML document with multiple tables

    Renders TableWithFootnotes into an HTML document with a TABLE and footnotes into a DL (if they exist).
    Optional CSS text can be provided in `css_style` added as <style> tag.

    :param tables: Tables to be rendered into HTML, including rows, cells, headers, and footnotes.
    :type tables: Iterable, TableWithFootnotes
    :param css_style: CSS text to be added as <style type="text/css"> tag in the HTML head.
    :type css_style: str
    :param include_uids: Adds the uids of the cells, and the level of the body rows, as attributes.
    :param include_hidden_rows: Renders the hidden body rows with the `soa-row-hidden` class.
    :return: The rendered HTML document as a string.
    :rtype: str
    """

    def render_table():
        attrs = {"id": table.id} if table.id else {}
        with tag("table", **attrs):
            with tag("thead"):
                for row in table.rows[: table.num_header_rows]:
                    if row.hide:
                        continue

                    with tag("tr"):
                        for cell in row.cells:
                            if cell.span == 0:
                                continue

                            with tag("th", **_cell_to_attrs(cell, include_uids)):
                                render_cell_contents(cell)

            with tag("tbody"):
                for row in table.rows[table.num_header_rows :]:
                    if row.hide and not include_hidden_rows:
                        continue

                    row_attrs: dict[str, Any] = {}
                    if include_uids and row.level is not None:
                        row_attrs["object-level"] = row.level
                    if include_uids and (row.merged or row.merged_group):
                        row_attrs["soa-merged"] = "heading" if row.merged else "group"
                    if row.hide:
                        row_attrs["klass"] = "soa-row-hidden"

                    with tag("tr", **row_attrs):
                        for i, cell in enumerate(row.cells):
                            if cell.span == 0:
                                continue

                            with tag(
                                ("th" if i < table.num_header_cols else "td"),
                                **_cell_to_attrs(cell, include_uids),
                            ):
                                render_cell_contents(cell)

    def render_cell_contents(cell: TableCell):
        for j, txt in enumerate(cell.text.split("\n")):
            if j:
                doc.asis("<br/>")
            text(txt)

        add_footnote_symbols(
            cell.footnotes,
            **_footnote_symbols_to_attrs(cell.footnotes, table.footnotes, include_uids),
        )

    def add_footnote_symbols(symbols, **attrs):
        if not symbols:
            return
        with tag("sup", **attrs), tag("b"):
            for i, symbol in enumerate(symbols):
                if i:
                    doc.asis("&nbsp;")
                text(symbol)

    doc, tag, text, line = yattag.Doc().ttl()
    doc.asis("<!DOCTYPE html>")

    with tag("html", lang="en"):
        with tag("head"):
            if (table := next(iter(tables), None)) and table.title:
                line("title", table.title)
            if css_style:
                with tag("style", type="text/css"):
                    text(css_style)

        with tag("body"):
            for table in tables:
                render_table()

                if table.footnotes:
                    for symbol, footnote in table.footnotes.items():
                        with tag(
                            "p",
                            klass="footnote",
                            **_footnote_to_attrs(footnote, include_uids),
                        ):
                            add_footnote_symbols([symbol])
                            text(footnote.text_plain)

    return yattag.indent(doc.getvalue())


def _cell_to_attrs(cell, include_uids: bool = False):
    attrs = {}

    if cell.style:
        attrs["klass"] = cell.style

    if cell.span > 1:
        attrs["colspan"] = cell.span

    if include_uids and cell.refs:
        # add data attributes for each reference in the cell
        attrs.update(_object_attrs((ref.type, ref.uid) for ref in cell.refs))

        # footnotes of propagated cells are distinguished from those of the referenced items' own cells
        if cell.propagated:
            attrs["object-propagated"] = "true"

    return attrs


def _footnote_to_attrs(
    footnote: SimpleFootnote, include_uids: bool = False
) -> dict[str, str]:
    """Renders the reference to the StudySoAFootnote of a footnote text as data attributes"""
    if not include_uids:
        return {}

    return _object_attrs([(SoAItemType.STUDY_SOA_FOOTNOTE.value, footnote.uid)])


def _footnote_symbols_to_attrs(
    symbols: Iterable[str] | None,
    footnotes: Mapping[str, SimpleFootnote] | None,
    include_uids: bool = False,
) -> dict[str, str]:
    """Renders references to the StudySoAFootnotes the symbols stand for as data attributes

    Symbols are looked up in the footnotes mapping of the table the cell belongs to,
    symbols without a matching footnote are skipped.
    """
    if not (include_uids and symbols and footnotes):
        return {}

    return _object_attrs(
        (SoAItemType.STUDY_SOA_FOOTNOTE.value, footnotes[symbol].uid)
        for symbol in symbols
        if symbol in footnotes
    )


def _object_attrs(refs: Iterable[tuple[str | None, str]]) -> dict[str, str]:
    """Renders referenced item types and uids as data attributes, numbered when multiple"""
    attrs: dict[str, str] = {}
    refs = list(refs)

    for i, (type_, uid) in enumerate(refs):
        suffix = f"-{i}" if len(refs) > 1 else ""
        if type_:
            attrs[f"object-type{suffix}"] = type_
        attrs[f"object-uid{suffix}"] = uid

    return attrs


@trace_calls
def table_to_xlsx(
    table: TableWithFootnotes,
    styles: Mapping[str, str] | None = None,
    template: str | None = None,
    hide_rows_without_checkmarks: bool = False,
) -> Workbook:
    if template:
        template = os.path.join(os.path.dirname(__file__), template)
        workbook = load_workbook(template)

    else:
        workbook = Workbook()

    worksheet = cast(Worksheet, workbook.active)

    if table.title:
        worksheet.title = table.title

    visible_rows = [
        row for row in table.rows if not (hide_rows_without_checkmarks and row.hide)
    ]

    column_widths = defaultdict(list)
    for r, row in enumerate(visible_rows, start=1):
        worksheet.append([cell.text for cell in row.cells])

        for c, cell in enumerate(row.cells, start=1):
            if cell.span > 1:
                worksheet.merge_cells(
                    start_row=r,
                    start_column=c,
                    end_row=r,
                    end_column=(c + cell.span - 1),
                )

            if cell.span == 1:
                # take into account for column width calculations
                column_widths[c].append(estimate_string_length(cell.text))

    # calculate and set column widths
    for c, widths in column_widths.items():
        worksheet.column_dimensions[get_column_letter(c)].width = max(
            2, round(max(widths) * 1.05 + 1)
        )

    # apply named styles on cells
    if styles:
        for style_name in styles.values():
            if style_name not in workbook.named_styles:
                workbook.add_named_style(NamedStyle(style_name))

        for r, sheet_row in enumerate(worksheet.iter_rows()):
            for c, rowcell in enumerate(sheet_row):
                if (
                    c < len(visible_rows[r].cells)
                    and visible_rows[r].cells[c].style in styles
                ):
                    style_index = visible_rows[r].cells[c].style
                    if style_index is not None:
                        rowcell.style = styles[style_index]

    # define table
    tab = Table(
        displayName="Table1",
        ref=f"A1:{get_column_letter(len(visible_rows[-1].cells))}{len(visible_rows)}",
    )
    tab.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2")

    # freeze header rows and columns
    worksheet.freeze_panes = (
        f"{get_column_letter(table.num_header_cols+1)}{table.num_header_rows+1}"
    )

    return workbook


def estimate_string_length(string: str) -> float:
    return sum(CHAR_WIDTHS.get(c, 1) for c in string)
