import akshare as ak
import logging
import time
import random
import requests
from typing import List, Dict, Callable, TypeVar
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

T = TypeVar("T")


def _setup_stable_session():
    """配置稳定的 requests Session"""
    session = requests.Session()
    
    retry_strategy = Retry(
        total=5,
        backoff_factor=2,
        status_forcelist=[500, 502, 503, 504, 520, 521, 522, 523, 524],
        allowed_methods=["HEAD", "GET", "OPTIONS", "POST"],
        raise_on_status=False,
    )
    
    adapter = HTTPAdapter(
        max_retries=retry_strategy,
        pool_connections=10,
        pool_maxsize=20,
    )
    
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    
    session.headers.update({
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "*/*",
        "Accept-Language": "zh-CN,zh;q=0.9",
        "Connection": "keep-alive",
    })
    
    return session


def _patch_requests_session():
    """将稳定 Session 注入 requests 模块"""
    stable_session = _setup_stable_session()
    _original_get = requests.get
    _original_post = requests.post
    
    def patched_get(url, **kwargs):
        kwargs.setdefault("timeout", (30, 60))
        try:
            return stable_session.get(url, **kwargs)
        except Exception:
            return _original_get(url, **kwargs)
    
    def patched_post(url, **kwargs):
        kwargs.setdefault("timeout", (30, 60))
        try:
            return stable_session.post(url, **kwargs)
        except Exception:
            return _original_post(url, **kwargs)
    
    requests.get = patched_get
    requests.post = patched_post
    logger.info("已配置稳定连接")


_patch_requests_session()


def _retry_request(fn: Callable[[], T], name: str, max_retries: int = 5, base_delay: float = 3.0) -> T:
    """请求重试"""
    last_err = None
    for attempt in range(1, max_retries + 1):
        try:
            return fn()
        except Exception as e:
            last_err = e
            logger.warning(f"{name} 请求失败 ({attempt}/{max_retries}): {e}")
            if attempt < max_retries:
                delay = base_delay * (1.5 ** (attempt - 1)) + random.uniform(0, 2)
                logger.info(f"{delay:.1f} 秒后重试...")
                time.sleep(delay)
    raise last_err


def get_stock_industry_data() -> List[Dict]:
    """
    获取A股(深证、上证、北证)股票的行业信息
    使用新浪数据源（稳定性更好）
    """
    all_stocks = []
    seen_codes = set()
    
    try:
        logger.info("开始获取行业分类数据（新浪数据源）...")
        
        industry_df = _retry_request(
            lambda: ak.stock_sector_spot(indicator="行业"),
            "行业列表",
            max_retries=5,
        )
        
        total_industries = len(industry_df)
        logger.info(f"共 {total_industries} 个行业，开始逐个获取成分股...")
        
        for idx, row in industry_df.iterrows():
            industry_label = row["label"]
            industry_name = row["板块"]
            
            try:
                stocks_df = _retry_request(
                    lambda label=industry_label: ak.stock_sector_detail(sector=label),
                    f"行业[{industry_name}]",
                    max_retries=4,
                    base_delay=2.0,
                )
                
                for _, stock_row in stocks_df.iterrows():
                    stock_code = str(stock_row["code"])
                    stock_name = stock_row["name"]
                    
                    if stock_code in seen_codes:
                        continue
                    seen_codes.add(stock_code)
                    
                    if stock_code.startswith("6"):
                        market = "SH"
                    elif stock_code.startswith(("0", "3")):
                        market = "SZ"
                    elif stock_code.startswith(("4", "8", "9")):
                        market = "BJ"
                    else:
                        continue
                    
                    all_stocks.append({
                        "stock_code": stock_code,
                        "stock_name": stock_name,
                        "market": market,
                        "industry_code": industry_label,
                        "industry_name": industry_name,
                    })
                
                if (idx + 1) % 10 == 0:
                    logger.info(f"进度: {idx + 1}/{total_industries} 行业, 已获取 {len(all_stocks)} 条")
                    
            except Exception as e:
                logger.warning(f"获取行业 {industry_name} 的股票失败（跳过）: {e}")
                continue
            
            time.sleep(random.uniform(0.2, 0.5))
                
        logger.info(f"共获取到 {len(all_stocks)} 条股票行业数据")
        
    except Exception as e:
        logger.error(f"获取行业分类数据失败: {e}")
        raise
    
    return all_stocks
