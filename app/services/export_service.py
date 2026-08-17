"""
Module 13: Reports & Export System.

Generates downloadable PDF and Excel exports for:
- Site assessment reports (environmental + terrain snapshot)
- Solar potential reports
- Wind potential reports
- Feasibility / suitability reports
- Investment / forecast reports

Consumes the Pydantic objects already produced by the Milestone 2/3
engines (app.models.environmental / app.models.suitability) rather than
re-deriving anything, so exports always mirror what the API returned.
"""
import os
import uuid
from datetime import datetime
from typing import Optional

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.core.config import get_settings
from app.models.environmental import ResourceAssessmentReport
from app.models.suitability import DeploymentOptimizationResult, EnergyForecast, FeasibilityAssessment

settings = get_settings()

_HEADER_FILL = "1F4E3D"  # deep renewable-green, matches platform branding


def _ensure_export_dir() -> str:
    os.makedirs(settings.EXPORT_TMP_DIR, exist_ok=True)
    return settings.EXPORT_TMP_DIR


def _new_export_path(prefix: str, extension: str) -> str:
    export_dir = _ensure_export_dir()
    filename = f"{prefix}_{uuid.uuid4().hex[:10]}.{extension}"
    return os.path.join(export_dir, filename)


def _flatten(prefix: str, obj) -> list[tuple[str, str]]:
    """Flattens a Pydantic model (or dict) into (label, value) rows for
    simple PDF/Excel tables, recursing into nested models/dicts."""
    rows: list[tuple[str, str]] = []
    if hasattr(obj, "model_dump"):
        obj = obj.model_dump(mode="json")

    if isinstance(obj, dict):
        for key, value in obj.items():
            label = f"{prefix}.{key}" if prefix else key
            if isinstance(value, (dict,)) or hasattr(value, "model_dump"):
                rows.extend(_flatten(label, value))
            elif isinstance(value, list):
                rows.append((label, ", ".join(str(v) for v in value)))
            else:
                rows.append((label, str(value)))
    else:
        rows.append((prefix, str(obj)))
    return rows


