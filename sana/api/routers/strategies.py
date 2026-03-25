from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from sana.api.schemas.strategies import (
    StrategyCreate,
    StrategyResponse,
    StrategyRuleCreate,
    StrategyRuleResponse,
    StrategyRuleUpdate,
    StrategyUpdate,
)
from sana.database import get_db
from sana.models.strategies import Strategy, StrategyRule

router = APIRouter(prefix="/strategies", tags=["strategies"])


@router.get("", response_model=list[StrategyResponse])
def list_strategies(active_only: bool = False, db: Session = Depends(get_db)):
    query = db.query(Strategy)
    if active_only:
        query = query.filter(Strategy.is_active.is_(True))
    return query.all()


@router.post("", response_model=StrategyResponse, status_code=201)
def create_strategy(payload: StrategyCreate, db: Session = Depends(get_db)):
    strategy = Strategy(**payload.model_dump())
    db.add(strategy)
    db.commit()
    db.refresh(strategy)
    return strategy


@router.get("/{strategy_id}", response_model=StrategyResponse)
def get_strategy(strategy_id: int, db: Session = Depends(get_db)):
    strategy = db.get(Strategy, strategy_id)
    if not strategy:
        raise HTTPException(404, "Strategy not found")
    return strategy


@router.put("/{strategy_id}", response_model=StrategyResponse)
def update_strategy(strategy_id: int, payload: StrategyUpdate, db: Session = Depends(get_db)):
    strategy = db.get(Strategy, strategy_id)
    if not strategy:
        raise HTTPException(404, "Strategy not found")

    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(strategy, key, value)
    db.commit()
    db.refresh(strategy)
    return strategy


@router.delete("/{strategy_id}", status_code=204)
def delete_strategy(strategy_id: int, db: Session = Depends(get_db)):
    strategy = db.get(Strategy, strategy_id)
    if not strategy:
        raise HTTPException(404, "Strategy not found")
    db.delete(strategy)
    db.commit()


# --- Strategy Rules ---


@router.get("/{strategy_id}/rules", response_model=list[StrategyRuleResponse])
def list_rules(strategy_id: int, db: Session = Depends(get_db)):
    strategy = db.get(Strategy, strategy_id)
    if not strategy:
        raise HTTPException(404, "Strategy not found")
    return strategy.rules


@router.post("/{strategy_id}/rules", response_model=StrategyRuleResponse, status_code=201)
def add_rule(strategy_id: int, payload: StrategyRuleCreate, db: Session = Depends(get_db)):
    strategy = db.get(Strategy, strategy_id)
    if not strategy:
        raise HTTPException(404, "Strategy not found")

    rule = StrategyRule(strategy_id=strategy_id, **payload.model_dump())
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return rule


@router.put("/{strategy_id}/rules/{rule_id}", response_model=StrategyRuleResponse)
def update_rule(
    strategy_id: int, rule_id: int, payload: StrategyRuleUpdate, db: Session = Depends(get_db)
):
    rule = db.query(StrategyRule).filter(
        StrategyRule.id == rule_id, StrategyRule.strategy_id == strategy_id
    ).first()
    if not rule:
        raise HTTPException(404, "Rule not found")

    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(rule, key, value)
    db.commit()
    db.refresh(rule)
    return rule


@router.delete("/{strategy_id}/rules/{rule_id}", status_code=204)
def delete_rule(strategy_id: int, rule_id: int, db: Session = Depends(get_db)):
    rule = db.query(StrategyRule).filter(
        StrategyRule.id == rule_id, StrategyRule.strategy_id == strategy_id
    ).first()
    if not rule:
        raise HTTPException(404, "Rule not found")
    db.delete(rule)
    db.commit()
