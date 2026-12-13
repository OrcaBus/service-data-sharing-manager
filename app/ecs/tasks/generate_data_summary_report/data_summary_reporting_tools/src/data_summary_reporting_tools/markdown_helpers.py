# Imports
from datetime import datetime
import html
import json
from os import environ
from pathlib import Path
from textwrap import dedent
from typing import Optional, List, Union, Dict
import humanfriendly
import pandas as pd
import snakemd
from datetime import timezone
from snakemd import Document
from tempfile import NamedTemporaryFile
from pandera.typing import DataFrame

from .dataframe_makers import (
    get_library_df, get_metadata_summary_df,
    get_files_df, get_fastq_df,
    get_analyses_df, get_fastq_summary_df
)
from .dataframe_summary_makers import (
    get_analyses_summary_df, get_secondary_files_summary_df
)
from .globals import SECTION_LEVEL
from .models import FastqSummaryModel, SecondaryFileSummaryModel, AnalysisSummaryModel, MetadataSummaryModel

TABLE_COUNT = 0


def convert_underscored_list(string: str) -> str:
    return string.replace("__", " | ")


def write_rmarkdown_top_level_header(
        doc: Document,
        fastq_size_bytes: int = 0,
        bam_size_bytes: int = 0,
        secondary_size_bytes: int = 0
):
    """
    We have a specific syntax needed to write the document header, this includes the rlibrary setup.

    We don't
    :return:
    """
    doc.add_raw(dedent(
        """
        ---
        pagetitle: "__PACKAGING_SUMMARY_TITLE__"
        toctitle: Contents
        output:
          html_document:
            toc: true
            toc_depth: 3
            toc_float: false
        ---

        ```{r setup, include=FALSE}
        knitr::opts_chunk$set(echo = FALSE, warning = FALSE)

        # Library imports
        suppressMessages(library(tidyverse))
        library(DT)
        ```
        <style>
        /* Report header card: package name, id, total size and date */
        .report-header {
          margin: 10px 0 25px 0; padding: 22px 26px;
          border: 1px solid #e3e8ee; border-radius: 6px;
          background: #fff;
        }
        .report-header h1.report-title { margin: 0 0 16px 0; font-size: 30px; font-weight: 600; color: #1f2d3d; }
        /* Two columns: package id + date on the left, total size + breakdown on the right */
        .report-header .report-meta { display: flex; flex-wrap: wrap; row-gap: 16px; }
        .report-header .meta-col { display: flex; flex-direction: column; gap: 14px; padding-right: 40px; }
        .report-header .meta-col + .meta-col { padding-left: 40px; border-left: 1px solid #e3e8ee; }
        .report-header .meta-item { display: flex; align-items: center; gap: 10px; }
        .report-header .meta-item-top { align-items: flex-start; }
        .report-header .meta-item-top .glyphicon { margin-top: 4px; }
        .report-header .meta-item .glyphicon { font-size: 18px; color: #337ab7; }
        .report-header .meta-label { font-size: 11px; text-transform: uppercase; letter-spacing: 1px; color: #6c7a89; }
        .report-header .meta-value { font-size: 15px; font-weight: 600; color: #1f2d3d; }
        .report-header .meta-value.mono { font-family: Menlo, Consolas, monospace; font-weight: 500; }
        .report-header .size-breakdown {
          display: grid; grid-template-columns: auto auto; column-gap: 16px;
          font-size: 12px; color: #6c7a89; margin-top: 8px;
        }
        .report-header .size-breakdown span:nth-child(even) { text-align: right; }
        /* Classic tabs for split tables: grey inactive tabs, active tab joined to a bordered panel */
        .nav-tabs { margin-top: 10px; }
        .nav-tabs > li > a { background: #f5f5f5; color: #555; border: 1px solid #ddd; margin-right: 4px; }
        .nav-tabs > li > a:hover { background: #eee; color: #333; }
        /* No dotted focus box when a tab is clicked, keep it for keyboard navigation */
        .nav-tabs > li > a:focus:not(:focus-visible) { outline: none; }
        .nav-tabs > li.active > a, .nav-tabs > li.active > a:hover, .nav-tabs > li.active > a:focus {
          background: #fff; color: #1f2d3d; font-weight: 600; border-bottom-color: transparent;
        }
        .tab-content { border: 1px solid #ddd; border-top: none; border-radius: 0 0 4px 4px; padding: 12px 15px; }
        /* Collapsible blocks below section headers (filters table, ORA decompression) */
        .report-dropdown { margin: 6px 0 20px 0; }
        .report-dropdown summary { cursor: pointer; color: #337ab7; font-weight: 600; font-size: 13px; }
        .report-dropdown summary:hover { text-decoration: underline; }
        .filters-table { width: auto; margin: 8px 0 0 0; font-size: 13px; }
        /* Horizontal navigation fixed to the top, built from the table of contents */
        #TOC {
          position: fixed; top: 0; left: 0; z-index: 1000;
          width: 100%; max-width: none; margin: 0; padding: 0;
          background: #fff; border-bottom: 1px solid #ddd;
          box-shadow: 0 2px 6px rgba(0,0,0,0.08);
        }
        /* Bottom space lets the last section scroll to the top when selected in the bar */
        body { padding-top: 50px; padding-bottom: 40vh; }
        /* Use most of the window width so tables have room (rmarkdown default is 940px) */
        .main-container { max-width: 1400px; }
        /* Keep section headings visible below the fixed bar when jumping to them */
        .section { scroll-margin-top: 60px; }
        #TOC > ul { display: flex; flex-wrap: wrap; margin: 0; padding: 0; list-style: none; }
        #TOC > ul > li { margin: 0; }
        #TOC ul ul { display: none; }
        #TOC a { display: block; padding: 8px 16px; color: #337ab7; text-decoration: none; border-radius: 0; }
        #TOC a:hover { background: #eee; }
        #TOC a.toc-active { background: #337ab7; color: #fff; }
        </style>
        <script>
        // Highlight the TOC entry of the section currently in view
        document.addEventListener('DOMContentLoaded', function () {
          var links = Array.from(document.querySelectorAll('#TOC > ul > li > a'));
          var targets = links.map(function (a) { return document.getElementById(a.getAttribute('href').slice(1)); });
          function update() {
            var current = 0;
            targets.forEach(function (t, i) { if (t && t.getBoundingClientRect().top <= 80) current = i; });
            links.forEach(function (a, i) { a.classList.toggle('toc-active', i === current); });
          }
          window.addEventListener('scroll', update, { passive: true });
          update();
        });
        </script>

        <div class="report-header">
        <h1 class="report-title">__PACKAGING_SUMMARY_TITLE__</h1>
        <div class="report-meta">
        <div class="meta-col">
        <div class="meta-item"><span class="glyphicon glyphicon-tag"></span><div><div class="meta-label">Package ID</div><div class="meta-value mono">__PACKAGE_ID__</div></div></div>
        <div class="meta-item"><span class="glyphicon glyphicon-calendar"></span><div><div class="meta-label">Generated</div><div class="meta-value">__PACKAGING_DATE__</div></div></div>
        </div>
        <div class="meta-col">
        <div class="meta-item meta-item-top"><span class="glyphicon glyphicon-hdd"></span><div><div class="meta-label">Total size</div><div class="meta-value">__TOTAL_PACKAGE_SIZE__</div>__SIZE_BREAKDOWN__</div></div>
        </div>
        </div>
        </div>

        """
    ).replace(
        "__PACKAGING_SUMMARY_TITLE__", escape_html_for_markdown(environ['PACKAGE_NAME'])
    ).replace(
        "__PACKAGING_DATE__", datetime.now(timezone.utc).strftime("%Y-%m-%d")
    ).replace(
        "__PACKAGE_ID__", html.escape(environ['JOB_ID'])
    ).replace(
        "__TOTAL_PACKAGE_SIZE__", humanfriendly.format_size(int(fastq_size_bytes) + int(secondary_size_bytes))
    ).replace(
        "__SIZE_BREAKDOWN__", get_size_breakdown_text(fastq_size_bytes, bam_size_bytes, secondary_size_bytes)
    ))