class ExportService:
    """Stateless PDF/Excel builders - one method per report type."""

    # ---------- PDF ----------

    def _pdf_document(self, path: str, title: str) -> tuple[SimpleDocTemplate, list, ParagraphStyle]:
        doc = SimpleDocTemplate(path, pagesize=A4, topMargin=2 * cm, bottomMargin=2 * cm)
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "SWDITitle", parent=styles["Title"], textColor=colors.HexColor(f"#{_HEADER_FILL}")
        )
        story = [
            Paragraph("Solar & Wind Deployment Intelligence Platform", styles["Normal"]),
            Paragraph(title, title_style),
            Paragraph(f"Generated: {datetime.utcnow().isoformat()}Z", styles["Normal"]),
            Spacer(1, 0.5 * cm),
        ]
        return doc, story, styles["BodyText"]

    def _rows_table(self, rows: list[tuple[str, str]]) -> Table:
        data = [["Field", "Value"]] + [[label, value] for label, value in rows]
        table = Table(data, colWidths=[8 * cm, 8 * cm], repeatRows=1)
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(f"#{_HEADER_FILL}")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F6F4")]),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            )
        )
        return table

    def build_site_assessment_pdf(self, report: ResourceAssessmentReport) -> str:
        path = _new_export_path(f"site_assessment_{report.site.site_id}", "pdf")
        doc, story, _ = self._pdf_document(path, f"Site Assessment Report - {report.site.site_id}")
        story.append(self._rows_table(_flatten("", report)))
        doc.build(story)
        return path

    def build_solar_report_pdf(self, report: ResourceAssessmentReport) -> str:
        path = _new_export_path(f"solar_report_{report.site.site_id}", "pdf")
        doc, story, _ = self._pdf_document(path, f"Solar Potential Report - {report.site.site_id}")
        if report.solar_metrics is None:
            story.append(Paragraph("No solar metrics available for this site.", getSampleStyleSheet()["BodyText"]))
        else:
            story.append(self._rows_table(_flatten("solar", report.solar_metrics)))
        doc.build(story)
        return path

    def build_wind_report_pdf(self, report: ResourceAssessmentReport) -> str:
        path = _new_export_path(f"wind_report_{report.site.site_id}", "pdf")
        doc, story, _ = self._pdf_document(path, f"Wind Potential Report - {report.site.site_id}")
        if report.wind_metrics is None:
            story.append(Paragraph("No wind metrics available for this site.", getSampleStyleSheet()["BodyText"]))
        else:
            story.append(self._rows_table(_flatten("wind", report.wind_metrics)))
        doc.build(story)
        return path

    def build_feasibility_report_pdf(self, assessment: FeasibilityAssessment) -> str:
        path = _new_export_path(f"feasibility_report_{assessment.site_id}", "pdf")
        doc, story, _ = self._pdf_document(path, f"Feasibility Report - {assessment.site_id}")
        story.append(self._rows_table(_flatten("", assessment)))
        doc.build(story)
        return path

    def build_investment_report_pdf(
        self,
        site_id: str,
        forecast: EnergyForecast,
        optimization: Optional[DeploymentOptimizationResult] = None,
    ) -> str:
        path = _new_export_path(f"investment_report_{site_id}", "pdf")
        doc, story, _ = self._pdf_document(path, f"Investment Report - {site_id}")
        story.append(self._rows_table(_flatten("forecast", forecast)))
        if optimization is not None:
            story.append(Spacer(1, 0.5 * cm))
            story.append(self._rows_table(_flatten("optimization", optimization)))
        doc.build(story)
        return path

    # ---------- Excel ----------

    def _write_rows_sheet(self, wb: Workbook, sheet_title: str, rows: list[tuple[str, str]]) -> None:
        ws = wb.active if wb.active.max_row == 1 and wb.active.max_column == 1 else wb.create_sheet()
        ws.title = sheet_title[:31]  # Excel sheet name limit
        ws.append(["Field", "Value"])
        for cell in ws[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill(start_color=_HEADER_FILL, end_color=_HEADER_FILL, fill_type="solid")
        for label, value in rows:
            ws.append([label, value])
        ws.column_dimensions["A"].width = 42
        ws.column_dimensions["B"].width = 42

    def build_site_assessment_excel(self, report: ResourceAssessmentReport) -> str:
        path = _new_export_path(f"site_assessment_{report.site.site_id}", "xlsx")
        wb = Workbook()
        self._write_rows_sheet(wb, "Site Assessment", _flatten("", report))
        wb.save(path)
        return path

    def build_solar_report_excel(self, report: ResourceAssessmentReport) -> str:
        path = _new_export_path(f"solar_report_{report.site.site_id}", "xlsx")
        wb = Workbook()
        rows = _flatten("solar", report.solar_metrics) if report.solar_metrics else [("status", "No solar metrics available")]
        self._write_rows_sheet(wb, "Solar Report", rows)
        wb.save(path)
        return path

    def build_wind_report_excel(self, report: ResourceAssessmentReport) -> str:
        path = _new_export_path(f"wind_report_{report.site.site_id}", "xlsx")
        wb = Workbook()
        rows = _flatten("wind", report.wind_metrics) if report.wind_metrics else [("status", "No wind metrics available")]
        self._write_rows_sheet(wb, "Wind Report", rows)
        wb.save(path)
        return path

    def build_feasibility_report_excel(self, assessment: FeasibilityAssessment) -> str:
        path = _new_export_path(f"feasibility_report_{assessment.site_id}", "xlsx")
        wb = Workbook()
        self._write_rows_sheet(wb, "Feasibility", _flatten("", assessment))
        wb.save(path)
        return path

    def build_investment_report_excel(
        self,
        site_id: str,
        forecast: EnergyForecast,
        optimization: Optional[DeploymentOptimizationResult] = None,
    ) -> str:
        path = _new_export_path(f"investment_report_{site_id}", "xlsx")
        wb = Workbook()
        self._write_rows_sheet(wb, "Forecast", _flatten("forecast", forecast))
        if optimization is not None:
            self._write_rows_sheet(wb, "Optimization", _flatten("optimization", optimization))
        wb.save(path)
        return path


_export_service_singleton: Optional[ExportService] = None


def get_export_service() -> ExportService:
    global _export_service_singleton
    if _export_service_singleton is None:
        _export_service_singleton = ExportService()
    return _export_service_singleton
