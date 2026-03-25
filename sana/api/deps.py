from fastapi import Depends
from sqlalchemy.orm import Session

from sana.database import get_db

# Re-export for convenience in routers
DbSession = Depends(get_db)
