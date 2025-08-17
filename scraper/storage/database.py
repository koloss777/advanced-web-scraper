import os
from typing import Dict, List, Any, Optional
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text, JSON, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.dialects.postgresql import UUID
import uuid
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

Base = declarative_base()

class ScrapeResult(Base):
    """Database model for scraping results"""
    __tablename__ = "scrape_results"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    url = Column(String, nullable=False, index=True)
    status = Column(String, nullable=False)  # success, failed, pending
    data = Column(JSON)
    error_message = Column(Text)
    scrape_type = Column(String)  # ecommerce, social, article, etc.
    user_agent = Column(String)
    proxy_used = Column(String)
    processing_time = Column(Integer)  # milliseconds
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class ProxyStatus(Base):
    """Database model for proxy status tracking"""
    __tablename__ = "proxy_status"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    host = Column(String, nullable=False)
    port = Column(Integer, nullable=False)
    protocol = Column(String, nullable=False)
    country = Column(String)
    speed = Column(Integer)  # milliseconds
    success_count = Column(Integer, default=0)
    failure_count = Column(Integer, default=0)
    last_success = Column(DateTime)
    last_failure = Column(DateTime)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class ScrapingTask(Base):
    """Database model for scraping tasks"""
    __tablename__ = "scraping_tasks"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_id = Column(String, nullable=False, unique=True, index=True)
    url = Column(String, nullable=False)
    options = Column(JSON)
    status = Column(String, nullable=False)  # pending, running, completed, failed
    result_id = Column(UUID(as_uuid=True))
    worker_id = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    started_at = Column(DateTime)
    completed_at = Column(DateTime)

