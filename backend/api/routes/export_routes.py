from __future__ import annotations
"""
FastAPI Export Routes for Google Sheets, CSV, and Analytical Portfolios.
========================================================================
Endpoints:
- GET /api/v1/export/gsheets : Export trading signals and trade journal for Google Sheets.
- GET /api/v1/export/trades  : Download full trade history in CSV/TSV/JSON.
"""


import logging
from typing import Optional
from fastapi import APIRouter, Depends, Query, Response
from fastapi.responses import JSONResponse, PlainTextResponse

from api.routes.auth_routes import get_current_user
from core.export.gsheets_exporter import GoogleSheetsExporter

router = APIRouter(
    prefix="/api/v1/export",
    tags=["Export & Google Sheets"],
    dependencies=[Depends(get_current_user)],
)
logger = logging.getLogger("ExportRoutes")
exporter = GoogleSheetsExporter()


@router.get("/gsheets")
async def export_for_google_sheets(
    tab: str = Query("all", description="Target tab: kpis, trades, signals, or all"),
    format: str = Query("json", description="Output format: json, csv, or tsv"),
):
    """
    Export live signals, trade journal, and performance KPIs for Google Sheets integration.
    Supports JSON (Google Sheets API 2D matrix), CSV, and TSV (for quick paste).
    """
    trades = exporter.read_live_trades()
    signals = exporter.read_detected_signals()
    kpis = exporter.compute_summary_kpis(trades)

    if tab == "kpis":
        matrix = exporter.format_kpis_for_sheets(kpis)
    elif tab == "trades":
        matrix = exporter.format_trades_for_sheets(trades)
    elif tab == "signals":
        matrix = exporter.format_signals_for_sheets(signals)
    else:  # 'all'
        matrix = [
            *exporter.format_kpis_for_sheets(kpis),
            [],
            *exporter.format_trades_for_sheets(trades),
            [],
            *exporter.format_signals_for_sheets(signals),
        ]

    if format == "csv":
        csv_content = exporter.export_to_csv(matrix)
        return PlainTextResponse(
            content=csv_content,
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=ibots_export_{tab}.csv"},
        )
    elif format == "tsv":
        tsv_content = exporter.export_to_tsv(matrix)
        return PlainTextResponse(
            content=tsv_content,
            media_type="text/tab-separated-values",
            headers={"Content-Disposition": f"attachment; filename=ibots_export_{tab}.tsv"},
        )

    # Default JSON: compatible with Google Sheets API sheets.spreadsheets.values.update
    return JSONResponse(
        content={
            "status": "success",
            "tab": tab,
            "kpis": kpis,
            "rows_count": len(matrix),
            "sheets_api_range": f"{tab.capitalize()}!A1:N{len(matrix)}",
            "values": matrix,
        }
    )


@router.get("/trades")
async def export_trades_download(
    format: str = Query("csv", description="Output format: csv, tsv, or json")
):
    """Direct download endpoint for trade history."""
    trades = exporter.read_live_trades()
    matrix = exporter.format_trades_for_sheets(trades)

    if format == "tsv":
        return PlainTextResponse(
            content=exporter.export_to_tsv(matrix),
            media_type="text/tab-separated-values",
            headers={"Content-Disposition": "attachment; filename=ibots_trades.tsv"},
        )
    elif format == "json":
        return JSONResponse(content={"status": "success", "trades": trades})

    # Default CSV
    return PlainTextResponse(
        content=exporter.export_to_csv(matrix),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=ibots_trades.csv"},
    )
