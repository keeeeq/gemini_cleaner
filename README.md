# Gemini 数据清理工具

将 Google Takeout 导出的 Gemini 活动记录 HTML 文件清洗并按月拆分为可读的 Markdown 格式。

## 功能特性

- ✅ 自动解析 Google Takeout HTML 格式
- ✅ 转换为清晰的 Markdown 格式
- ✅ 按月份自动拆分（避免单文件过大）
- ✅ 生成索引文件便于导航
- ✅ 保留代码块、列表、链接等格式

## 快速开始

### 方法一：双击运行（推荐）

1. 双击 `一键启动.bat`
2. 将 HTML 文件拖放到窗口中（或直接回车自动搜索）
3. 等待处理完成

### 方法二：命令行运行

```bash
# 安装依赖
pip install beautifulsoup4 lxml

# 运行
python gemini_cleaner.py "你的活动记录.html"
```

## 输出结构

```
你的HTML所在目录/
└── gemini_cleaned/
    ├── README.md           # 索引文件
    ├── gemini_2026-01.md   # 2026年1月对话
    ├── gemini_2025-12.md   # 2025年12月对话
    └── ...
```

## 如何获取 Gemini 对话记录

1. 访问 [Google Takeout](https://takeout.google.com/)
2. 点击"取消全选"
3. 找到并勾选 **Gemini Apps**
4. 选择导出格式为 **HTML**
5. 创建导出，等待邮件通知下载

## 依赖

- Python 3.8+
- beautifulsoup4
- lxml

## 文件说明

| 文件 | 说明 |
|------|------|
| `gemini_cleaner.py` | 主程序（可直接命令行调用） |
| `一键启动.bat` | Windows 一键启动脚本 |
| `README.md` | 本说明文档 |