def get_size_breakdown_text(fastq_size_bytes: int, bam_size_bytes: int, secondary_size_bytes: int) -> str:
    """
    Breakdown shown below the total package size, one row per component with the sizes right-aligned:
        FASTQs   824.92 GB
        BAMs       7.05 TB
        Other     27.66 GB
    BAMs are part of the secondary data, they are shown separately since they are usually most of it.
    The BAM row is only shown if the package contains BAM files.
    """
    rows = [("FASTQs", fastq_size_bytes)]
    if bam_size_bytes:
        rows += [("BAMs", bam_size_bytes), ("Other", int(secondary_size_bytes) - int(bam_size_bytes))]
    else:
        rows += [("Secondary", secondary_size_bytes)]
    return '<div class="size-breakdown">' + "".join(
        f"<span>{label}</span><span>{humanfriendly.format_size(int(size_bytes))}</span>"
        for label, size_bytes in rows
    ) + "</div>"


def write_warning_banner(
        doc: Document,
        message: str
):
    """
    Write a reusable amber warning banner to the report.

    Callers pass the HTML-safe message to display (the leading warning icon and
    styling are added here so all banners look consistent).

    :param doc: The snakemd document to write to
    :param message: The warning message to display inside the banner
    :return:
    """
    doc.add_raw(dedent(
        """
        <div style="
            border: 1px solid #ffeeba;
            background-color: #fff3cd;
            color: #856404;
            padding: 12px 16px;
            margin: 16px 0;
            border-radius: 4px;
        ">
          <strong>&#9888; Warning:</strong> __MESSAGE__
        </div>
        """
    ).replace(
        "__MESSAGE__", message
    ))
    doc.add_raw("\n")


def write_multiple_projects_warning_banner(
        doc: Document
):
    """
    Warn when the package contains data from more than one project.

    The individual projects are already listed throughout the report tables, so
    the banner only needs to flag that multiple projects are present.
    """
    write_warning_banner(
        doc,
        message="This package contains data from multiple projects."
    )


def write_archived_data_warning_banner(
        doc: Document
):
    """
    Warn when the package contains files in an archived storage class that cannot
    be presigned for download until they are restored.

    Only 'Glacier' and 'DeepArchive' block presigned-URL access; 'GlacierIr'
    (Glacier Instant Retrieval) is directly accessible and is not flagged here.
    """
    write_warning_banner(
        doc,
        message=(
            "This package contains data in an archived storage class "
            "(Glacier or Deep Archive). Presigned URLs cannot be generated for "
            "this package."
        )
    )


