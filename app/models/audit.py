
from datetime import datetime

from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Text,
    DateTime,
    ForeignKey,
    Boolean,
)
from sqlalchemy.orm import relationship

from app.database import Base


class Website(Base):
    __tablename__ = "websites"

    id = Column(Integer, primary_key=True, index=True)
    url = Column(String(2048), unique=True, nullable=False, index=True)
    domain = Column(String(255), nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    audits = relationship(
        "Audit",
        back_populates="website",
        cascade="all, delete-orphan",
    )


class Audit(Base):
    __tablename__ = "audits"

    id = Column(Integer, primary_key=True, index=True)
    website_id = Column(
        Integer,
        ForeignKey("websites.id"),
        nullable=False,
        index=True,
    )

    overall_score = Column(Float, nullable=True)
    grade = Column(String(50), nullable=True)
    status = Column(String(30), default="pending", nullable=False)
    pages_analyzed = Column(Integer, default=0)
    total_issues = Column(Integer, default=0)

    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

    website = relationship("Website", back_populates="audits")

    pages = relationship(
        "CrawledPage",
        back_populates="audit",
        cascade="all, delete-orphan",
    )

    issues = relationship(
        "SEOIssue",
        back_populates="audit",
        cascade="all, delete-orphan",
    )

    recommendations = relationship(
        "Recommendation",
        back_populates="audit",
        cascade="all, delete-orphan",
    )


class CrawledPage(Base):
    __tablename__ = "crawled_pages"

    id = Column(Integer, primary_key=True, index=True)
    audit_id = Column(
        Integer,
        ForeignKey("audits.id"),
        nullable=False,
        index=True,
    )

    url = Column(String(2048), nullable=False)
    status_code = Column(Integer, nullable=True)
    title = Column(String(1000), nullable=True)
    meta_description = Column(Text, nullable=True)
    word_count = Column(Integer, default=0)
    is_indexable = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    audit = relationship("Audit", back_populates="pages")


class SEOIssue(Base):
    __tablename__ = "seo_issues"

    id = Column(Integer, primary_key=True, index=True)
    audit_id = Column(
        Integer,
        ForeignKey("audits.id"),
        nullable=False,
        index=True,
    )

    page_url = Column(String(2048), nullable=True)
    category = Column(String(100), nullable=False)
    issue_type = Column(String(255), nullable=False)
    severity = Column(String(30), nullable=False)
    description = Column(Text, nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow)

    audit = relationship("Audit", back_populates="issues")


class Recommendation(Base):
    __tablename__ = "recommendations"

    id = Column(Integer, primary_key=True, index=True)
    audit_id = Column(
        Integer,
        ForeignKey("audits.id"),
        nullable=False,
        index=True,
    )

    issue_type = Column(String(255), nullable=False)
    priority = Column(String(30), nullable=False)
    recommendation = Column(Text, nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow)

    audit = relationship("Audit", back_populates="recommendations")
