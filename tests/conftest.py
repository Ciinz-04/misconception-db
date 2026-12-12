import sys
from pathlib import Path

# 讓測試能 import engine/（repo 根目錄）
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
