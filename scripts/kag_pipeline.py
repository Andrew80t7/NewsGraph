#!/usr/bin/env python3
import os
import sys
import subprocess
from pathlib import Path

root = Path(__file__).resolve().parents[1]

def run_step(name, command):
    print(f"\n>>> Running Step: {name}")
    try:
        subprocess.run(command, shell=True, check=True, cwd=str(root))
    except subprocess.CalledProcessError as e:
        print(f"Error in step {name}: {e}")
        sys.exit(1)

if __name__ == "__main__":

    input_news = "data/raw/news"
    kag_units = "KAG/kag_units"
    
    print("Starting KAG Knowledge Base Pipeline...")

    run_step("Prepare KAG Units", 
             f"python3 KAG/poc_prepare_kag.py --input-dir {input_news} --out-dir {kag_units}")
    
    os.environ["KAG_UNITS_DIR"] = kag_units
    os.environ["EMB_FILE"] = "KAG/kag_embs.npy"
    os.environ["META_FILE"] = "KAG/kag_meta.json"
    run_step("Build Embeddings", "python3 KAG/kag_build_index_fallback.py")


    run_step("Create FAISS Index", "python3 KAG/create_faiss.py")

    print("\n✅ KAG Pipeline Finished Successfully!")
    print(f"Knowledge base is ready. You can now run: python3 KAG/kag_query.py 'твой вопрос'")