class DatabaseManager:
    """Database operations manager"""
    
    def __init__(self, database_url: str = None):
        self.database_url = database_url or os.getenv('DATABASE_URL', 'sqlite:///scraper.db')
        self.engine = create_engine(self.database_url, echo=False)
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        
        # Create tables
        Base.metadata.create_all(bind=self.engine)
    
    def get_session(self) -> Session:
        """Get database session"""
        return self.SessionLocal()
    
    def save_scrape_result(self, 
                          url: str, 
                          status: str, 
                          data: Dict[str, Any] = None,
                          error_message: str = None,
                          scrape_type: str = None,
                          user_agent: str = None,
                          proxy_used: str = None,
                          processing_time: int = None) -> str:
        """Save scraping result to database"""
        
        with self.get_session() as session:
            try:
                result = ScrapeResult(
                    url=url,
                    status=status,
                    data=data,
                    error_message=error_message,
                    scrape_type=scrape_type,
                    user_agent=user_agent,
                    proxy_used=proxy_used,
                    processing_time=processing_time
                )
                
                session.add(result)
                session.commit()
                session.refresh(result)
                
                logger.info(f"Saved scrape result for {url} with status {status}")
                return str(result.id)
                
            except Exception as e:
                session.rollback()
                logger.error(f"Failed to save scrape result: {e}")
                raise
    
    def get_scrape_results(self, 
                          url: str = None,
                          status: str = None,
                          scrape_type: str = None,
                          limit: int = 100,
                          offset: int = 0) -> List[Dict[str, Any]]:
        """Get scraping results with filters"""
        
        with self.get_session() as session:
            query = session.query(ScrapeResult)
            
            if url:
                query = query.filter(ScrapeResult.url.like(f"%{url}%"))
            if status:
                query = query.filter(ScrapeResult.status == status)
            if scrape_type:
                query = query.filter(ScrapeResult.scrape_type == scrape_type)
            
            results = query.order_by(ScrapeResult.created_at.desc()).offset(offset).limit(limit).all()
            
            return [
                {
                    'id': str(result.id),
                    'url': result.url,
                    'status': result.status,
                    'data': result.data,
                    'error_message': result.error_message,
                    'scrape_type': result.scrape_type,
                    'user_agent': result.user_agent,
                    'proxy_used': result.proxy_used,
                    'processing_time': result.processing_time,
                    'created_at': result.created_at.isoformat() if result.created_at else None,
                    'updated_at': result.updated_at.isoformat() if result.updated_at else None
                }
                for result in results
            ]
    
    def update_proxy_status(self, 
                           host: str, 
                           port: int, 
                           protocol: str,
                           success: bool = True,
                           speed: int = None,
                           country: str = None) -> None:
        """Update proxy status in database"""
        
        with self.get_session() as session:
            try:
                proxy = session.query(ProxyStatus).filter(
                    ProxyStatus.host == host,
                    ProxyStatus.port == port,
                    ProxyStatus.protocol == protocol
                ).first()
                
                if not proxy:
                    proxy = ProxyStatus(
                        host=host,
                        port=port,
                        protocol=protocol,
                        country=country
                    )
                    session.add(proxy)
                
                if success:
                    proxy.success_count += 1
                    proxy.last_success = datetime.utcnow()
                    if speed:
                        proxy.speed = speed
                else:
                    proxy.failure_count += 1
                    proxy.last_failure = datetime.utcnow()
                    
                    # Deactivate proxy if too many failures
                    if proxy.failure_count > 10:
                        proxy.is_active = False
                
                proxy.updated_at = datetime.utcnow()
                session.commit()
                
            except Exception as e:
                session.rollback()
                logger.error(f"Failed to update proxy status: {e}")
    
    def get_active_proxies(self) -> List[Dict[str, Any]]:
        """Get list of active proxies"""
        
        with self.get_session() as session:
            proxies = session.query(ProxyStatus).filter(
                ProxyStatus.is_active == True
            ).all()
            
            return [
                {
                    'host': proxy.host,
                    'port': proxy.port,
                    'protocol': proxy.protocol,
                    'country': proxy.country,
                    'speed': proxy.speed,
                    'success_rate': proxy.success_count / (proxy.success_count + proxy.failure_count) if (proxy.success_count + proxy.failure_count) > 0 else 0
                }
                for proxy in proxies
            ]
    
    def save_scraping_task(self, 
                          task_id: str,
                          url: str,
                          options: Dict[str, Any],
                          status: str = "pending") -> str:
        """Save scraping task to database"""
        
        with self.get_session() as session:
            try:
                task = ScrapingTask(
                    task_id=task_id,
                    url=url,
                    options=options,
                    status=status
                )
                
                session.add(task)
                session.commit()
                session.refresh(task)
                
                return str(task.id)
                
            except Exception as e:
                session.rollback()
                logger.error(f"Failed to save scraping task: {e}")
                raise
    
    def update_task_status(self, 
                          task_id: str, 
                          status: str,
                          result_id: str = None,
                          worker_id: str = None) -> None:
        """Update scraping task status"""
        
        with self.get_session() as session:
            try:
                task = session.query(ScrapingTask).filter(
                    ScrapingTask.task_id == task_id
                ).first()
                
                if task:
                    task.status = status
                    if result_id:
                        task.result_id = result_id
                    if worker_id:
                        task.worker_id = worker_id
                    
                    if status == "running":
                        task.started_at = datetime.utcnow()
                    elif status in ["completed", "failed"]:
                        task.completed_at = datetime.utcnow()
                    
                    session.commit()
                
            except Exception as e:
                session.rollback()
                logger.error(f"Failed to update task status: {e}")
    
    def get_scraping_stats(self) -> Dict[str, Any]:
        """Get scraping statistics"""
        
        with self.get_session() as session:
            total_results = session.query(ScrapeResult).count()
            successful_results = session.query(ScrapeResult).filter(
                ScrapeResult.status == "success"
            ).count()
            failed_results = session.query(ScrapeResult).filter(
                ScrapeResult.status == "failed"
            ).count()
            
            active_proxies = session.query(ProxyStatus).filter(
                ProxyStatus.is_active == True
            ).count()
            
            pending_tasks = session.query(ScrapingTask).filter(
                ScrapingTask.status == "pending"
            ).count()
            
            return {
                'total_results': total_results,
                'successful_results': successful_results,
                'failed_results': failed_results,
                'success_rate': successful_results / total_results if total_results > 0 else 0,
                'active_proxies': active_proxies,
                'pending_tasks': pending_tasks
            }