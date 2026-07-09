from sqlalchemy import Column, Integer, String, Text, Float, DateTime, Boolean
from app.database import Base
from datetime import datetime

class Evaluation(Base):
    __tablename__ = "evaluations"

    id = Column(Integer, primary_key=True, index=True)
    query = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    faithfulness = Column(Float, nullable=False)
    context_precision = Column(Float, nullable=False)
    context_recall = Column(Float, nullable=True)
    answer_relevancy = Column(Float, nullable=True)
    latency_ms = Column(Integer, nullable=True)
    was_sufficient = Column(Boolean, nullable=True)
    token_count = Column(Integer, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
