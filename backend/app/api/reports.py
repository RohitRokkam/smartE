from typing import List
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models import Report
from app.schemas.operations import ReportGenerateRequest, ReportOut
from app.services.deps import AuthContext, get_auth_context
from app.services.report_service import create_report_record, export_report_csv, export_report_pdf

router = APIRouter(prefix="/reports", tags=["Reports & Exports"])


@router.get("", response_model=List[ReportOut])
def list_reports(ctx: AuthContext = Depends(get_auth_context), db: Session = Depends(get_db)):
    return (
        db.query(Report)
        .filter(Report.organization_id == ctx.organization_id)
        .order_by(Report.created_at.desc())
        .all()
    )


@router.post("/generate", response_model=ReportOut, status_code=201)
def generate_report(
    payload: ReportGenerateRequest,
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
):
    return create_report_record(
        db=db,
        organization_id=ctx.organization_id,
        user_id=ctx.user.id,
        report_type=payload.report_type,
        period_label=payload.period_label,
    )


@router.get("/{report_id}/export/csv")
def download_csv(report_id: int, ctx: AuthContext = Depends(get_auth_context), db: Session = Depends(get_db)):
    report = db.query(Report).filter(Report.id == report_id, Report.organization_id == ctx.organization_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    data = export_report_csv(report)
    return Response(
        content=data,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="energy-report-{report.id}.csv"'},
    )


@router.get("/{report_id}/export/pdf")
def download_pdf(report_id: int, ctx: AuthContext = Depends(get_auth_context), db: Session = Depends(get_db)):
    report = db.query(Report).filter(Report.id == report_id, Report.organization_id == ctx.organization_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    data = export_report_pdf(report)
    return Response(
        content=data,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="energy-report-{report.id}.pdf"'},
    )
