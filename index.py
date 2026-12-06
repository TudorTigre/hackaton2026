"""Intrare pentru proiectele Vercel la care Root Directory a rămas rădăcina repo-ului.

Aplicația e în folderul gim_app/ (recomandat: Root Directory = gim_app). Fișierul ăsta o pornește și de aici.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "gim_app"))

from app import app  # noqa: E402  (gim_app/app.py: aplicația, sau pagina cu motivul dacă nu poate porni)

__all__ = ["app"]
