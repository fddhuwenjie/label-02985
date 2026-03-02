import schedule
import time
import logging
import pymysql
from service import sync_stock_industry

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


def wait_for_db(max_retries=30, retry_interval=2):
    """等待数据库就绪"""
    for i in range(max_retries):
        try:
            conn = pymysql.connect(
                host='mysql',
                port=3306,
                user='root',
                password='123456',
                database='stock',
                connect_timeout=5
            )
            conn.close()
            logger.info("数据库连接成功")
            return True
        except Exception as e:
            logger.warning(f"等待数据库就绪 ({i+1}/{max_retries}): {e}")
            time.sleep(retry_interval)
    logger.error("数据库连接超时")
    return False


def job():
    """定时任务"""
    logger.info("开始执行每日股票行业数据同步任务...")
    try:
        sync_stock_industry()
    except Exception as e:
        logger.error(f"任务执行失败: {e}")


def main():
    logger.info("股票行业数据同步服务启动")
    
    # 等待数据库就绪
    if not wait_for_db():
        logger.error("数据库未就绪，退出")
        return
    
    # 启动时立即执行一次
    job()
    
    # 设置每日定时任务（每天早上9点执行）
    schedule.every().day.at("09:00").do(job)
    
    logger.info("定时任务已设置，每天09:00执行")
    
    while True:
        schedule.run_pending()
        time.sleep(60)


if __name__ == "__main__":
    main()
