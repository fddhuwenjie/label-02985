# A股股票行业数据同步系统

## 项目介绍

使用 Python + akshare 实现 A股（深证、上证、北证）股票行业数据的每日自动爬取和更新。

### 功能特性

- 自动爬取行业分类下的所有股票
- 支持深证(SZ)、上证(SH)、北证(BJ)三大市场
- 增量更新：仅更新有变化的数据
- 每日定时执行（09:00）
- Docker 容器化部署

### 数据库表结构

| 字段 | 类型 | 说明 |
|------|------|------|
| stock_code | VARCHAR(10) | 股票代码（主键） |
| stock_name | VARCHAR(50) | 股票名称 |
| market | VARCHAR(10) | 市场(SZ/SH/BJ) |
| industry_code | VARCHAR(20) | 行业编码 |
| industry_name | VARCHAR(100) | 行业名称 |
| updated_at | DATETIME | 更新时间 |

### 技术栈

- Python 3.11
- akshare（数据源）
- SQLAlchemy（ORM）
- MySQL 8.0
- Docker & Docker Compose

---

## 测试步骤

### 1. 启动服务

```bash
docker-compose up -d --build
```

等待约 1～2 分钟，backend 启动后会自动执行首次数据同步（从新浪拉取全市场行业数据）。

### 2. 查看同步日志

```bash
docker-compose logs -f backend
```

正常输出示例：
```
已配置稳定连接
股票行业数据同步服务启动
数据库连接成功
开始获取行业分类数据（新浪数据源）...
共 84 个行业，开始逐个获取成分股...
进度: 10/84 行业, 已获取 xxx 条
...
共获取到 5028 条股票行业数据
同步完成: 新增 5028, 更新 0, 跳过 0
定时任务已设置，每天09:00执行
```

### 3. 验证数据库

#### 查看数据条数

```bash
docker exec stock-mysql mysql --default-character-set=utf8mb4 -uroot -p123456 -e "SELECT COUNT(*) FROM stock_industry;" stock
```

预期输出：`5028`（或类似数量）

#### 查看示例数据

```bash
docker exec stock-mysql mysql --default-character-set=utf8mb4 -uroot -p123456 -e "SELECT * FROM stock_industry LIMIT 10;" stock
```

#### 按市场统计

```bash
docker exec stock-mysql mysql --default-character-set=utf8mb4 -uroot -p123456 -e "SELECT market, COUNT(*) as count FROM stock_industry GROUP BY market;" stock
```

#### 按行业统计

```bash
docker exec stock-mysql mysql --default-character-set=utf8mb4 -uroot -p123456 -e "SELECT industry_name, COUNT(*) as count FROM stock_industry GROUP BY industry_name ORDER BY count DESC LIMIT 10;" stock
```

### 4. 手动触发同步（可选）

若首次同步失败，可手动再触发一次：

```bash
docker exec stock-backend python -c "from service import sync_stock_industry; sync_stock_industry()"
```

### 5. 进入 MySQL 命令行（可选）

```bash
docker exec -it stock-mysql mysql --default-character-set=utf8mb4 -uroot -p123456 stock
```

在 MySQL 里执行：

```sql
SHOW TABLES;
SELECT COUNT(*) FROM stock_industry;
SELECT * FROM stock_industry WHERE industry_name LIKE '%银行%';
exit
```

### 6. 停止服务

```bash
docker-compose down
```

### 检查清单

| 检查项 | 命令 | 预期结果 |
|--------|------|----------|
| 容器运行 | `docker-compose ps` | stock-mysql、stock-backend 状态 Up |
| 数据条数 | 见上方"查看数据条数" | > 0（约 5000+） |
| 样本数据 | 见上方"查看示例数据" | 包含 stock_code, stock_name, market, industry_code, industry_name |
