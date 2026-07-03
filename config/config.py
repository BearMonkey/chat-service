import os
from dotenv import load_dotenv

load_dotenv()  # 把 .env 的内容加载到 os.environ

# 读取配置，有默认值兜底
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "deepseek")
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")