"""
SQLAlchemy database models.
Simple schema: project name, upload date, and generated documentation.
"""

from datetime import datetime

from sqlalchemy import Column, DateTime, Integer, String, Text
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class Project(Base):
    """
    A uploaded Python project with AI-generated documentation.
    One row per ZIP upload.
    """

    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    upload_date = Column(DateTime, default=datetime.utcnow)
    file_count = Column(Integer, default=0)
    file_list = Column(Text, default="")  # Comma-separated file paths for display
    status = Column(String(50), default="uploaded")  # uploaded, completed, failed
    generated_documentation = Column(Text, default="")