# Storage classes that block presigned-URL generation until the object is restored.
# 'GlacierIr' (Glacier Instant Retrieval) is directly accessible and is not included.
ARCHIVED_STORAGE_CLASSES = ('Glacier', 'DeepArchive')


def has_archived_files(*summary_dfs: Optional[pd.DataFrame]) -> bool:
    """
    Return True if any of the provided summary dataframes contains a file in an
    archived storage class that blocks presigned-URL generation.

    :param summary_dfs: One or more summary dataframes (any may be None). Only
        those with a 'Storage Class' column are inspected.
    :return: True if at least one archived file is present.
    """
    for summary_df in summary_dfs:
        if summary_df is None:
            continue
        if 'Storage Class' not in summary_df.columns.tolist():
            continue
        if summary_df['Storage Class'].isin(ARCHIVED_STORAGE_CLASSES).any():
            return True
    return False


def get_ora_decompression_dropdown() -> str:
    """
    Collapsible block (shown under the FASTQs header) explaining how to decompress ORA-compressed FASTQ files.

    ORA files can be streamed directly into the UMCCR orad docker container,
    which decompresses them back to raw FASTQ without writing intermediate files
    to disk. We show both a presigned-URL (curl) and a direct S3 (aws s3 cp)
    variant, plus how to save the decompressed output.

    Only added to the report when the package contains ORA-compressed files.
    Blank lines around the markdown let pandoc render it inside the html <details> block.

    :return:
    """
    return dedent(
        """
        <details class="report-dropdown">
        <summary>Decompressing ORA files</summary>

        This package contains ORA-compressed FASTQ files (`.fastq.ora`). Decompress
        them by streaming through the UMCCR `orad` docker image (multi-arch, reference
        data bundled) &mdash; no local install required:

        - `ghcr.io/umccr/orad:2.7.0` (pinned)
        - `ghcr.io/umccr/orad:latest`

        From the S3 URI (piped into `head` here just to preview the first few lines):

        ```bash
        aws s3 cp "<S3_ORA_URI_R1_001.fastq.ora>" - | \\
        docker run \\
          --rm \\
          --interactive ghcr.io/umccr/orad:latest orad \\
          --ora-reference /opt/oradata \\
          --raw \\
          --stdout - | \\
        head
        ```

        Or, from presigned URLs (no AWS credentials needed):

        ```bash
        curl --silent "<PRESIGNED_URL_R1_001.fastq.ora>" | \\
        docker run \\
          --rm \\
          --interactive ghcr.io/umccr/orad:latest orad \\
          --ora-reference /opt/oradata \\
          --raw \\
          --stdout - | \\
        head
        ```

        Swap the trailing `| head` for `| gzip > R1_001.fastq.gz` to save the full
        decompressed output.

        </details>
        """
    )


# Characters pandoc may interpret as markdown (or as $...$ math) inside raw html blocks
MARKDOWN_SPECIAL_CHARACTERS = "\\`*_{}[]()<>#+-.!|$^~"


def escape_html_for_markdown(text: str) -> str:
    """
    Escape text placed inside raw html in the Rmd.
    html.escape alone is not enough: pandoc still parses markdown around and inside the html,
    so e.g. a regex like '\\.vcf\\.gz$' loses its backslashes and two '$' are read as inline math.
    Html entities for the markdown special characters render as the literal characters.
    """
    # Escape character by character so the entities themselves ('&', '#', ';') are not escaped again
    return "".join(
        f"&#{ord(char)};" if char in MARKDOWN_SPECIAL_CHARACTERS or char in "&\"'" else char
        for char in text
    )


def get_section_title(section_name: str) -> str:
    """
    Title case a section name, but keep acronyms such as 'FASTQ' in upper case
    ('fastq'.title() would give 'Fastq').
    """
    return " ".join(
        word if word.isupper() else word.title()
        for word in section_name.split(" ")
    )


def write_rmarkdown_header(
        doc: Document,
        section_level: int,
        title: str,
        add_tabset: bool = False,
        intro_text: Optional[str] = None
):
    """
    Write the header for the RMarkdown document.
    :param doc:
    :param section_level:
    :param title:
    :param add_tabset:
    :param intro_text: Optional markdown written directly below the header (above any tabs)
    :return:
    """
    doc.add_heading(
        title + (" {.tabset .tabset-fade}" if add_tabset else ""),
        level=section_level
    )
    doc.add_raw("\n")
    if intro_text:
        doc.add_raw(intro_text + "\n")


def get_total_size_text(label: str, size_bytes: int) -> str:
    """
    Markdown line showing a human-readable total size, e.g. '**Total size:** 1.2 TB'
    """
    return f"**{label}:** {humanfriendly.format_size(int(size_bytes))}"


