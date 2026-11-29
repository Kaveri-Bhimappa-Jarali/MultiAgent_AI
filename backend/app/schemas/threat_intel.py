from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime
from app.schemas.base import UTCBaseModel

class ThreatIndicatorResponse(UTCBaseModel):
    id: int
    indicator_type: str
    indicator_value: str
    threat_name: str
    threat_actor: str
    confidence: float
    severity: str
    tags: List[str]
    description: Optional[str]
    first_seen: datetime
    last_seen: datetime

    class Config:
        from_attributes = True

class ThreatIndicatorCreate(BaseModel):
    indicator_type: str  # IP, DOMAIN, SHA256
    indicator_value: str
    threat_name: str
    threat_actor: str = "Unknown Threat Group"
    confidence: float = 0.90
    severity: str = "HIGH"  # CRITICAL, HIGH, MEDIUM, LOW
    tags: List[str] = []
    description: Optional[str] = None

class ThreatLookupRequest(BaseModel):
    indicator: str

class ThreatLookupResponse(BaseModel):
    indicator: str
    found: bool
    source: str  # "LOCAL_CTI_DATABASE" or "EXTERNAL_FEED"
    threat_details: Optional[ThreatIndicatorResponse] = None
    reputation_score: Optional[int] = None  # 0 to 100 when matched
    lookup_time: datetime
    risk_level: str  # SAFE, SUSPICIOUS, MALICIOUS, UNKNOWN
    recommendations: List[str] = []
