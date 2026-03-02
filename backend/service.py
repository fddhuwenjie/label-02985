import logging
from datetime import datetime
from models import SessionLocal, StockIndustry, init_db
from crawler import get_stock_industry_data

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


def sync_stock_industry():
    """同步股票行业数据到数据库，仅更新有变化的数据"""
    init_db()
    
    logger.info("开始同步股票行业数据...")
    
    # 获取最新数据
    new_data = get_stock_industry_data()
    
    session = SessionLocal()
    try:
        # 获取数据库中现有数据
        existing_records = {r.stock_code: r for r in session.query(StockIndustry).all()}
        
        insert_count = 0
        update_count = 0
        skip_count = 0
        
        for item in new_data:
            stock_code = item["stock_code"]
            
            if stock_code in existing_records:
                # 检查是否有变化
                existing = existing_records[stock_code]
                if (existing.industry_code == item["industry_code"] and
                    existing.industry_name == item["industry_name"] and
                    existing.stock_name == item["stock_name"] and
                    existing.market == item["market"]):
                    skip_count += 1
                    continue
                
                # 有变化，更新记录
                existing.stock_name = item["stock_name"]
                existing.market = item["market"]
                existing.industry_code = item["industry_code"]
                existing.industry_name = item["industry_name"]
                existing.updated_at = datetime.now()
                update_count += 1
            else:
                # 新增记录
                new_record = StockIndustry(
                    stock_code=item["stock_code"],
                    stock_name=item["stock_name"],
                    market=item["market"],
                    industry_code=item["industry_code"],
                    industry_name=item["industry_name"],
                )
                session.add(new_record)
                insert_count += 1
        
        session.commit()
        logger.info(f"同步完成: 新增 {insert_count}, 更新 {update_count}, 跳过 {skip_count}")
        
    except Exception as e:
        session.rollback()
        logger.error(f"同步失败: {e}")
        raise
    finally:
        session.close()
