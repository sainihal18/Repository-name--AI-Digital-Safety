"""
CRUD operations. Privacy gate lives here: raw content never reaches the
database unless STORE_ANALYSIS=true, and even then only as a hash plus
the already-anonymized JSON report (which itself never contains raw
message/URL text — see backend/models/schemas.py).
"""
from __future__ import annotations

import json
from typing import List, Optional

from sqlalchemy.orm import Session

from backend.models.database import Analysis, Feedback, SystemEvent, ThreatIntelligenceResult
from backend.models.schemas import AnalysisReport, FeedbackRequest
from backend.security.privacy import hash_content, should_store_analysis


def save_analysis(db: Session, report: AnalysisReport, raw_content: str) -> Optional[Analysis]:
    if not should_store_analysis():
        return None

    record = Analysis(
        analysis_id=report.analysis_id,
        timestamp=report.timestamp,
        input_type=report.input_type.value,
        verdict=report.verdict.value,
        risk_score=report.risk_score,
        confidence=report.confidence,
        category=report.category.value,
        model_name=report.model.name,
        model_version=report.model.version,
        dataset_version=report.dataset_version,
        feature_version=report.feature_version,
        risk_engine_version=report.risk_engine_version,
        content_hash=hash_content(raw_content),
        report_json=report.model_dump_json(),
    )
    db.add(record)

    for ti in report.threat_intelligence:
        db.add(ThreatIntelligenceResult(
            analysis_id=report.analysis_id,
            source=ti.source,
            query_status=ti.query_status.value,
            known_malicious=ti.known_malicious,
            threat_type=ti.threat_type,
            reputation=ti.reputation,
            error_status=ti.error_status,
        ))

    db.commit()
    db.refresh(record)
    return record


def get_analysis(db: Session, analysis_id: str) -> Optional[Analysis]:
    return db.query(Analysis).filter(Analysis.analysis_id == analysis_id).first()


def get_history(db: Session, limit: int = 100) -> List[dict]:
    records = db.query(Analysis).order_by(Analysis.timestamp.desc()).limit(limit).all()
    out = []
    for r in records:
        try:
            report_data = json.loads(r.report_json) if r.report_json else {}
            scam_dna = report_data.get("scam_dna") or {}
            attack_chain = report_data.get("attack_chain") or []
            evidence = report_data.get("evidence") or []
            suspicious_terms = report_data.get("suspicious_terms") or []
            extracted_urls = report_data.get("extracted_urls") or []
            recommended_actions = report_data.get("recommended_actions") or []
            explainability = report_data.get("explainability")
            limitations = report_data.get("limitations") or []
            threat_intelligence = report_data.get("threat_intelligence") or []

            out.append({
                "analysis_id": r.analysis_id,
                "timestamp": r.timestamp.isoformat() if r.timestamp else None,
                "input_type": r.input_type,
                "verdict": r.verdict,
                "risk_score": r.risk_score,
                "confidence": r.confidence,
                "category": r.category,
                "scam_dna": scam_dna,
                "attack_chain": attack_chain,
                "evidence": evidence,
                "suspicious_terms": suspicious_terms,
                "extracted_urls": extracted_urls,
                "recommended_actions": recommended_actions,
                "explainability": explainability,
                "limitations": limitations,
                "threat_intelligence": threat_intelligence,
            })
        except Exception:
            continue
    return out


def save_feedback(db: Session, feedback: FeedbackRequest) -> Feedback:
    record = Feedback(
        analysis_id=feedback.analysis_id,
        label=feedback.label.value,
        comment=feedback.comment,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def get_statistics(db: Session) -> dict:
    analyses: List[Analysis] = db.query(Analysis).all()
    total = len(analyses)
    if total == 0:
        return {
            "total_scans": 0, "sms_scans": 0, "url_scans": 0,
            "screenshot_scans": 0, "qr_scans": 0,
            "high_risk_count": 0, "critical_count": 0,
            "suspicious_count": 0, "unknown_count": 0,
            "low_risk_count": 0, "average_risk_score": 0.0,
            "false_positive_feedback": 0, "false_negative_feedback": 0,
            "top_categories": {},
        }

    sms_scans = sum(1 for a in analyses if a.input_type == "SMS")
    url_scans = sum(1 for a in analyses if a.input_type == "URL")
    screenshot_scans = sum(1 for a in analyses if a.input_type in ("SCREENSHOT", "IMAGE"))
    qr_scans = sum(1 for a in analyses if a.input_type == "QR_CODE")

    verdict_counts = {
        "CRITICAL": 0, "HIGH RISK": 0, "SUSPICIOUS": 0,
        "UNKNOWN": 0, "LOW RISK": 0, "SAFE": 0,
    }
    for a in analyses:
        if a.verdict in verdict_counts:
            verdict_counts[a.verdict] += 1

    categories: dict = {}
    for a in analyses:
        categories[a.category] = categories.get(a.category, 0) + 1

    fp = db.query(Feedback).filter(Feedback.label == "FALSE_POSITIVE").count()
    fn = db.query(Feedback).filter(Feedback.label == "FALSE_NEGATIVE").count()

    return {
        "total_scans": total,
        "sms_scans": sms_scans,
        "url_scans": url_scans,
        "screenshot_scans": screenshot_scans,
        "qr_scans": qr_scans,
        "high_risk_count": verdict_counts["HIGH RISK"] + verdict_counts["CRITICAL"],
        "critical_count": verdict_counts["CRITICAL"],
        "suspicious_count": verdict_counts["SUSPICIOUS"],
        "unknown_count": verdict_counts["UNKNOWN"],
        "low_risk_count": verdict_counts["LOW RISK"] + verdict_counts["SAFE"],
        "average_risk_score": round(sum(a.risk_score for a in analyses) / total, 2),
        "false_positive_feedback": fp,
        "false_negative_feedback": fn,
        "top_categories": categories,
    }


def log_system_event(db: Session, event: str, detail: dict) -> None:
    db.add(SystemEvent(event=event, detail_json=json.dumps(detail)))
    db.commit()