def write_rmarkdown_table(
        doc: Document,
        dataframe: pd.DataFrame,
        caption: str,
        hidden_columns: Optional[List[str]] = None,
        js_chunk: Optional[str] = None,
        sort_by_column_map: Optional[dict] = None
):
    """
    :param doc:
    :param dataframe:
    :param caption:
    :param hidden_columns:
    :param js_chunk:
    :param sort_by_column_map: Optional mapping of {display_column: data_column}. The display column
        will be ordered by the values of the data column instead of its own (string) values. This is
        used so that a human-readable column such as 'File Size' ("10 GB") sorts by its underlying
        numeric byte value rather than alphabetically.
    :return:
    """
    global TABLE_COUNT

    # We're adding another table, up the count!
    TABLE_COUNT += 1

    # Generate a temp file
    temp_file = Path(NamedTemporaryFile(delete=False, suffix=".csv").name)

    # Write the dataframe to the temp file
    dataframe.to_csv(temp_file, index=False, header=True)

    # Get hidden column indexes in the dataframe
    if hidden_columns is not None:
        hidden_columns_num = list(filter(
            lambda col_iter_: col_iter_ is not None,
            list(map(
                # Get location of the column then add 1 since we're using 1 based indexing
                # In R programming
                lambda column_iter_: (
                    (dataframe.columns.get_loc(column_iter_) + 1)
                    if column_iter_ in dataframe.columns.tolist() else None
                ),
                hidden_columns
            ))
        ))
    else:
        hidden_columns_num = []

    # Build columnDefs entries that make a display column sort by another column's data.
    # DT / DataTables' `orderData` accepts the column index whose data should be used for
    # ordering. We use the same 1-based index space as the hidden-column `targets` above.
    order_data_defs = []
    if sort_by_column_map is not None:
        for display_column, data_column in sort_by_column_map.items():
            if (
                    display_column in dataframe.columns.tolist() and
                    data_column in dataframe.columns.tolist()
            ):
                order_data_defs.append(
                    "list(targets = c({__target__}), orderData = c({__order_data__}))".format(
                        __target__=dataframe.columns.get_loc(display_column) + 1,
                        __order_data__=dataframe.columns.get_loc(data_column) + 1,
                    )
                )

    doc.add_raw(dedent(
        """
        ```{{r {__chunk_title__}}}
        readr::read_csv(
            '{__file_path__}',
            show_col_types = FALSE
        ) %>%
        # Explicit, sortable row number column in place of the (unsortable) row names.
        # It sits at index 0 like the row names did, so the column indexes used below are unchanged
        tibble::rowid_to_column("Row") %>%
        DT::datatable(
            rownames=FALSE,
            extensions=c('Buttons', 'KeyTable'),
            #filter='top',
            caption=htmltools::tags$caption(
                style = 'caption-side: bottom; text-align: center;',
                "{__caption_title__}", htmltools::em("{__caption__}")
            ),
            options=list(
                dom='Blfrtip',
                pageLength=5,
                scrollX=TRUE,
                keys=TRUE,
                lengthMenu = list(c(5, 20, 100, -1), c('5', '20', '100', 'All')),
                columnDefs = list(
                    # Left-align the Row number column (DT right-aligns numeric columns by default)
                    list(targets = 0, className = 'dt-left'),
                    list(
                        visible = FALSE,
                        searchable = TRUE,
                        targets = c({__hidden_column_targets__})
                    ){__order_data_defs__}
                ),
                buttons=c('copy', 'csv', 'colvis'),
                rowCallback = {__row_call_back__}
            )
        )
        ```
        """.format(
            **{
                "__chunk_title__": f"table_{TABLE_COUNT}",
                "__file_path__": str(temp_file),
                "__caption_title__": f"Table {TABLE_COUNT}:",
                "__caption__": caption,
                "__hidden_column_targets__": ", ".join(map(str, hidden_columns_num)),
                "__order_data_defs__": (
                    (",\n                    " + ",\n                    ".join(order_data_defs))
                    if order_data_defs else ""
                ),
                "__row_call_back__": f"JS(\"{js_chunk}\")" if js_chunk is not None else "NULL"
            }
        )
    ))


