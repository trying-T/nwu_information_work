# 个人待办事项管理系统

基于 Django + Django Templates + Bootstrap 5 + SQLite 实现的课程设计项目，覆盖 PRD 中要求的注册登录、任务增删改查、分类管理、搜索筛选、逾期提醒与统计展示。

## 一键启动

Windows 下直接双击项目根目录的 `start_project.bat` 即可。

这个启动文件会自动完成以下步骤：

1. 检测本机是否存在 `Python 3`
2. 在项目目录创建独立运行环境 `.runtime_venv`
3. 自动安装 `requirements.txt` 中的依赖
4. 自动执行数据库迁移
5. 自动启动 Django 服务并打开浏览器

如果目标电脑的 `.runtime_venv` 无法创建，脚本会自动回退到系统 Python 环境继续运行。

默认访问地址：

- `http://127.0.0.1:8000/login/`

## 适用说明

- 适用于 Windows 电脑
- 目标电脑需要已安装 Python 3.11 或更高版本
- 首次运行需要联网安装依赖
- 项目页面资源已经改为本地静态资源，启动后不依赖外网字体或前端 CDN

如果目标电脑没有 Python，那么这个批处理文件无法直接运行。那种“完全不需要安装 Python、双击就开”的版本，需要进一步打包成 exe。

## 手动运行

如果你不想使用一键启动文件，也可以手动运行：

1. `python -m pip install -r requirements.txt`
2. `python manage.py migrate`
3. `python manage.py runserver`

## 当前功能

- 登录 / 注册 / 退出
- 任务总览、已完成任务、逾期任务
- 新增 / 编辑 / 删除任务
- 标记完成 / 恢复未完成
- 分类管理
- 搜索、筛选、排序
- 统计卡片、即将到期提醒、分类分布展示

## 项目结构

- `config/` Django 项目配置
- `todo_app/` 业务应用
- `static/` 本地静态资源
- `db.sqlite3` SQLite 数据库文件
- `start_project.bat` Windows 一键启动脚本
