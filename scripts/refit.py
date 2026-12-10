"""Refit the model from data/processed, keeping the selected inputs and penalties.

Overwrites artifacts/v1 and reports/v1. Use train.py to search for inputs again.
"""
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from path_project.study_training import refit_study

if __name__ == '__main__':
    refit_study(ROOT)