def add_summary_section(
        doc: Document,
        summary_df: Union[DataFrame[FastqSummaryModel], DataFrame[MetadataSummaryModel]],
        section_name: str = "summary",  # One of "metadata" or "FASTQ"
        hidden_columns: Optional[List[str]] = None,
        sort_by_column_map: Optional[dict] = None,
        intro_text: Optional[str] = None
):
    """
    Add in the summary section to the document.
    :param hidden_columns:
    :param section_name:
    :param doc:
    :param summary_df:
    :param sort_by_column_map:
    :return:
    """
    if summary_df is None:
        return

    # Add in our javascript chunk if 'Storage Class' is in the dataframe
    # Storage class is a hidden column, however we can use it to show if a file is in archive
    js_chunk = None
    if 'Storage Class' in summary_df.columns.tolist():
        # We need to add a javascript chunk to the table to show if the file is in archive
        # But we also use R 1-based indexing despite the fact were writing JS... in python... anyway
        # To add complications here the data attribute is prior to column removal, but the js update
        # is with column removal. We assume that the filename is the first column and the one we want to make red
        js_chunk = """
            function(row, data) {{
              if (data[{__storage_class_column_index__}] === 'DeepArchive') {{
                $(row).css('color', 'red');
              }}
            }}
        """.format(
            **{
                "__storage_class_column_index__": summary_df.columns.get_loc('Storage Class') + 1
            }
        )

    # We split by Project ID if there are multiple projects in the dataframe
    has_multiple_projects = (
        True
        if len(summary_df['Project ID'].replace("", pd.NA).dropna().unique()) > 1
        else False
    )

    # We also split by assay / type if there are multiple
    has_multiple_assay_type_combinations = (
        True if summary_df[['Assay', 'Type']].replace("", pd.NA).dropna().drop_duplicates().shape[0] > 1
        else False
    )

    # Add the section header
    # Simplest case, one project, one assay / type
    if not has_multiple_projects and not has_multiple_assay_type_combinations:
        write_rmarkdown_header(
            doc,
            section_level=SECTION_LEVEL,
            intro_text=intro_text,
            title=get_section_title(section_name),
            add_tabset=False
        )
        write_rmarkdown_table(
            doc,
            dataframe=summary_df,
            caption=f"All {section_name} in the data package",
            hidden_columns=hidden_columns,
            js_chunk=js_chunk,
            sort_by_column_map=sort_by_column_map,
        )
        return

    # Either multiple projects or multiple assay / type combinations
    # First thing to do regardless is to write the metadata for 'all'
    write_rmarkdown_header(
        doc,
        section_level=SECTION_LEVEL,
        intro_text=intro_text,
        title=get_section_title(section_name),
        add_tabset=True
    )
    # Write the metadata for 'all'
    write_rmarkdown_header(
        doc,
        section_level=SECTION_LEVEL + 1,
        title="All",
        add_tabset=False
    )
    write_rmarkdown_table(
        doc,
        dataframe=summary_df,
        caption=f"All {section_name} in the data package",
        hidden_columns=hidden_columns,
        js_chunk=js_chunk,
        sort_by_column_map=sort_by_column_map,
    )

    if not has_multiple_projects:
        # Generate the metadata for each assay / type combination
        # Iterate over the assay / type combinations
        for (assay, type_), assay_type_df in summary_df.groupby(['Assay', 'Type']):
            # Write the metadata for 'all'
            write_rmarkdown_header(
                doc,
                section_level=SECTION_LEVEL + 1,
                title=f"Assay '{convert_underscored_list(assay)}' / Type '{convert_underscored_list(type_)}'",
                add_tabset=False
            )
            write_rmarkdown_table(
                doc,
                dataframe=assay_type_df,
                caption=f"{section_name} for libraries with assay: '{convert_underscored_list(assay)}' and type: '{convert_underscored_list(assay)}'",
                hidden_columns=hidden_columns,
                js_chunk=js_chunk,
                sort_by_column_map=sort_by_column_map,
            )
        return

    # We have multiple projects in the metadata we may split further by assay / type for each project
    # But regardless the first thing we will do is split by project
    # Iterate over the projects
    for project_id, project_df in summary_df.groupby('Project ID'):
        has_multiple_assay_combinations = (
            False
            if project_df[['Assay', 'Type']].replace("", pd.NA).dropna().drop_duplicates().shape[0] == 1
            else True
        )

        # Write the metadata for 'all'
        write_rmarkdown_header(
            doc,
            section_level=SECTION_LEVEL + 1,
            title=f"Project ID: {project_id}",
            add_tabset=has_multiple_assay_combinations
        )

        # If there is only one assay / type combination for this project, we do not need to split further
        if not has_multiple_assay_combinations:
            write_rmarkdown_table(
                doc,
                dataframe=project_df,
                caption=f"{get_section_title(section_name)} for libraries in project: '{project_id}'",
                hidden_columns=hidden_columns,
                js_chunk=js_chunk,
                sort_by_column_map=sort_by_column_map,
            )
            continue

        # Write the metadata for 'all'
        write_rmarkdown_header(
            doc,
            section_level=SECTION_LEVEL + 2,
            title=f"All",
            add_tabset=True
        )
        write_rmarkdown_table(
            doc,
            dataframe=project_df,
            caption=f"{section_name} for libraries in project: '{project_id}'",
            hidden_columns=hidden_columns,
            js_chunk=js_chunk,
            sort_by_column_map=sort_by_column_map,
        )

        # We have multiple assay / type combinations for this project (and multiple projects)
        # Certainly in the weeds here
        for (assay, type_), assay_type_df in project_df.groupby(['Assay', 'Type']):
            # Write the metadata for 'all'
            write_rmarkdown_header(
                doc,
                section_level=SECTION_LEVEL + 2,
                title=f"Assay: {assay} / Type: {type_}",
                add_tabset=False
            )
            write_rmarkdown_table(
                doc,
                dataframe=assay_type_df,
                caption=f"{get_section_title(section_name)} for libraries with assay: '{assay}' and type: '{type_}' in project: '{project_id}'",
                hidden_columns=hidden_columns,
                js_chunk=js_chunk,
                sort_by_column_map=sort_by_column_map,
            )

def add_metadata_section(
        doc: Document,
        metadata_df: DataFrame[MetadataSummaryModel],
):
    """
    Add the metadata section
    :param doc:
    :param metadata_df:
    :return:
    """
    add_summary_section(
        doc=doc,
        summary_df=metadata_df,
        section_name="metadata",
    )


