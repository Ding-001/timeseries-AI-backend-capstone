# Superset 持久化存储配置

## 概述
此配置将 Superset 的数据持久化到本地 `superset/data/` 目录，实现团队共享。

## 目录结构
```
superset/
├── data/                    # Superset 数据目录（持久化存储）
│   ├── superset.log        # 日志文件
│   └── ...                 # Dashboard、Chart 等配置
├── superset_config.py      # Superset 配置文件
└── README.md              # 说明文档
```

## 使用方法

1. **启动服务**：
   ```bash
   docker-compose up superset
   ```

2. **访问界面**：
   - URL: http://localhost:8088
   - 用户名: admin
   - 密码: admin

## 团队协作

### 共享 Dashboard
- 所有数据存储在 `superset/data/` 目录
- 团队成员 `git pull` 后即可看到相同的 Dashboard
- 新建的 Dashboard 自动保存到本地文件

### 注意事项
- 确保 `superset/data/` 目录权限正确
- 首次启动可能需要初始化数据库
- 建议将敏感配置放在环境变量中

## 数据备份
数据已自动持久化到 git 版本控制中，无需额外备份。