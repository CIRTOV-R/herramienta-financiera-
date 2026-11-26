#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from abc import ABC, abstractmethod
from typing import TypeVar, Generic, List, Optional, Any
from sqlalchemy.orm import Session
from sqlalchemy import select

T = TypeVar('T')


class BaseRepository(ABC, Generic[T]):
    """Base repository class implementing CRUD operations."""
    
    def __init__(self, session: Session, model: T):
        self.session = session
        self.model = model
    
    def get_by_id(self, id: int) -> Optional[T]:
        """Get entity by ID."""
        return self.session.get(self.model, id)
    
    def get_all(self, limit: Optional[int] = None, offset: Optional[int] = None) -> List[T]:
        """Get all entities."""
        stmt = select(self.model)
        if limit:
            stmt = stmt.limit(limit)
        if offset:
            stmt = stmt.offset(offset)
        return list(self.session.scalars(stmt))
    
    def create(self, entity: T) -> T:
        """Create a new entity."""
        self.session.add(entity)
        self.session.flush()
        self.session.refresh(entity)
        return entity
    
    def update(self, entity: T) -> T:
        """Update an existing entity."""
        self.session.merge(entity)
        self.session.flush()
        self.session.refresh(entity)
        return entity
    
    def delete(self, entity: T) -> None:
        """Delete an entity."""
        self.session.delete(entity)
    
    def delete_by_id(self, id: int) -> bool:
        """Delete entity by ID."""
        entity = self.get_by_id(id)
        if entity:
            self.delete(entity)
            return True
        return False
    
    def count(self) -> int:
        """Count all entities."""
        from sqlalchemy import func
        stmt = select(func.count()).select_from(self.model)
        return self.session.scalar(stmt)