def add_fastqs_section(
        doc: Document,
        fastq_df: DataFrame[FastqSummaryModel],
):
    """
    Like the metadata section, we split the fastqs section by project and assay / type.
    :param doc:
    :param fastq_df:
    :return:
    """
    """
    Add in the metadata section to the document.
    :param doc:
    :param fastq_df:
    :return:
    """
    hidden_fastq_columns = [
        "Sample ID",
        "External Sample ID",
        "Subject ID",
        "Individual ID",
        "Project ID",
        "Assay",
        "Type",
        "Storage Class",
        "File Size (bytes)"
    ]

    add_summary_section(
        doc=doc,
        summary_df=fastq_df,
        section_name="FASTQ",
        hidden_columns=hidden_fastq_columns,
        intro_text="\n\n".join(
            [get_total_size_text("Total size", fastq_df["File Size (bytes)"].sum())]
            # Collapsible ORA decompression instructions if the package contains ORA files
            + ([get_ora_decompression_dropdown()] if (fastq_df['Compression Format'] == 'ORA').any() else [])
        ),
        # Sort the human-readable 'File Size' column by its underlying byte count
        sort_by_column_map={"File Size": "File Size (bytes)"}
    )


def add_secondary_file_summary_section(
        doc: Document,
        summary_df: Union[DataFrame[AnalysisSummaryModel], DataFrame[SecondaryFileSummaryModel]],
        section_name: str = "summary",  # One of "secondary analyses" or "secondary files"
        intro_text: Optional[str] = None
):
    """
    Add in the secondary file summary section to the document.

    Like the metadata or fastq summary sections, we split the secondary file summary section by project and assay / type.
    However we also split by portal run id if applicable
    :param doc:
    :param summary_df:
    :return:
    """
    if summary_df is None:
        return

    # Display columns for external recipients:
    # 'Workflow' combines name and version, e.g. 'dragen-wgts-dna (4.4.4)', and 'Library ID' follows it
    # so recipients can map rows to their own ids. 'Workflow Name' and 'Workflow Version' are kept as
    # hidden columns, they can still be shown with 'Column visibility' (and are in the CSV export).
    summary_df = summary_df.copy()
    summary_df.insert(
        0, "Workflow",
        summary_df["Workflow Name"].astype(str) + " (" + summary_df["Workflow Version"].astype(str) + ")"
    )
    summary_df.insert(1, "Library ID", summary_df.pop("Library ID").str.replace("__", ", "))

    hidden_analyses_columns = [
        "Workflow Name",
        "Workflow Version",
        "Sample ID",
        "External Sample ID",
        "Subject ID",
        "Individual ID",
        "Project ID",
        "Assay",
        "Type",
        "Storage Class",
    ]
    # Secondary files carry a size; sort the human-readable column by its hidden byte count
    sort_by_column_map = None
    if "File Size (bytes)" in summary_df.columns.tolist():
        hidden_analyses_columns.append("File Size (bytes)")
        sort_by_column_map = {"File Size": "File Size (bytes)"}

    # Add in our javascript chunk if 'Storage Class' is in the dataframe
    # Storage class is a hidden column, however we can use it to show if a file is in archive
    js_chunk = None
    if not 'Storage Class' in summary_df.columns.tolist():
        # We need to add a javascript chunk to the table to show if the file is in archive
        # But we also use R 1-based indexing despite the fact were writing JS... in python... anyway
        # To add complications here the data attribute is prior to column removal, but the js update
        # is with column removal. We assume that the filename is the first column and the one we want to make red
        js_chunk = """
            function(row, data) {{
              if (data[{__library_id_column_index__}] === null) {{
                $(row).css('color', 'orange');
              }}
            }}
        """.format(
            **{
                "__library_id_column_index__": summary_df.columns.get_loc('Library ID') + 1,
            }
        )
    else:
        # We need to add a javascript chunk to the table to show if the file is in archive
        # But we also use R 1-based indexing despite the fact were writing JS... in python... anyway
        # To add complications here the data attribute is prior to column removal, but the js update
        # is with column removal. We assume that the filename is the first column and the one we want to make red
        js_chunk = """
            function(row, data) {{
              if (data[{__storage_class_column_index__}] === 'DeepArchive') {{
                $(row).css('color', 'red');
              }}
              if (data[{__storage_class_column_index__}] === 'Glacier') {{
                $(row).css('color', 'red');
              }}
              if (data[{__storage_class_column_index__}] === 'GlacierIr') {{
                $(row).css('color', 'purple');
              }}
            }}
        """.format(
            **{
                "__storage_class_column_index__": summary_df.columns.get_loc('Storage Class') + 1
            }
        )

    # We split by Project ID if there are multiple projects in the dataframe
    has_multiple_projects = (
        True
        if len(summary_df['Project ID'].replace("", pd.NA).dropna().unique()) > 1
        else False
    )

    # We also split by assay / type if there are multiple
    has_multiple_assay_type_combinations = (
        True
        if summary_df[['Assay', 'Type']].replace("", pd.NA).dropna().drop_duplicates().shape[0] > 1
        else False
    )

    # Add the metadata section header
    # Simplest case, one project, one assay / type
    if not has_multiple_projects and not has_multiple_assay_type_combinations:
        write_rmarkdown_header(
            doc,
            section_level=SECTION_LEVEL,
            intro_text=intro_text,
            title=get_section_title(section_name),
            add_tabset=False
        )
        write_rmarkdown_table(
            doc,
            dataframe=summary_df,
            caption=f"All {section_name} in the data package",
            hidden_columns=hidden_analyses_columns,
            js_chunk=js_chunk,
            sort_by_column_map=sort_by_column_map,
        )
        return


    # Either multiple projects or multiple assay / type combinations
    # First thing to do regardless is to write the metadata for 'all'
    write_rmarkdown_header(
        doc,
        section_level=SECTION_LEVEL,
        intro_text=intro_text,
        title=get_section_title(section_name),
        # We only add a tabset if we don't have multiple projects or assay / type combinations
        # And instead split by project id first and then split by assay / type
        add_tabset=(not ( has_multiple_projects and has_multiple_assay_type_combinations))
    )
    # Write the metadata for 'all'
    write_rmarkdown_header(
        doc,
        section_level=SECTION_LEVEL + 1,
        title="All",
        add_tabset=False
    )
    write_rmarkdown_table(
        doc,
        dataframe=summary_df,
        caption=f"All {section_name} data in the data package",
        hidden_columns=hidden_analyses_columns,
        js_chunk=js_chunk,
        sort_by_column_map=sort_by_column_map,
    )

    if not has_multiple_projects:
        # Generate the metadata for each assay / type combination
        # Iterate over the assay / type combinations
        for (assay, type_), assay_type_df in summary_df.groupby(['Assay', 'Type']):
            # Write the metadata for 'all'
            write_rmarkdown_header(
                doc,
                section_level=SECTION_LEVEL + 1,
                title=f"Assay '{assay}' / Type '{type_}'",
                add_tabset=False
            )
            write_rmarkdown_table(
                doc,
                dataframe=assay_type_df,
                caption=f"Secondary analysis data for libraries with assay: '{assay}' and type: '{type_}'",
                hidden_columns=hidden_analyses_columns,
                js_chunk=js_chunk,
                sort_by_column_map=sort_by_column_map,
            )
        return

    # We have multiple projects in the metadata we may split further by assay / type for each project
    # But regardless the first thing we will do is split by project
    # Iterate over the projects
    for project_id, project_df in summary_df.groupby('Project ID'):
        has_multiple_assay_combinations = (
            False
            if project_df[['Assay', 'Type']].replace("", pd.NA).dropna().drop_duplicates().shape[0] == 1
            else True
        )

        # Write the metadata for 'all'
        write_rmarkdown_header(
            doc,
            section_level=SECTION_LEVEL + 1,
            title=f"Project ID: {project_id}",
            add_tabset=has_multiple_assay_combinations
        )

        # If there is only one assay / type combination for this project, we do not need to split further
        if not has_multiple_assay_combinations:
            write_rmarkdown_table(
                doc,
                dataframe=project_df,
                caption=f"{get_section_title(section_name)} for libraries in project: '{project_id}'",
                hidden_columns=hidden_analyses_columns,
                js_chunk=js_chunk,
                sort_by_column_map=sort_by_column_map,
            )
            continue

        # Write the metadata for 'all'
        write_rmarkdown_header(
            doc,
            section_level=SECTION_LEVEL + 2,
            title=f"All",
            add_tabset=False
        )
        write_rmarkdown_table(
            doc,
            dataframe=project_df,
            caption=f"{section_name} for libraries in project: '{project_id}'",
            hidden_columns=hidden_analyses_columns,
            js_chunk=js_chunk,
            sort_by_column_map=sort_by_column_map,
        )

        # We have multiple assay / type combinations for this project (and multiple projects)
        # Certainly in the weeds here
        for (assay, type_), assay_type_df in project_df.groupby(['Assay', 'Type']):
            # Write the metadata for 'all'
            write_rmarkdown_header(
                doc,
                section_level=SECTION_LEVEL + 2,
                title=f"Assay: {assay} / Type: {type_}",
                add_tabset=False
            )
            write_rmarkdown_table(
                doc,
                dataframe=assay_type_df,
                caption=f"{get_section_title(section_name)} for libraries with assay: '{assay}' and type: '{type_}' in project: '{project_id}'",
                hidden_columns=hidden_analyses_columns,
                js_chunk=js_chunk,
                sort_by_column_map=sort_by_column_map,
            )


