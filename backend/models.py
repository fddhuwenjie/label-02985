from sqlalchemy import Column, String, DateTime, create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
from config import DB_URL

Base = declarative_base()


class StockIndustry(Base):
    """股票行业信息表"""
    __tablename__ = "stock_industry"

    stock_code = Column(String(10), primary_key=True, comment="股票代码")
    stock_name = Column(String(50), comment="股票名称")
    market = Column(String(10), comment="市场(SZ深证/SH上证/BJ北证)")
    industry_code = Column(String(20), comment="行业编码")
    industry_name = Column(String(100), comment="行业名称")
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now, comment="更新时间")


engine = create_engine(DB_URL, echo=False)
SessionLocal = sessionmaker(bind=engine)


def init_db():
    """初始化数据库表"""
    Base.metadata.create_all(engine)
