# Phase 1: STM32 官方手册 RAG 知识库与只读 MCP Server

本目录用于构建防幻觉的 STM32 官方手册本地检索系统：
- `scripts/ingest_pdf.py`：使用 PyMuPDF (`fitz`) 解析 `docs_raw/` 下的 PDF，按 500–800 字符切片（100 字符重叠，保留章节、页码与芯片型号元数据），写入 `knowledge_db/`（ChromaDB）。
- `mcp_server.py`：基于官方 `mcp` Python SDK (`FastMCP`) 的只读服务，提供 `search_stm32_manual` 与 `list_indexed_manuals` 两个工具，强制返回 PDF 文件名与页码。

## 1. 在 Ubuntu 24.04（Simular Box 4核8G）一键建库

```bash
cd phase1-stm32-rag
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 将 STM32 Reference Manual / Datasheet PDF 放入 docs_raw/
python3 scripts/ingest_pdf.py
```

可选环境变量：
- `STM32_EMBED_MODEL`：默认 `BAAI/bge-small-zh-v1.5`（中英双语轻量模型，也可设为 `BAAI/bge-m3`）。

## 2. 将 `knowledge_db/` 拷回本地 Windows 并接入 IDE

1. 建库完成后，将 `phase1-stm32-rag/knowledge_db/` 整个目录压缩打包传回本地 Windows 的 `phase1-stm32-rag/knowledge_db/`，然后即可让 Simular Box 休眠。
2. 在本地 Windows 安装运行依赖（无需 PyMuPDF，仅需检索与 MCP）：
   ```powershell
   cd phase1-stm32-rag
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install chromadb sentence-transformers mcp
   ```
3. 在 Antigravity / Claude Desktop / Cursor 的 MCP 配置中添加：
   ```json
   {
     "mcpServers": {
       "stm32-manual-rag": {
         "command": "d:\\deepseek\\奇怪的想法\\agent\\phase1-stm32-rag\\.venv\\Scripts\\python.exe",
         "args": ["d:\\deepseek\\奇怪的想法\\agent\\phase1-stm32-rag\\mcp_server.py"]
       }
     }
   }
   ```

## 3. 本地骨架单元测试（无需真实 PDF 或 ChromaDB）

```bash
python -m unittest discover -s tests -v
```