def add_analyses_section(
        doc: Document,
        analyses_summary_df: Optional[DataFrame[AnalysisSummaryModel]],
):
    add_secondary_file_summary_section(
        doc=doc,
        summary_df=analyses_summary_df,
        section_name="secondary analyses",
    )


def add_secondary_files_section(
        doc: Document,
        secondary_files_df: DataFrame[SecondaryFileSummaryModel],
):
    """
    Similar to the analyses section, we split the secondary files section by project and type.
    The purpose of these tables is for users to be able to see the output location for certain files in the analyses.
    We provide the following information for secondary files:
    * File Name
    * Workflow Name
    * Portal Run ID
    * Output Path
    """
    add_secondary_file_summary_section(
        doc=doc,
        summary_df=secondary_files_df,
        section_name="secondary files",
        intro_text=get_secondary_files_intro_text(
            total_size_bytes=secondary_files_df["File Size (bytes)"].sum(),
            bam_size_bytes=get_bam_size_bytes(secondary_files_df),
            workflow_filters=get_workflow_filters(),
        ),
    )



def get_workflow_filters() -> Dict[str, List[Dict[str, str]]]:
    """
    Get the workflow filters used for this package from the WORKFLOW_FILTERS_JSON env var.
    Filters are keyed by workflow name, each a list of {"regex": ..., "description": ...} objects.
    Returns an empty dict if no filters were used.
    """
    workflow_filters = json.loads(environ.get('WORKFLOW_FILTERS_JSON') or '{}')
    # Drop workflows without any filters
    return {
        workflow_name: filter_list
        for workflow_name, filter_list in (workflow_filters or {}).items()
        if filter_list
    }


