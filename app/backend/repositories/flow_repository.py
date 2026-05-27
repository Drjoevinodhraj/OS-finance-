from typing import List, Optional
from sqlalchemy.orm import Session
from app.backend.database.models import QuantWiseFlow


class FlowRepository:
    """Repository for QuantWiseFlow CRUD operations"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def create_flow(self, name: str, nodes: dict, edges: dict, description: str = None, 
                   viewport: dict = None, data: dict = None, is_template: bool = False, tags: List[str] = None) -> QuantWiseFlow:
        """Create a new QuantWise flow"""
        flow = QuantWiseFlow(
            name=name,
            description=description,
            nodes=nodes,
            edges=edges,
            viewport=viewport,
            data=data,
            is_template=is_template,
            tags=tags or []
        )
        self.db.add(flow)
        self.db.commit()
        self.db.refresh(flow)
        return flow
    
    def get_flow_by_id(self, flow_id: int) -> Optional[QuantWiseFlow]:
        """Get a flow by its ID"""
        return self.db.query(QuantWiseFlow).filter(QuantWiseFlow.id == flow_id).first()
    
    def get_all_flows(self, include_templates: bool = True) -> List[QuantWiseFlow]:
        """Get all flows, optionally excluding templates"""
        query = self.db.query(QuantWiseFlow)
        if not include_templates:
            query = query.filter(QuantWiseFlow.is_template == False)
        return query.order_by(QuantWiseFlow.updated_at.desc()).all()
    
    def get_flows_by_name(self, name: str) -> List[QuantWiseFlow]:
        """Search flows by name (case-insensitive partial match)"""
        return self.db.query(QuantWiseFlow).filter(
            QuantWiseFlow.name.ilike(f"%{name}%")
        ).order_by(QuantWiseFlow.updated_at.desc()).all()
    
    def update_flow(self, flow_id: int, name: str = None, description: str = None,
                   nodes: dict = None, edges: dict = None, viewport: dict = None, data: dict = None,
                   is_template: bool = None, tags: List[str] = None) -> Optional[QuantWiseFlow]:
        """Update an existing flow"""
        flow = self.get_flow_by_id(flow_id)
        if not flow:
            return None
        
        if name is not None:
            flow.name = name
        if description is not None:
            flow.description = description
        if nodes is not None:
            flow.nodes = nodes
        if edges is not None:
            flow.edges = edges
        if viewport is not None:
            flow.viewport = viewport
        if data is not None:
            flow.data = data
        if is_template is not None:
            flow.is_template = is_template
        if tags is not None:
            flow.tags = tags
        
        self.db.commit()
        self.db.refresh(flow)
        return flow
    
    def delete_flow(self, flow_id: int) -> bool:
        """Delete a flow by ID"""
        flow = self.get_flow_by_id(flow_id)
        if not flow:
            return False
        
        self.db.delete(flow)
        self.db.commit()
        return True
    
    def duplicate_flow(self, flow_id: int, new_name: str = None) -> Optional[QuantWiseFlow]:
        """Create a copy of an existing flow"""
        original = self.get_flow_by_id(flow_id)
        if not original:
            return None
        
        copy_name = new_name or f"{original.name} (Copy)"
        
        return self.create_flow(
            name=copy_name,
            description=original.description,
            nodes=original.nodes,
            edges=original.edges,
            viewport=original.viewport,
            data=original.data,
            is_template=False,  # Copies are not templates by default
            tags=original.tags
        ) 