def get_bam_size_bytes(secondary_files_df: Optional[pd.DataFrame]) -> int:
    """
    Total size of the BAM files (.bam, not the .bai index) in the secondary files
    """
    if secondary_files_df is None:
        return 0
    return int(secondary_files_df.loc[
        secondary_files_df["Relative Output Path"].str.endswith(".bam"),
        "File Size (bytes)"
    ].sum())


def get_secondary_files_intro_text(
        total_size_bytes: int,
        bam_size_bytes: int,
        workflow_filters: Dict[str, List[Dict[str, str]]],
) -> str:
    """
    Text shown below the Secondary Files header: the total secondary data size and,
    if regex filters were used, a collapsible table with each workflow's filters (description + regex)
    so the recipient knows why each file is included.
    """
    # e.g. 'Total size: 7.08 TB (BAMs: 7.05 TB)', the BAM part only if the package has BAM files
    blocks = [
        get_total_size_text("Total size", total_size_bytes)
        + (f" (BAMs: {humanfriendly.format_size(bam_size_bytes)})" if bam_size_bytes else "")
    ]
    if workflow_filters:
        rows = [
            "<tr>"
            f"<td>{escape_html_for_markdown(workflow_name)}</td>"
            f"<td>{escape_html_for_markdown(filter_iter_.get('description') or '')}</td>"
            f"<td><code>{escape_html_for_markdown(filter_iter_['regex'])}</code></td>"
            "</tr>"
            for workflow_name, filter_list in workflow_filters.items()
            for filter_iter_ in filter_list
        ]
        # No indentation in the html block, otherwise pandoc renders it as a code block
        # Collapsed by default, clicking 'Filters applied' expands the table
        blocks.append("\n".join([
            '<details class="report-dropdown">',
            f"<summary>Filters applied ({len(rows)})</summary>",
            '<table class="table table-condensed filters-table">',
            "<thead><tr><th>Workflow</th><th>Description</th><th>Regex</th></tr></thead>",
            "<tbody>",
            *rows,
            "</tbody>",
            "</table>",
            "</details>",
        ]))
    # Blank line between blocks so pandoc keeps them separate
    return "\n\n".join(blocks)


def generate_data_summary_report_template(job_id: str) -> None:
    """
    Generate the RMarkdown template for the data summary report.
    :return:
    """
    # Get the library df
    library_df = get_library_df(job_id)

    # Get the metadata
    metadata_summary_df = get_metadata_summary_df(
        library_df=library_df
    )

    # Get the files df
    files_df = get_files_df(
        job_id=job_id
    )

    # Get the fastqs (and their summary) up front so we can decide which warning
    # banners to show before writing any sections.
    fastq_df = get_fastq_df(
        job_id=job_id,
        library_df=library_df,
        files_df=files_df,
    )
    fastq_summary_df = (
        get_fastq_summary_df(fastq_df=fastq_df)
        if fastq_df is not None
        else None
    )

    # Get the analyses (and their summaries) up front for the same reason.
    analyses_df = get_analyses_df(
        job_id=job_id,
        library_df=library_df,
        files_df=files_df
    )
    if analyses_df is not None:
        analyses_summary_df = get_analyses_summary_df(analyses_df=analyses_df)
        secondary_files_summary_df = get_secondary_files_summary_df(analyses_df=analyses_df)
    else:
        analyses_summary_df = None
        secondary_files_summary_df = None

    # Initialise snake doc
    doc = snakemd.new_doc()
    # Header card shows the total package size (fastqs + secondary files) with a breakdown
    write_rmarkdown_top_level_header(
        doc,
        fastq_size_bytes=(
            int(fastq_summary_df["File Size (bytes)"].sum())
            if fastq_summary_df is not None else 0
        ),
        # BAM files (.bam, not the .bai index) are counted separately within the secondary data
        bam_size_bytes=get_bam_size_bytes(secondary_files_summary_df),
        secondary_size_bytes=(
            int(secondary_files_summary_df["File Size (bytes)"].sum())
            if secondary_files_summary_df is not None else 0
        ),
    )

    # Warning banners (shown at the top of the report, before any section) --------
    # Warn if the package contains data from more than one project
    if (
        metadata_summary_df is not None
        and len(metadata_summary_df['Project ID'].replace("", pd.NA).dropna().unique()) > 1
    ):
        write_multiple_projects_warning_banner(doc)

    # Warn if the package contains archived files that block presigned-URL generation
    if has_archived_files(fastq_summary_df, analyses_summary_df, secondary_files_summary_df):
        write_archived_data_warning_banner(doc)

    # Report sections -------------------------------------------------------------
    # Add metadata section to document
    add_metadata_section(doc, metadata_summary_df)

    if fastq_summary_df is not None:
        # Add fastqs section to document
        # (includes the collapsible ORA decompression instructions if the package contains ORA files)
        add_fastqs_section(doc, fastq_summary_df)

    if analyses_summary_df is not None:
        # Add analyses section to document
        add_analyses_section(doc, analyses_summary_df)

        # Add secondary files section to document
        add_secondary_files_section(doc, secondary_files_summary_df)

    # Write the document to a file
    doc.dump("data_summary_report", ext="Rmd")
